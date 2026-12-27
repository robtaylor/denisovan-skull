# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "imageio-ffmpeg", "numpy"]
# ///
"""Make a captioned video of the sliders at work:  uv run scripts/video.py [--sheet]

Needs output/denisovan_rig.blend. The narration is added if scripts/narrate.py has recorded it. Writes output/denisovan_video.mp4, or with --sheet a quick page of stills.
scripts/storyboard.py says what happens and when.
"""
import json
import logging
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import narrate
import storyboard
from colours import PROVENANCE, SUPPORT

logging.basicConfig(level=logging.INFO, format="%(relativeCreated)6d ms  %(message)s")
log = logging.getLogger("video")
ROOT = Path(__file__).resolve().parent.parent
RIG = ROOT / "output/denisovan_rig.blend"
SIZE = 1920, 1080
WORKERS = 3         # copies of Blender sharing the graphics card
FADE = .4           # seconds for a caption to appear
LEAD, TAIL = .1, .7     # quiet seconds before and after each clip; clips start with half a second of their own
LOUDNESS = .18          # level each clip is brought to: root mean square of its louder parts, where 1 is full scale
BACKGROUND = 57, 57, 57     # of the credits; the same grey as the rendered pictures
WHITE, GREY, ACCENT = (240, 240, 238), (178, 182, 188), (232, 172, 92)
RATE = 44100        # sound samples a second, as ZONOS3-Mini makes them
PANEL = 720         # width of the captions, in pixels
LEGENDS = {
    "bone": [(PROVENANCE["original"], "Scanned fossil"), (PROVENANCE["mirrored"], "Mirror image"),
             (PROVENANCE["stretched"], "Stretched to fit"), (PROVENANCE["invented"], "Invented bone and teeth"),
             ((140, 45, 55), "Invented muscle")],       # between the two fibre colours in rig.py
    "skin": [(SUPPORT["supported"], "Bone and tissue data"), (SUPPORT["partly"], "Weaker"), (SUPPORT["guess"], "Guess")]}


class VideoError(Exception):
    """Blender or ffmpeg failed."""


def blender(*args: str) -> list[str]:
    """Command that opens the rig without a window."""
    mac = Path("/Applications/Blender.app/Contents/MacOS/Blender")
    return [str(mac) if mac.exists() else "blender", "-b", str(RIG), "--python-exit-code", "1", *args]


def slider_info() -> dict[str, dict[str, float]]:
    """Default, min and max of every slider in the rig."""
    code = ("import bpy, json; c = bpy.data.objects['CONTROLS']; print('INFO' + json.dumps({k: {n: c.id_properties_ui(k)"
            ".as_dict()[n] for n in ('default', 'min', 'max')} for k, v in c.items() if isinstance(v, float)}))")
    text = subprocess.run(blender("--python-expr", code), capture_output=True, text=True, check=False).stdout
    found = [row[4:] for row in text.splitlines() if row.startswith("INFO")]
    if not found:
        raise VideoError(f"can't read the sliders from {RIG}:\n{text[-2000:]}")
    return json.loads(found[0])


def render(frames: dict[str, dict[str, float]], folder: Path) -> None:
    """Save a picture for each named set of camera and slider values."""
    jobs, workers = [], min(WORKERS, len(frames))
    for i in range(workers):
        todo, log_file = folder / f"frames{i}.json", folder / f"log{i}.txt"
        todo.write_text(json.dumps(dict(list(frames.items())[i::workers])))
        with log_file.open("w") as f:
            jobs.append((log_file, subprocess.Popen(
                blender("-P", str(ROOT / "scripts/video_frames.py"), "--", str(todo), str(folder), *map(str, SIZE)),
                stdout=f, stderr=subprocess.STDOUT)))
    failed = [log_file for log_file, job in jobs if job.wait()]
    if failed:
        raise VideoError(f"Blender failed:\n{failed[0].read_text()[-2000:]}")


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path, index in (("/System/Library/Fonts/HelveticaNeue.ttc", 1 if bold else 0),
                        ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", 0)):
        try:
            return ImageFont.truetype(path, size, index=index)
        except OSError:
            continue
    return ImageFont.load_default(size)


TITLE, BODY, SMALL = font(54, True), font(31), font(25)


def wrap(text: str, face, width: float) -> list[str]:
    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        lines = [*lines[:-1], longer] if face.getlength(longer) <= width else [*lines, word]
    return lines


def caption(chapter: storyboard.Chapter, now: dict[str, float], info: dict) -> Image.Image:
    """Transparent overlay with the chapter's words, sliders and colour key."""
    image = Image.new("RGBA", (PANEL, SIZE[1]))
    d, x, y, width = ImageDraw.Draw(image), 90, 170, 590
    for text, face, colour, step in ((chapter.title, TITLE, WHITE, 64), (chapter.text, BODY, GREY, 43)):
        for row in wrap(text, face, width):
            d.text((x, y), row, colour, font=face)
            y += step
        y += 22
    y += 20
    for name in chapter.sliders:
        lo, hi = info[name]["min"], info[name]["max"]
        q = (now[name] - lo) / (hi - lo)
        d.text((x, y), name, WHITE, font=SMALL)
        d.text((x + width, y), f"{now[name]:.{1 if hi > 5 else 2}f}", ACCENT, font=SMALL, anchor="ra")
        d.rounded_rectangle((x, y + 42, x + width, y + 48), 3, (75, 79, 86))
        d.rounded_rectangle((x, y + 42, x + max(6, width * q), y + 48), 3, ACCENT)
        d.ellipse((x + width * q - 10, y + 35, x + width * q + 10, y + 55), WHITE)
        y += 82
    for colour, text in LEGENDS.get(chapter.legend, []):
        d.rounded_rectangle((x, y + 6, x + 26, y + 32), 5, colour)
        d.text((x + 42, y + 2), text, GREY, font=SMALL)
        y += 44
    return image


def credits_page(spoken: bool) -> Image.Image:
    page = Image.new("RGB", SIZE, BACKGROUND)
    d, y = ImageDraw.Draw(page), 55
    d.text((150, y), "Sources and credits", WHITE, font=TITLE)
    y += 95
    for i, (what, who) in enumerate([*storyboard.CREDITS, *([storyboard.NARRATOR] if spoken else [])]):
        d.text((150, y), what, ACCENT, font=SMALL)
        for row in wrap(who, BODY, SIZE[0] - 300):
            y += 36
            d.text((150, y), row, WHITE if i == 0 else GREY, font=BODY)
        y += 54
    assert y - 54 + 40 < SIZE[1], "the credits don't fit on the page"
    return page


def soundtrack(clips: list[Path], starts: list[int], frames: int, path: Path) -> None:
    """One sound file with each clip a moment after its chapter starts."""
    sound = np.zeros(round(frames / storyboard.FPS * RATE))
    for file, start in zip(clips, starts, strict=True):
        with wave.open(str(file)) as w:
            assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, RATE), file
            data = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
        gain = LOUDNESS / np.sqrt(np.mean(data[np.abs(data) > .01] ** 2))
        data = data * min(gain, .95 / np.abs(data).max())
        soft = RATE // 50
        data[-soft:] *= np.linspace(1, 0, soft)         # no click at the end
        at = round((start / storyboard.FPS + LEAD) * RATE)
        sound[at:at + len(data)] += data
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", ""))
        w.writeframes((sound * 32767).astype(np.int16).tobytes())


def compose(picture: Path, overlay: Image.Image, strength: float) -> Image.Image:
    base = Image.open(picture).convert("RGB")
    mask = overlay.getchannel("A").point(lambda a: round(a * strength))
    base.paste(overlay.convert("RGB"), (0, 0), mask)
    return base


def main(sheet: bool) -> None:
    info = slider_info()
    clips = [narrate.clip(chapter) for chapter in storyboard.CHAPTERS]
    spoken = all(c.exists() for c in clips)
    lengths = [narrate.seconds(c) + LEAD + TAIL if spoken else 0 for c in clips]
    line, moves = storyboard.timeline({k: v["default"] for k, v in info.items()}, lengths)
    log.info("with narration" if spoken else "no narration: scripts/narrate.py hasn't recorded every chapter")
    log.info("%d frames, %.0f seconds", len(line), len(line) / storyboard.FPS)
    fade = round(FADE * storyboard.FPS)
    first = {}                      # frames that look the same are rendered once
    source = [first.setdefault(tuple(now.items()), n) for n, (_, now) in enumerate(line)]
    ends = [n for n in range(len(line)) if n + 1 == len(line) or line[n + 1][0] != line[n][0]]
    starts = [0, *(n + 1 for n in ends[:-1])]
    wanted = [n - fade for n in moves] if sheet else range(len(line))       # stills: where each move ends

    last, final_page = len(starts) - 1, credits_page(spoken)

    def finished(n: int, folder: Path) -> Image.Image:
        chapter, now = line[n]
        strength = min(1, (n - starts[chapter] + 1) / fade, (ends[chapter] - n + 1) / fade)
        if chapter == last:
            return Image.blend(Image.new("RGB", SIZE, BACKGROUND), final_page, strength)
        return compose(folder / f"{source[n]:05d}.png", caption(storyboard.CHAPTERS[chapter], now, info), strength)

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        render({f"{n:05d}": line[n][1] for n in sorted({source[n] for n in wanted if line[n][0] != last})}, folder)
        log.info("rendered")
        if sheet:
            small = SIZE[0] // 4, SIZE[1] // 4
            page = Image.new("RGB", (small[0] * 6, small[1] * -(-len(wanted) // 6)))
            for i, n in enumerate(wanted):
                page.paste(finished(n, folder).resize(small), (i % 6 * small[0], i // 6 * small[1]))
            page.save(ROOT / "output/denisovan_video_sheet.png")
            return
        out = ROOT / "output/denisovan_video.mp4"
        sound = {}
        if spoken:
            soundtrack(clips, starts, len(line), folder / "sound.wav")
            sound = {"audio_path": str(folder / "sound.wav"), "audio_codec": "aac"}
        writer = imageio_ffmpeg.write_frames(str(out), SIZE, fps=storyboard.FPS, codec="libx264", quality=None, macro_block_size=8, **sound,
                                             output_params=["-crf", "19", "-preset", "medium", "-movflags", "+faststart"])
        writer.send(None)
        for n in wanted:
            writer.send(finished(n, folder).tobytes())
        writer.close()
        log.info("wrote %s", out)


if __name__ == "__main__":
    try:
        main("--sheet" in sys.argv[1:])
    except VideoError as e:
        sys.exit(str(e))
