"""
auto_WiW — 103.3 The Trail listener
Transcribes the radio stream in real time and alerts on "Win It Wednesday".

Outputs:
  events/YYYY-MM-DD/event_NNN_HH-MM-SS/   one folder per detection
      audio.wav         30s pre + 15s post detection
      transcript.txt    post-detection transcript
      event.json        metadata

  events/YYYY-MM-DD/full_transcript.txt   every line of transcription all day
"""

import os
from datetime import datetime
from dotenv import load_dotenv

from stream_listener import stream_audio_pcm
from transcriber import VoskTranscriber
from keyword_detector import KeywordDetector
from event_recorder import EventRecorder

load_dotenv()

STREAM_URL = os.getenv("STREAM_URL", "https://ice9.securenetsystems.net/KDTR")
MODEL_PATH = os.getenv("VOSK_MODEL_PATH", "models/vosk-model-en-us-0.22")
SAMPLE_RATE = 16000
EVENTS_ROOT = "events"


def get_daily_log() -> object:
    """Open (or append to) today's full_transcript.txt and return the file handle."""
    date_str = datetime.now().strftime("%Y-%m-%d")
    day_dir = os.path.join(EVENTS_ROOT, date_str)
    os.makedirs(day_dir, exist_ok=True)
    path = os.path.join(day_dir, "full_transcript.txt")
    f = open(path, "a", encoding="utf-8")
    f.write(f"\n--- Session started {datetime.now().isoformat()} ---\n")
    f.flush()
    return f


def main():
    transcriber = VoskTranscriber(MODEL_PATH, SAMPLE_RATE)
    detector    = KeywordDetector()
    recorder    = EventRecorder()
    log         = get_daily_log()

    try:
        for audio_chunk in stream_audio_pcm(STREAM_URL, SAMPLE_RATE):

            # Always feed audio to the recorder (keeps rolling pre-buffer warm,
            # and accumulates post-detection audio when capturing)
            capture_done = recorder.feed_audio(audio_chunk)

            if capture_done:
                event_dir = recorder.save_event()
                print(f"[recorder] Event saved → {event_dir}\n")

            result = transcriber.process_chunk(audio_chunk)
            text   = result["text"]

            if not text:
                continue

            # Console output
            label = "~" if result["type"] == "partial" else " "
            line  = f"[{label}] {text}"
            print(line)

            # Daily log — write finals only to keep the file readable
            if result["type"] == "final":
                ts = datetime.now().strftime("%H:%M:%S")
                log.write(f"{ts}  {text}\n")
                log.flush()

            # Feed transcript to recorder during post-detection capture
            recorder.feed_transcript(text, result["type"])

            # Keyword detection
            if detector.feed(text):
                print("\n" + "=" * 60)
                print("  *** WIN IT WEDNESDAY DETECTED ***")
                print(f"  Triggered by: \"{text}\"")
                print("=" * 60 + "\n")
                log.write(f"\n*** WIN IT WEDNESDAY DETECTED — trigger: {text} ***\n\n")
                log.flush()

                recorder.start_capture(text)
                detector.reset()

    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        transcriber.close()
        log.write(f"\n--- Session ended {datetime.now().isoformat()} ---\n")
        log.close()


if __name__ == "__main__":
    main()
