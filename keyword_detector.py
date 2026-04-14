"""
Detects "win it wednesday" (and common mishearings) in a rolling
text buffer assembled from transcription chunks.

The buffer holds the last N words so that the target phrase is caught
even if it spans two consecutive Vosk results.
"""

import re
from collections import deque

TARGET_PHRASE = "win it wednesday"
BUFFER_WORDS = 30  # rolling window — enough to always cover the 3-word phrase


def _normalize(text: str) -> str:
    """Lowercase and strip punctuation."""
    return re.sub(r"[^a-z0-9 ]", "", text.lower())


# Variations to tolerate common STT mishearings
_VARIANTS = [
    "win it wednesday",
    "win a wednesday",
    "winning wednesday",
    "win wednesday",
]


class KeywordDetector:
    def __init__(self):
        self._buffer: deque[str] = deque(maxlen=BUFFER_WORDS)

    def feed(self, text: str) -> bool:
        """
        Add transcribed text to the rolling buffer.
        Returns True if a target phrase is detected in the current buffer.
        """
        words = _normalize(text).split()
        self._buffer.extend(words)
        return self._check()

    def _check(self) -> bool:
        window = " ".join(self._buffer)
        for variant in _VARIANTS:
            if variant in window:
                return True
        return False

    def reset(self):
        self._buffer.clear()
