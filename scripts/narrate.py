# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Record the narration for scripts/video.py with ZONOS3-Mini:  uv run scripts/narrate.py

The words are in scripts/storyboard.py. A ZONOS3-Mini server must be running on this computer first:
docs/architecture/neck-and-muscles.md says how. Clips go to output/narration/, and only changed lines are recorded.
"""
import hashlib
import json
import logging
import sys
import urllib.error
import urllib.request
import wave
from pathlib import Path

import storyboard

log = logging.getLogger("narrate")
FOLDER = Path(__file__).resolve().parent.parent / "output/narration"
SERVER = "http://127.0.0.1:1919"
VOICE = "Rupert"        # start of a preset's name. Zyphra hasn't said whose voices the presets are
SEED = 7


class NarrationError(Exception):
    """The speech server isn't running, or refused a request."""


def clip(chapter: storyboard.Chapter) -> Path:
    """Where a chapter's recording lives. The name changes with the words, voice and seed."""
    return FOLDER / f"{hashlib.sha256(f'{VOICE}|{SEED}|{chapter.say}'.encode()).hexdigest()[:16]}.wav"


def seconds(path: Path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def ask(route: str, body: dict | None = None) -> bytes:
    request = urllib.request.Request(SERVER + route, json.dumps(body).encode() if body else None,
                                     {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=300) as reply:
            return reply.read()
    except urllib.error.HTTPError as e:
        raise NarrationError(f"{route}: {e.code} {e.read().decode()[:500]}") from e
    except urllib.error.URLError as e:
        raise NarrationError(f"no ZONOS3-Mini server at {SERVER}: {e.reason}") from e


def main() -> None:
    todo = [c for c in storyboard.CHAPTERS if not clip(c).exists()]
    if todo:
        speakers = json.loads(ask("/v2/speakers"))["speakers"]
        voice = next((s["id"] for s in speakers if VOICE in json.dumps(s)), None)
        if voice is None:
            raise NarrationError(f"the server has no voice called {VOICE}")
        FOLDER.mkdir(parents=True, exist_ok=True)
        for chapter in todo:
            clip(chapter).write_bytes(ask("/v2/generate", {
                "text": chapter.say, "language": "en_gb", "speaker_embedding_id": voice, "speaker_mode": "embedding",
                "seed": SEED, "stream": False, "format": "wav"}))
    for chapter in storyboard.CHAPTERS:
        log.info("%5.1f s  %s  %s", seconds(clip(chapter)), clip(chapter).name, chapter.title)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        main()
    except NarrationError as e:
        sys.exit(str(e))
