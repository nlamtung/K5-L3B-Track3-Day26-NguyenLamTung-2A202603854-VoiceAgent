"""Đo latency tự động theo từng lượt nói (Bài nâng cao C).

Ghi nhận mốc thời gian ``UserStoppedSpeakingFrame`` → ``BotStartedSpeakingFrame``,
tính độ trễ phản hồi (giây) và lưu vào file transcript JSONL cùng phiên hội thoại.
"""

from __future__ import annotations

import math
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from .transcript import TranscriptLogger, read_transcript


@dataclass(frozen=True)
class LatencySummary:
    count: int
    mean: float
    p50: float
    p90: float
    min_val: float
    max_val: float


def percentile(values: list[float], p: float) -> float:
    """Tính phân vị thứ ``p`` (0..100) theo nội suy tuyến tính."""
    if not values:
        raise ValueError("Danh sách latency rỗng")
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (p / 100.0) * (len(ordered) - 1)
    lo = math.floor(rank)
    hi = math.ceil(rank)
    if lo == hi:
        return ordered[lo]
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (rank - lo)


def summarize_latencies(values: Iterable[float]) -> LatencySummary | None:
    """Tổng hợp thống kê latency (số lượt, trung bình, p50, p90, min, max)."""
    nums = [float(v) for v in values]
    if not nums:
        return None
    return LatencySummary(
        count=len(nums),
        mean=round(sum(nums) / len(nums), 3),
        p50=round(percentile(nums, 50), 3),
        p90=round(percentile(nums, 90), 3),
        min_val=round(min(nums), 3),
        max_val=round(max(nums), 3),
    )


def extract_latencies(paths: Iterable[Path]) -> list[float]:
    """Đọc các giá trị ``latency_s`` từ một hoặc nhiều file transcript JSONL."""
    latencies: list[float] = []
    for path in paths:
        for row in read_transcript(path):
            val = row.get("latency_s")
            if isinstance(val, (int, float)) and val >= 0:
                latencies.append(float(val))
    return latencies


class TurnLatencyTracker:
    """Bộ theo dõi latency thuần Python (không phụ thuộc Pipecat để dễ unit test)."""

    def __init__(
        self,
        transcript: TranscriptLogger,
        clock: Callable[[], float] = time.monotonic,
    ):
        self._transcript = transcript
        self._clock = clock
        self._user_stopped_at: float | None = None
        self.latencies: list[float] = []

    def on_user_stopped_speaking(self) -> None:
        self._user_stopped_at = self._clock()

    def on_bot_started_speaking(self) -> float | None:
        if self._user_stopped_at is None:
            return None
        latency_s = round(max(0.0, self._clock() - self._user_stopped_at), 3)
        self._user_stopped_at = None
        self.latencies.append(latency_s)
        self._transcript.write("latency", f"{latency_s:.3f}s", latency_s=latency_s)
        return latency_s


def build_latency_observer(transcript: TranscriptLogger):
    """Tạo Pipecat ``BaseObserver`` ghi latency mỗi lượt vào ``transcript``."""
    from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame
    from pipecat.observers.base_observer import BaseObserver, FramePushed

    tracker = TurnLatencyTracker(transcript)

    class TurnLatencyObserver(BaseObserver):
        def __init__(self) -> None:
            super().__init__()
            self.tracker = tracker
            self._seen_frame_ids: set[int] = set()

        async def on_push_frame(self, data: FramePushed) -> None:
            frame = data.frame
            frame_id = id(frame)
            if frame_id in self._seen_frame_ids:
                return
            if isinstance(frame, UserStoppedSpeakingFrame):
                self._seen_frame_ids.add(frame_id)
                self.tracker.on_user_stopped_speaking()
            elif isinstance(frame, BotStartedSpeakingFrame):
                self._seen_frame_ids.add(frame_id)
                self.tracker.on_bot_started_speaking()

    return TurnLatencyObserver()
