# /// script
# requires-python = ">=3.10"
# dependencies = ["imageio-ffmpeg"]
# ///
"""Record the narration for scripts/video.py with ElevenLabs:  uv run scripts/narrate.py

The words are in scripts/storyboard.py. Needs an ElevenLabs key, as ELEVEN_LABS_KEY in the environment or in .env.
Clips go to output/narration/, and only changed chapters are recorded, because each one uses up credits.
"""
import hashlib
import json
import logging
import os
import subprocess
import sys
import urllib.error
import urllib.request
import wave
from pathlib import Path

import imageio_ffmpeg

import storyboard

log = logging.getLogger("narrate")
ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "output/narration"
SERVER = "https://api.elevenlabs.io/v1/text-to-speech/"
VOICE = "j57KDF72L6gxbLk4sOo5"      # George, a Northern English voice from the ElevenLabs voice library. Needs a paid plan
MODEL = "eleven_v4"
SEED = 7                # change it for a different take


class NarrationError(Exception):
    """There is no key, or ElevenLabs refused a request."""


def clip(chapter: storyboard.Chapter) -> Path:
    """Where a chapter's recording lives. The name changes with the words, voice, model and seed."""
    key = json.dumps([VOICE, MODEL, SEED, chapter.say])
    return FOLDER / f"{hashlib.sha256(key.encode()).hexdigest()[:16]}.wav"


def seconds(path: Path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def api_key() -> str:
    file = ROOT / ".env"
    rows = file.read_text().splitlines() if file.exists() else []
    saved = dict(row.removeprefix("export ").split("=", 1) for row in rows if "=" in row and not row.startswith("#"))
    key = os.environ.get("ELEVEN_LABS_KEY") or saved.get("ELEVEN_LABS_KEY", "").strip().strip("\"'")
    if not key:
        raise NarrationError(f"no ELEVEN_LABS_KEY in the environment or in {file}")
    return key


def record(text: str, key: str, path: Path) -> None:
    body = {"text": text, "model_id": MODEL, "seed": SEED}
    request = urllib.request.Request(f"{SERVER}{VOICE}?output_format=mp3_44100_128", json.dumps(body).encode(),
                                     {"Content-Type": "application/json", "xi-api-key": key})
    try:
        with urllib.request.urlopen(request, timeout=300) as reply:
            sound = reply.read()
    except urllib.error.HTTPError as e:
        raise NarrationError(f"ElevenLabs: {e.code} {e.read().decode()[:500]}") from e
    except urllib.error.URLError as e:
        raise NarrationError(f"can't reach ElevenLabs: {e.reason}") from e
    # video.py wants plain 44.1 kHz mono sound
    done = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-i", "-", "-ac", "1", "-ar", "44100",
                           "-c:a", "pcm_s16le", str(path)], input=sound, capture_output=True, check=False)
    if done.returncode:
        path.unlink(missing_ok=True)
        raise NarrationError(f"can't convert the recording: {done.stderr.decode()[:500]}")


def main() -> None:
    todo = [c for c in storyboard.CHAPTERS if not clip(c).exists()]
    if todo:
        key = api_key()
        FOLDER.mkdir(parents=True, exist_ok=True)
        log.info("recording %d chapters, %d characters", len(todo), sum(len(c.say) for c in todo))
        for chapter in todo:
            record(chapter.say, key, clip(chapter))
    for chapter in storyboard.CHAPTERS:
        log.info("%5.1f s  %s  %s", seconds(clip(chapter)), clip(chapter).name, chapter.title)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        main()
    except NarrationError as e:
        sys.exit(str(e))
