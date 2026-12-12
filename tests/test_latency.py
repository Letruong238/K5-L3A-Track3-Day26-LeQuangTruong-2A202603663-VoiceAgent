from __future__ import annotations

from types import SimpleNamespace

import pytest

from voice_agent.cli import main
from voice_agent.latency import build_latency_observer, percentile, record_breakdown, summarize
from voice_agent.transcript import TranscriptLogger, read_transcript


def make_breakdown(total: float, measured_from: str = "user_silence", **stages: float):
    parts = [SimpleNamespace(key=k, duration_secs=v) for k, v in stages.items()]
    return SimpleNamespace(total_secs=total, measured_from=measured_from, contributions=parts)


def test_percentile_nearest_rank():
    assert percentile([3.0, 1.0, 2.0], 90) == 3.0
    assert percentile([float(i) for i in range(1, 11)], 90) == 9.0
    assert percentile([1.5], 90) == 1.5
    with pytest.raises(ValueError):
        percentile([], 90)


def test_record_then_summarize(tmp_path):
    log = TranscriptLogger("t1", log_dir=tmp_path)
    log.write("user", "câu hỏi")
    record_breakdown(log, make_breakdown(1.0, stt=0.4, llm_inference=0.6))
    record_breakdown(log, make_breakdown(2.0, stt=0.4, llm_inference=1.6))
    summary = summarize(read_transcript(log.path))
    assert summary.count == 2
    assert summary.mean == pytest.approx(1.5)
    assert summary.p90 == 2.0
    assert summary.stages == pytest.approx({"stt": 0.4, "llm_inference": 1.1})


def test_repeated_stage_is_summed(tmp_path):
    """Lượt có gọi tool đi qua LLM hai lần, phải cộng cả hai."""
    log = TranscriptLogger("t2", log_dir=tmp_path)
    breakdown = make_breakdown(1.5)
    breakdown.contributions = [
        SimpleNamespace(key="llm_inference", duration_secs=0.5),
        SimpleNamespace(key="llm_inference", duration_secs=1.0),
    ]
    record_breakdown(log, breakdown)
    assert read_transcript(log.path)[0]["stages"] == {"llm_inference": 1.5}


def test_greeting_is_not_a_turn(tmp_path):
    log = TranscriptLogger("t3", log_dir=tmp_path)
    record_breakdown(log, make_breakdown(0.9, measured_from="client_connected"))
    assert not log.path.exists()


async def test_observer_measures_from_real_silence(tmp_path):
    """Chạy frame thật qua observer: latency phải gồm cả stop_secs của VAD."""
    import time

    from pipecat.frames.frames import BotStartedSpeakingFrame, VADUserStoppedSpeakingFrame
    from pipecat.processors.frame_processor import FrameDirection

    log = TranscriptLogger("t4", log_dir=tmp_path)
    observer = build_latency_observer(log)
    source = SimpleNamespace(name="test")
    for frame in (
        VADUserStoppedSpeakingFrame(timestamp=time.time(), stop_secs=0.6),
        BotStartedSpeakingFrame(),
    ):
        await observer.on_push_frame(
            SimpleNamespace(frame=frame, direction=FrameDirection.DOWNSTREAM, source=source)
        )
    await observer.cleanup()  # chờ event handler chạy xong
    (row,) = read_transcript(log.path)
    assert row["event"] == "latency"
    assert 0.6 <= row["latency_secs"] < 1.0


def test_cli_latency(tmp_path, capsys):
    log = TranscriptLogger("t5", log_dir=tmp_path)
    record_breakdown(log, make_breakdown(1.25, transcription=0.3))
    assert main(["latency", str(tmp_path / "transcript-*.jsonl")]) == 0
    out = capsys.readouterr().out
    assert "1.25s" in out and "STT" in out
    assert main(["latency", str(tmp_path / "khong-co.jsonl")]) == 1
