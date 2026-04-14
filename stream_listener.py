"""
Connects to an HTTP radio stream, decodes it to raw PCM via ffmpeg,
and yields PCM bytes in fixed-size chunks ready for Vosk.

The ffmpeg process reads directly from the stream URL — no intermediate
buffering in Python — which keeps latency as low as possible.
"""

import subprocess
import time
from collections.abc import Generator

import imageio_ffmpeg

SAMPLE_RATE = 16000
# 0.25 seconds of audio per chunk at 16kHz 16-bit mono
# (16000 samples/sec * 2 bytes/sample * 0.25 sec = 8000 bytes)
PCM_CHUNK_BYTES = 8000

RECONNECT_DELAY_SECONDS = 3
MAX_RECONNECT_ATTEMPTS = 10


def stream_audio_pcm(
    stream_url: str,
    sample_rate: int = SAMPLE_RATE,
    chunk_bytes: int = PCM_CHUNK_BYTES,
) -> Generator[bytes, None, None]:
    """
    Yields raw PCM chunks (16-bit signed LE, mono) from an HTTP audio stream.
    Reconnects automatically on stream drop.
    """
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    attempts = 0

    while True:
        print(f"[stream] Connecting to {stream_url} ...")
        proc = None
        try:
            proc = subprocess.Popen(
                [
                    ffmpeg_exe,
                    "-reconnect", "1",
                    "-reconnect_streamed", "1",
                    "-reconnect_delay_max", "5",
                    "-i", stream_url,
                    "-f", "s16le",           # raw PCM output format
                    "-acodec", "pcm_s16le",
                    "-ar", str(sample_rate), # resample to target rate
                    "-ac", "1",              # downmix to mono
                    "pipe:1",                # write to stdout
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
            print("[stream] Connected. Streaming audio...")
            attempts = 0  # reset on successful connect

            while True:
                data = proc.stdout.read(chunk_bytes)
                if not data:
                    print("[stream] Stream ended or connection lost.")
                    break
                yield data

        except KeyboardInterrupt:
            print("\n[stream] Stopped by user.")
            return
        except Exception as e:
            print(f"[stream] Error: {e}")
        finally:
            if proc and proc.poll() is None:
                proc.terminate()
                proc.wait()

        attempts += 1
        if attempts >= MAX_RECONNECT_ATTEMPTS:
            print(f"[stream] Max reconnect attempts ({MAX_RECONNECT_ATTEMPTS}) reached. Giving up.")
            return

        print(f"[stream] Reconnecting in {RECONNECT_DELAY_SECONDS}s (attempt {attempts}/{MAX_RECONNECT_ATTEMPTS})...")
        time.sleep(RECONNECT_DELAY_SECONDS)
