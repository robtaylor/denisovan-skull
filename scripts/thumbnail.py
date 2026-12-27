# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "imageio-ffmpeg", "numpy"]
# ///
"""Make a thumbnail for the video, half fossil and half face:  uv run scripts/thumbnail.py

Needs output/denisovan_rig.blend. Writes output/denisovan_thumbnail.jpg at YouTube's size, 1280 x 720.
"""
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

import storyboard
import video

HEADLINE = ["What did", "Denisovans", "look like?"]
CAMERA = {"turn": 0, "tilt": 2, "width": 440, "height": -34}
MIDLINE = round(video.SIZE[0] * (.5 + storyboard.SHIFT))        # the middle of the head


def main() -> None:
    now = {k: v["default"] for k, v in video.slider_info().items()} | CAMERA
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        video.render({"face": now, "bone": now | {"skin_opacity": 0}}, folder)
        page, face = (Image.open(folder / f"{name}.png").convert("RGB") for name in ("bone", "face"))
    page.paste(face.crop((MIDLINE, 0, *video.SIZE)), (MIDLINE, 0))
    d = ImageDraw.Draw(page)
    d.line((MIDLINE, 0, MIDLINE, video.SIZE[1]), video.WHITE, 5)
    words = Image.new("RGBA", video.SIZE)
    w, big = ImageDraw.Draw(words), video.font(146, True)
    for i, row in enumerate(HEADLINE):
        w.text((70, 270 + 168 * i), row, video.ACCENT if i == 1 else video.WHITE, font=big)
    shadow = Image.new("RGBA", video.SIZE, (0, 0, 0, 255))
    shadow.putalpha(words.getchannel("A").filter(ImageFilter.GaussianBlur(14)))
    for layer in (shadow, shadow, words):
        page.paste(layer.convert("RGB"), (0, 0), layer.getchannel("A"))
    page.resize((1280, 720), Image.Resampling.LANCZOS).save(video.ROOT / "output/denisovan_thumbnail.jpg", quality=93)


if __name__ == "__main__":
    main()
