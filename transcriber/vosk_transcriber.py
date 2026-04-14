import json
from vosk import Model, KaldiRecognizer

from .base import TranscriberBase


class VoskTranscriber(TranscriberBase):
    """
    Local transcription using Vosk / Kaldi.

    Expects raw PCM audio: 16kHz, 16-bit signed little-endian, mono.
    No network calls — runs entirely on CPU.
    """

    def __init__(self, model_path: str, sample_rate: int = 16000):
        print(f"Loading Vosk model from: {model_path}")
        self.model = Model(model_path)
        self.recognizer = KaldiRecognizer(self.model, sample_rate)
        self.recognizer.SetWords(False)  # word-level timestamps off — reduces overhead
        print("Vosk model loaded.")

    def process_chunk(self, audio_chunk: bytes) -> dict:
        if self.recognizer.AcceptWaveform(audio_chunk):
            result = json.loads(self.recognizer.Result())
            return {"type": "final", "text": result.get("text", "").strip()}
        else:
            partial = json.loads(self.recognizer.PartialResult())
            return {"type": "partial", "text": partial.get("partial", "").strip()}

    def close(self):
        pass  # Vosk model is GC'd
