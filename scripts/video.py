# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "imageio-ffmpeg"]
# ///
"""Make a captioned video of the sliders at work:  uv run scripts/video.py [--sheet]

Needs output/denisovan_rig.blend. Writes output/denisovan_video.mp4, or with --sheet a quick page of stills.
scripts/storyboard.py says what happens and when.
"""
import json
import logging
import subprocess
import sys
import tempfile
from itertools import accumulate
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

import storyboard
from colours import PROVENANCE, SUPPORT

logging.basicConfig(level=logging.INFO, format="%(relativeCreated)6d ms  %(message)s")
log = logging.getLogger("video")
ROOT = Path(__file__).resolve().parent.parent
RIG = ROOT / "output/denisovan_rig.blend"
SIZE = 1920, 1080
WORKERS = 3         # copies of Blender sharing the graphics card
FADE = .4           # seconds for a caption to appear
WHITE, GREY, ACCENT = (240, 240, 238), (178, 182, 188), (232, 172, 92)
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
    jobs = []
    for i in range(WORKERS):
        todo, log_file = folder / f"frames{i}.json", folder / f"log{i}.txt"
        todo.write_text(json.dumps(dict(list(frames.items())[i::WORKERS])))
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


def compose(picture: Path, overlay: Image.Image, strength: float) -> Image.Image:
    base = Image.open(picture).convert("RGB")
    mask = overlay.getchannel("A").point(lambda a: round(a * strength))
    base.paste(overlay.convert("RGB"), (0, 0), mask)
    return base


def main(sheet: bool) -> None:
    info = slider_info()
    line = storyboard.timeline({k: v["default"] for k, v in info.items()})
    log.info("%d frames, %.0f seconds", len(line), len(line) / storyboard.FPS)
    fade = round(FADE * storyboard.FPS)
    first = {}                      # frames that look the same are rendered once
    source = [first.setdefault(tuple(now.items()), n) for n, (_, now) in enumerate(line)]
    ends = [n for n in range(len(line)) if n + 1 == len(line) or line[n + 1][0] != line[n][0]]
    starts = [0, *(n + 1 for n in ends[:-1])]
    moves = accumulate(round(step.seconds * storyboard.FPS) for chapter in storyboard.CHAPTERS for step in chapter.steps)
    wanted = [n - fade for n in moves] if sheet else range(len(line))       # stills: where each move ends

    def finished(n: int, folder: Path) -> Image.Image:
        chapter, now = line[n]
        strength = min(1, (n - starts[chapter] + 1) / fade, (ends[chapter] - n + 1) / fade)
        return compose(folder / f"{source[n]:05d}.png", caption(storyboard.CHAPTERS[chapter], now, info), strength)

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        render({f"{n:05d}": line[n][1] for n in sorted({source[n] for n in wanted})}, folder)
        log.info("rendered")
        if sheet:
            small = SIZE[0] // 4, SIZE[1] // 4
            page = Image.new("RGB", (small[0] * 6, small[1] * -(-len(wanted) // 6)))
            for i, n in enumerate(wanted):
                page.paste(finished(n, folder).resize(small), (i % 6 * small[0], i // 6 * small[1]))
            page.save(ROOT / "output/denisovan_video_sheet.png")
            return
        out = ROOT / "output/denisovan_video.mp4"
        writer = imageio_ffmpeg.write_frames(str(out), SIZE, fps=storyboard.FPS, codec="libx264", quality=None, macro_block_size=8,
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
