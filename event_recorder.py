"""
Records audio events when "Win It Wednesday" is detected.

Folder structure:
    events/
    └── 2026-04-15/
        └── event_001_14-32-05/
            ├── audio.wav        30s pre-detection + 15s post-detection
            ├── transcript.txt   human-readable transcript
            └── event.json       machine-readable metadata

The rolling pre-detection buffer runs constantly. When a keyword is
detected, we snapshot it, keep capturing for POST_SECONDS more, then
flush everything to disk.
"""

import json
import os
import wave
from collections import deque
from datetime import datetime

SAMPLE_RATE = 16000
SAMPLE_WIDTH = 2   # 16-bit signed
CHANNELS = 1

PRE_SECONDS = 30
POST_SECONDS = 15

PRE_BYTES  = PRE_SECONDS  * SAMPLE_RATE * SAMPLE_WIDTH
POST_BYTES = POST_SECONDS * SAMPLE_RATE * SAMPLE_WIDTH

EVENTS_ROOT = "events"


class EventRecorder:
    def __init__(self):
        # Rolling buffer of (chunk_bytes) — trims automatically to PRE_BYTES
        self._pre_chunks: deque[bytes] = deque()
        self._pre_size = 0

        self._capturing = False
        self._post_buffer = b""
        self._post_transcript: list[dict] = []

        self._detection_time: datetime | None = None
        self._trigger_text = ""

    # ------------------------------------------------------------------
    # Called every audio chunk from the stream
    # ------------------------------------------------------------------

    def feed_audio(self, chunk: bytes) -> bool:
        """
        Feed a PCM audio chunk.
        Returns True when a post-detection capture is complete and ready to save.
        """
        if not self._capturing:
            self._pre_chunks.append(chunk)
            self._pre_size += len(chunk)
            # Keep rolling buffer within PRE_BYTES
            while self._pre_size > PRE_BYTES:
                removed = self._pre_chunks.popleft()
                self._pre_size -= len(removed)
            return False
        else:
            self._post_buffer += chunk
            return len(self._post_buffer) >= POST_BYTES

    # ------------------------------------------------------------------
    # Called when keyword is detected
    # ------------------------------------------------------------------

    def start_capture(self, trigger_text: str):
        """Snapshot the rolling buffer and start collecting post-detection audio."""
        self._capturing = True
        self._detection_time = datetime.now()
        self._trigger_text = trigger_text
        self._post_buffer = b""
        self._post_transcript = []
        print(f"[recorder] Capturing {PRE_SECONDS}s pre + {POST_SECONDS}s post audio...")

    def feed_transcript(self, text: str, result_type: str):
        """Accumulate transcription lines during post-detection capture."""
        if self._capturing and text:
            self._post_transcript.append({"type": result_type, "text": text})

    # ------------------------------------------------------------------
    # Called when feed_audio returns True
    # ------------------------------------------------------------------

    def save_event(self) -> str:
        """Write audio + metadata to disk. Returns the event folder path."""
        assert self._detection_time is not None

        date_str  = self._detection_time.strftime("%Y-%m-%d")
        time_str  = self._detection_time.strftime("%H-%M-%S")
        day_dir   = os.path.join(EVENTS_ROOT, date_str)
        os.makedirs(day_dir, exist_ok=True)

        existing  = [d for d in os.listdir(day_dir) if os.path.isdir(os.path.join(day_dir, d))]
        event_num = len(existing) + 1
        event_dir = os.path.join(day_dir, f"event_{event_num:03d}_{time_str}")
        os.makedirs(event_dir, exist_ok=True)

        # Combine pre + post audio
        pre_audio  = b"".join(self._pre_chunks)
        full_audio = pre_audio + self._post_buffer[:POST_BYTES]
        duration_s = len(full_audio) / (SAMPLE_RATE * SAMPLE_WIDTH)

        # --- audio.wav ---
        wav_path = os.path.join(event_dir, "audio.wav")
        with wave.open(wav_path, "wb") as wf:
            wf.setnchannels(CHANNELS)
            wf.setsampwidth(SAMPLE_WIDTH)
            wf.setframerate(SAMPLE_RATE)
            wf.writeframes(full_audio)

        # --- event.json ---
        meta = {
            "detected_at":            self._detection_time.isoformat(),
            "trigger_transcript":     self._trigger_text,
            "pre_seconds":            PRE_SECONDS,
            "post_seconds":           POST_SECONDS,
            "audio_duration_seconds": round(duration_s, 1),
            "post_detection_transcript": self._post_transcript,
        }
        with open(os.path.join(event_dir, "event.json"), "w") as f:
            json.dump(meta, f, indent=2)

        # --- transcript.txt ---
        with open(os.path.join(event_dir, "transcript.txt"), "w") as f:
            f.write(f"Detected at : {self._detection_time.isoformat()}\n")
            f.write(f"Trigger     : {self._trigger_text}\n")
            f.write(f"Audio       : {duration_s:.1f}s  "
                    f"({PRE_SECONDS}s pre + {POST_SECONDS}s post)\n")
            f.write("\n--- Post-detection transcript ---\n")
            for entry in self._post_transcript:
                prefix = "~" if entry["type"] == "partial" else " "
                f.write(f"[{prefix}] {entry['text']}\n")

        self._reset()
        return event_dir

    # ------------------------------------------------------------------

    def _reset(self):
        self._capturing   = False
        self._post_buffer = b""
        self._post_transcript = []
        self._pre_chunks  = deque()
        self._pre_size    = 0
        self._detection_time = None
        self._trigger_text   = ""
