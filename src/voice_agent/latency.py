"""Đo latency tự động cho mỗi lượt hỏi đáp (bài nâng cao C).

Latency = từ lúc người dùng thật sự ngừng nói đến lúc bot phát âm thanh đầu tiên, gồm cả thời
gian VAD chờ im lặng. Pipecat có sẵn observer đo mốc thời gian; ``LatencyRecorder`` ghi kết quả
vào transcript JSONL. Phần tính thống kê viết thuần Python để test offline.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from .transcript import TranscriptLogger, read_transcript

LATENCY_EVENT = "latency"

# Tên các chặng do Pipecat đặt -> tên tiếng Việt khi in ra. Chặng lạ được in nguyên tên gốc.
STAGE_NAMES = {
    "endpointing_wait": "VAD chờ im lặng",
    "transcription": "STT",
    "turn_detection": "Xác định hết lượt",
    "llm_inference": "LLM",
    "llm_tool_call": "LLM viết lệnh gọi tool",
    "function_handler": "Tra tài liệu",
    "sentence_aggregation": "Gom đủ câu đầu",
    "speech_synthesis": "TTS",
    "output_transport": "Đưa ra loa",
}


@dataclass(frozen=True)
class LatencySummary:
    count: int
    mean: float
    p90: float
    stages: dict[str, float]  # trung bình mỗi chặng, tính trên mọi lượt


def percentile(values: list[float], q: float) -> float:
    """Phân vị theo nearest-rank: giá trị nhỏ nhất mà ít nhất q% số đo không vượt quá."""
    if not values:
        raise ValueError("Không có số đo nào")
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q / 100 * len(ordered)) - 1)]


def latency_rows(rows: Iterable[dict]) -> list[dict]:
    return [r for r in rows if r.get("event") == LATENCY_EVENT]


def summarize(rows: Iterable[dict]) -> LatencySummary | None:
    """Tổng hợp các dòng latency. Trả về None nếu transcript chưa có số đo."""
    turns = latency_rows(rows)
    if not turns:
        return None
    totals = [float(r["latency_secs"]) for r in turns]
    stages: dict[str, float] = {}
    for row in turns:
        for name, secs in row.get("stages", {}).items():
            stages[name] = stages.get(name, 0.0) + secs
    return LatencySummary(
        count=len(totals),
        mean=sum(totals) / len(totals),
        p90=percentile(totals, 90),
        stages={name: total / len(totals) for name, total in stages.items()},
    )


def summarize_files(paths: Iterable[Path]) -> LatencySummary | None:
    return summarize(row for path in paths for row in read_transcript(Path(path)))


def record_breakdown(transcript: TranscriptLogger, breakdown) -> None:
    """Ghi một lượt đo của Pipecat vào transcript. Bỏ qua câu chào vì không có ai hỏi."""
    if breakdown.measured_from != "user_silence":
        return
    stages: dict[str, float] = {}
    for part in breakdown.contributions:
        stages[part.key] = stages.get(part.key, 0.0) + part.duration_secs
    transcript.write_event(
        LATENCY_EVENT,
        latency_secs=round(breakdown.total_secs, 3),
        stages={name: round(secs, 3) for name, secs in stages.items()},
    )


def build_latency_observer(transcript: TranscriptLogger):
    from pipecat.observers.user_bot_latency_observer import UserBotLatencyObserver

    observer = UserBotLatencyObserver()

    @observer.event_handler("on_latency_breakdown")
    async def on_latency_breakdown(_observer, breakdown):
        record_breakdown(transcript, breakdown)

    return observer
