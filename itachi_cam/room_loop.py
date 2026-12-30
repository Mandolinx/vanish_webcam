"""A short clip of the empty room that repeats without a visible cut."""

from __future__ import annotations

import cv2
import numpy as np

FADE_SECONDS = 0.5


class RoomLoop:
    def __init__(self, seconds: float) -> None:
        self.seconds = seconds
        # JPEG: 30 seconds of raw 720p video would need about 2.5 GB.
        self.frames: list[np.ndarray] = []
        self.fps = 0.0

    def add(self, frame: np.ndarray) -> None:
        self.frames.append(cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 92])[1])

    def finish(self) -> None:
        """Dissolve the end of the clip into its beginning, so the repeat has no jump."""
        count = len(self.frames)
        self.fps = count / self.seconds
        fade = min(count // 2, round(FADE_SECONDS * self.fps))
        clip, self.frames = self.frames, self.frames[:count - fade]
        for i in range(fade):
            weight = (i + 1) / (fade + 1)
            ending, beginning = (cv2.imdecode(clip[j], cv2.IMREAD_COLOR) for j in (count - fade + i, i))
            blended = cv2.addWeighted(beginning, weight, ending, 1 - weight, 0)
            self.frames[i] = cv2.imencode(".jpg", blended, [cv2.IMWRITE_JPEG_QUALITY, 92])[1]

    def frame_at(self, seconds: float) -> np.ndarray:
        return cv2.imdecode(self.frames[int(seconds * self.fps) % len(self.frames)], cv2.IMREAD_COLOR)
