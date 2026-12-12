"""Đo tuning lặp lại được: phát cùng một bộ câu hỏi ghi sẵn vào bot thật qua WebRTC.

Script đóng vai trình duyệt: mở bot với từng cấu hình, gửi âm thanh câu hỏi, chờ bot trả lời rồi
đọc transcript do bot ghi. Câu hỏi được tổng hợp bằng Cartesia (GIỌNG MÁY, không phải người thật)
nên mọi cấu hình nghe đúng một đoạn âm thanh. Một số câu có quãng ngập ngừng để thử bị cắt lời.

Tốn tiền API. Cần CARTESIA_API_KEY trong .env. Chạy ở thư mục gốc của dự án:

    python scripts/voice_bench.py baseline "vad-0.6:VAD_STOP_SECS=0.6"
"""

from __future__ import annotations

import argparse
import asyncio
import fractions
import json
import os
import subprocess
import sys
import time
import wave
from pathlib import Path

import httpx
import numpy as np
from aiortc import RTCPeerConnection, RTCSessionDescription
from aiortc.contrib.media import MediaBlackhole
from aiortc.mediastreams import AudioStreamTrack
from av import AudioFrame

from voice_agent.config import load_config
from voice_agent.latency import summarize
from voice_agent.transcript import LOG_DIR, read_transcript

RATE = 48000
FRAME = RATE // 50  # 20 ms
AUDIO_DIR = LOG_DIR / "bench-audio"  # logs/ không được commit
ASKER_VOICE = "0e58d60a-2f1a-4252-81bd-3db6af45fb41"  # khác giọng của bot
PORT = 7871

# Mỗi câu là các đoạn nói; số ở giữa là số giây ngập ngừng.
QUESTIONS: list[list[str | float]] = [
    ["Bao nhiêu tuổi thì bắt buộc phải làm thẻ căn cước?"],
    ["Làm thẻ căn cước bao lâu thì có?"],
    ["Cho mình hỏi là,", 1.0, "mất thẻ căn cước thì làm lại thế nào?"],
    ["Mình muốn cấp đổi thẻ căn cước thì,", 1.0, "lệ phí hết bao nhiêu tiền?"],
    ["Căn cước công dân cũ còn dùng được không?"],
    ["Giá vàng hôm nay bao nhiêu?"],
]


def synthesize(text: str) -> np.ndarray:
    """Tổng hợp một đoạn nói, có cache để lần sau không tốn credit."""
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    name = "".join(c if c.isalnum() else "_" for c in text)[:80]
    path = AUDIO_DIR / f"{name}.wav"
    if not path.exists():
        response = httpx.post(
            "https://api.cartesia.ai/tts/bytes",
            headers={
                "X-API-Key": load_config().api_key("cartesia"),
                "Cartesia-Version": "2025-04-16",
            },
            json={
                "model_id": "sonic-3.6",
                "transcript": text,
                "voice": {"mode": "id", "id": ASKER_VOICE},
                "language": "vi",
                "output_format": {"container": "raw", "encoding": "pcm_s16le", "sample_rate": RATE},
            },
            timeout=60,
        )
        response.raise_for_status()
        with wave.open(str(path), "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(RATE)
            out.writeframes(response.content)
    with wave.open(str(path), "rb") as src:
        samples = np.frombuffer(src.readframes(src.getnframes()), dtype=np.int16)
    # Cắt im lặng hai đầu để quãng ngập ngừng và mốc ngừng nói đúng như thiết kế.
    loud = np.flatnonzero(np.abs(samples) > 300)
    return samples[loud[0] : loud[-1] + 1]


def render(parts: list[str | float]) -> np.ndarray:
    return np.concatenate(
        [
            synthesize(p) if isinstance(p, str) else np.zeros(int(p * RATE), dtype=np.int16)
            for p in parts
        ]
    )


class QuestionTrack(AudioStreamTrack):
    """Micro giả: phát im lặng, hoặc câu hỏi đang chờ, đúng tốc độ thời gian thực."""

    def __init__(self) -> None:
        super().__init__()
        self._pending = np.zeros(0, dtype=np.int16)
        self._pts = 0
        self._start: float | None = None
        self.idle = asyncio.Event()
        self.idle.set()

    def play(self, samples: np.ndarray) -> None:
        self._pending = samples
        self.idle.clear()

    async def recv(self) -> AudioFrame:
        if self._start is None:
            self._start = time.monotonic()
        await asyncio.sleep(max(0.0, self._start + self._pts / RATE - time.monotonic()))
        chunk, self._pending = self._pending[:FRAME], self._pending[FRAME:]
        if not len(self._pending):
            self.idle.set()
        chunk = np.pad(chunk, (0, FRAME - len(chunk)))
        frame = AudioFrame.from_ndarray(chunk.reshape(1, -1), format="s16", layout="mono")
        frame.sample_rate, frame.pts = RATE, self._pts
        frame.time_base = fractions.Fraction(1, RATE)
        self._pts += FRAME
        return frame


class Session:
    def __init__(self) -> None:
        self.pc = RTCPeerConnection()
        self.mic = QuestionTrack()
        self.speaking = False
        self.changed = time.monotonic()
        self.ready = asyncio.Event()

    async def connect(self) -> None:
        self.pc.addTrack(self.mic)
        sink = MediaBlackhole()
        channel = self.pc.createDataChannel("chat")

        @self.pc.on("track")
        async def on_track(track):
            sink.addTrack(track)
            await sink.start()

        @channel.on("open")
        def on_open():
            about = {"library": "voice-bench"}
            data = {"version": "1.0.0", "about": about}
            message = {"label": "rtvi-ai", "type": "client-ready", "id": "1", "data": data}
            channel.send(json.dumps(message))
            self.ready.set()

        @channel.on("message")
        def on_message(raw):
            kind = json.loads(raw).get("type") if raw.startswith("{") else None
            if kind in ("bot-started-speaking", "bot-stopped-speaking"):
                self.speaking = kind == "bot-started-speaking"
                self.changed = time.monotonic()

        await self.pc.setLocalDescription(await self.pc.createOffer())
        local = self.pc.localDescription
        async with httpx.AsyncClient() as client:
            reply = await client.post(
                f"http://localhost:{PORT}/api/offer",
                json={"sdp": local.sdp, "type": local.type},
                timeout=30,
            )
        reply.raise_for_status()
        answer = reply.json()
        await self.pc.setRemoteDescription(RTCSessionDescription(answer["sdp"], answer["type"]))
        await asyncio.wait_for(self.ready.wait(), 20)

    async def wait_reply(self, since: float, timeout: float = 45.0) -> bool:
        """Chờ bot nói rồi im hẳn 2.5 giây. False nếu bot không trả lời."""
        while time.monotonic() - since < timeout:
            await asyncio.sleep(0.1)
            spoke = self.changed > since
            if spoke and not self.speaking and time.monotonic() - self.changed > 2.5:
                return True
        return False


async def run_config(name: str, overrides: dict[str, str]) -> dict:
    before = set(LOG_DIR.glob("transcript-*.jsonl"))
    LOG_DIR.mkdir(exist_ok=True)
    log_path = LOG_DIR / f"bench-{name}.log"
    with log_path.open("w", encoding="utf-8") as log:
        server = subprocess.Popen(
            [sys.executable, "-m", "voice_agent.bot", "--host", "localhost", "--port", str(PORT)],
            env={**os.environ, "PYTHONUTF8": "1", **overrides},
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        session = Session()
        asked: list[float] = []
        try:
            async with httpx.AsyncClient() as client:
                for _ in range(120):
                    try:
                        await client.get(f"http://localhost:{PORT}/status", timeout=2)
                        break
                    except httpx.HTTPError:
                        await asyncio.sleep(0.5)
                else:
                    raise RuntimeError(f"Bot không khởi động được, xem {log_path}")
            start = time.monotonic()
            await session.connect()
            await session.wait_reply(start)  # câu chào
            for parts in QUESTIONS:
                asked.append(time.time())
                session.mic.play(render(parts))
                await session.mic.idle.wait()
                if not await session.wait_reply(time.monotonic()):
                    print(f"  ! Không thấy bot trả lời: {parts}")
            await asyncio.sleep(1)
        finally:
            await session.pc.close()
            await asyncio.sleep(2)
            server.terminate()
            server.wait(10)
    (transcript,) = set(LOG_DIR.glob("transcript-*.jsonl")) - before
    return report(name, overrides, transcript, asked)


def report(name: str, overrides: dict, transcript: Path, asked: list[float]) -> dict:
    rows = read_transcript(transcript)
    turns = []
    for i, begin in enumerate(asked):
        end = asked[i + 1] if i + 1 < len(asked) else float("inf")
        chunk = [r for r in rows if begin <= r["ts"] < end]
        turns.append(
            {
                "asked": " ".join(p if isinstance(p, str) else "…" for p in QUESTIONS[i]),
                "heard": [r["text"] for r in chunk if r.get("role") == "user"],
                "answered": [r["text"] for r in chunk if r.get("role") == "assistant"],
                "latency": [r["latency_secs"] for r in chunk if r.get("event") == "latency"],
            }
        )
    summary = summarize(rows)
    result = {
        "name": name,
        "overrides": overrides,
        "transcript": transcript.name,
        "latency_mean": round(summary.mean, 2) if summary else None,
        "latency_p90": round(summary.p90, 2) if summary else None,
        "stages": {k: round(v, 2) for k, v in summary.stages.items()} if summary else {},
        # Một câu hỏi bị tách thành nhiều lượt nghĩa là bot đã tưởng người dùng nói xong.
        "cut_off": sum(len(t["heard"]) > 1 for t in turns),
        "turns": turns,
    }
    path = LOG_DIR / f"bench-{name}.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("configs", nargs="+", help='"tên" hoặc "tên:BIẾN=giá trị,BIẾN2=giá trị"')
    for spec in parser.parse_args().configs:
        name, _, raw = spec.partition(":")
        overrides = dict(item.split("=", 1) for item in raw.split(",") if item)
        result = await run_config(name, overrides)
        print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    asyncio.run(main())
