from abc import ABC, abstractmethod


class TranscriberBase(ABC):
    """
    Abstract base for all transcription backends.

    Implementations must accept raw PCM audio (16kHz, 16-bit, mono) and
    return a result dict on every call to process_chunk().

    Result dict schema:
        {
            "type": "partial" | "final",
            "text": str
        }

    Partial results are emitted mid-utterance (low latency, may change).
    Final results are emitted when Vosk/the backend considers an utterance done.
    """

    @abstractmethod
    def process_chunk(self, audio_chunk: bytes) -> dict:
        """Feed one PCM chunk, return transcription result."""

    def close(self):
        """Release any held resources (model handles, sockets, etc.)."""
