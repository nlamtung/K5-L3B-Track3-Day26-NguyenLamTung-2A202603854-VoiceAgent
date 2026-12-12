from __future__ import annotations

import pytest

from voice_agent.cli import main
from voice_agent.latency import (
    TurnLatencyTracker,
    build_latency_observer,
    extract_latencies,
    percentile,
    summarize_latencies,
)
from voice_agent.transcript import TranscriptLogger, read_transcript


def test_percentile_and_summary():
    values = [1.0, 1.2, 1.5, 1.8, 2.0, 2.5, 3.0]
    assert percentile(values, 50) == pytest.approx(1.8)
    assert percentile(values, 90) == pytest.approx(2.7)

    summary = summarize_latencies(values)
    assert summary is not None
    assert summary.count == 7
    assert summary.mean == pytest.approx(1.857)
    assert summary.p50 == pytest.approx(1.8)
    assert summary.p90 == pytest.approx(2.7)
    assert summary.min_val == pytest.approx(1.0)
    assert summary.max_val == pytest.approx(3.0)
    assert summarize_latencies([]) is None


def test_turn_latency_tracker_records_jsonl(tmp_path):
    ticks = iter([10.0, 11.45, 20.0, 21.25])
    log = TranscriptLogger("sess1", log_dir=tmp_path)
    tracker = TurnLatencyTracker(log, clock=lambda: next(ticks))

    # Bot chào lúc đầu (chưa có user nói) -> không ghi latency
    assert tracker.on_bot_started_speaking() is None

    # Lượt 1
    tracker.on_user_stopped_speaking()
    assert tracker.on_bot_started_speaking() == pytest.approx(1.45)

    # Bot phát thêm frame trong cùng lượt -> không ghi đúp
    assert tracker.on_bot_started_speaking() is None

    # Lượt 2
    tracker.on_user_stopped_speaking()
    assert tracker.on_bot_started_speaking() == pytest.approx(1.25)

    rows = read_transcript(log.path)
    assert len(rows) == 2
    assert [r["role"] for r in rows] == ["latency", "latency"]
    assert extract_latencies([log.path]) == [1.45, 1.25]


def test_cli_latency_command(tmp_path, capsys):
    log = TranscriptLogger("cli1", log_dir=tmp_path)
    log.write("user", "học bổng cần điều kiện gì")
    log.write("latency", "1.200s", latency_s=1.2)
    log.write("latency", "1.800s", latency_s=1.8)
    log.write("latency", "2.400s", latency_s=2.4)

    code = main(["latency", str(tmp_path / "transcript-*.jsonl")])
    out = capsys.readouterr().out
    assert code == 0
    assert "Số lượt đo  : 3" in out
    assert "1.800s" in out
    assert "Phân vị p90" in out


def test_cli_latency_missing_files(tmp_path, capsys):
    code = main(["latency", str(tmp_path / "nope-*.jsonl")])
    assert code == 1
    assert "Không tìm thấy" in capsys.readouterr().out


async def test_pipecat_latency_observer_handles_frames(tmp_path):
    from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame
    from pipecat.observers.base_observer import FramePushed
    from pipecat.processors.frame_processor import FrameDirection

    log = TranscriptLogger("obs1", log_dir=tmp_path)
    observer = build_latency_observer(log)

    user_frame = UserStoppedSpeakingFrame()
    bot_frame = BotStartedSpeakingFrame()

    push_user = FramePushed(
        source=None,
        destination=None,
        frame=user_frame,
        direction=FrameDirection.DOWNSTREAM,
        timestamp=0,
    )
    push_bot = FramePushed(
        source=None,
        destination=None,
        frame=bot_frame,
        direction=FrameDirection.DOWNSTREAM,
        timestamp=0,
    )

    # Cùng một frame đi qua nhiều processor chỉ tính 1 lần
    await observer.on_push_frame(push_user)
    await observer.on_push_frame(push_user)
    await observer.on_push_frame(push_bot)
    await observer.on_push_frame(push_bot)

    latencies = extract_latencies([log.path])
    assert len(latencies) == 1
    assert latencies[0] >= 0.0
