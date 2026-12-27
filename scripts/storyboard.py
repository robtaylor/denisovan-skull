"""What happens in the video, second by second. Used by scripts/video.py.

Plain Python with no dependencies. Every claim in a caption is backed by a decision record.
"""
from typing import NamedTuple

FPS = 24
CAMERA = {"turn": 35, "tilt": 6, "width": 640, "height": -75}   # degrees from the front, degrees up, mm across, mm


class Step(NamedTuple):
    """Ease to these camera and slider values over some seconds. None means back to the starting value."""
    seconds: float
    changes: dict[str, float | None] = {}


class Chapter(NamedTuple):
    title: str
    text: str
    steps: list[Step]
    sliders: tuple[str, ...] = ()       # shown on screen with their values
    legend: str = ""


LEFT = {"turn": 90, "tilt": 0}

CHAPTERS = [
    Chapter("One guess at a Denisovan", "The Harbin skull from China and the Penghu 1 jaw from Taiwan, joined. "
            "The rest is modelled, and much of it is guesswork.",
            [Step(1.5), Step(5, {"turn": -30})]),
    Chapter("What is really fossil?", "Two people, one skull. The missing half of the jaw is a mirror image, "
            "and all the muscles and the neck are invented.",
            [Step(3.5, {"skin_opacity": 0, "turn": 30, "width": 520, "height": -55}), Step(4, LEFT)],
            ("skin_opacity",), "bone"),
    Chapter("Do the two fossils fit?", "Not as found. With the original jaw, the back teeth collide by about 12 mm. "
            "The model makes the jaw taller (orange) to fix that.",
            [Step(1, {"width": 480, "height": -22}), Step(2, {"ramus_lengthening_mm": 0}), Step(1.5),
             Step(2.5, {"ramus_lengthening_mm": None}), Step(1)],
            ("ramus_lengthening_mm",), "bone"),
    Chapter("How strong was the bite?", "Muscles don't fossilise, and estimates for related humans conflict. "
            "The model scales them up to match Harbin's wide face.",
            [Step(1.5, {"turn": 50, "tilt": 4, "height": -28, "masseter_bulk": .6, "temporalis_bulk": .6}),
             Step(2.5, {"masseter_bulk": 2.5, "temporalis_bulk": 2.5}),
             Step(1.5, {"masseter_bulk": None, "temporalis_bulk": None}),
             Step(1.5, {"jaw_open_deg": 25, "jaw_forward_mm": 5, "jaw_drop_mm": 2}),
             Step(1.2, {"jaw_open_deg": None, "jaw_forward_mm": None, "jaw_drop_mm": None})],
            ("masseter_bulk", "temporalis_bulk", "jaw_open_deg")),
    Chapter("How was the head carried?", "No usable Denisovan neck bones have been published. This neck borrows Neanderthal "
            "proportions, and its lean is a judgement by eye.",
            [Step(1.5, {**LEFT, "width": 680, "height": -105}), Step(2, {"neck_lean_deg": 12}), Step(.7),
             Step(2.5, {"neck_lean_deg": 50}), Step(.7), Step(1.5, {"neck_lean_deg": None})],
            ("neck_lean_deg",)),
    Chapter("How much of the face is evidence?", "Bone shape and tissue depths from living adults support the green. "
            "Red parts are guesses, whatever they look like.",
            [Step(2.5, {"skin_opacity": 1, "show_evidence": 1, "show_hair": 0, "turn": 35, "tilt": 6,
                        "width": 540, "height": -60}),
             Step(4, {"turn": -20})], ("show_evidence",), "skin"),
    Chapter("What did the nose and lips look like?", "Soft parts leave little trace in bone. "
            "The same skull allows many different faces.",
            [Step(1.5, {"show_evidence": 0, "turn": 30, "width": 480, "height": -28}),
             Step(1.8, {"nose_size": 1.4, "nose_width": 1.35, "lip_fullness": 2.2}),
             Step(2, {"nose_size": .75, "nose_width": .8, "lip_fullness": .2}),
             Step(1.2, {"nose_size": None, "nose_width": None, "lip_fullness": None})],
            ("nose_size", "nose_width", "lip_fullness")),
    Chapter("Padded against the cold?", "Greenlandic Inuit carry a Denisovan-like stretch of DNA tied to body fat. "
            "Whether Denisovan faces were fuller is unknown.",
            [Step(1, {"turn": 25, "width": 560, "height": -65}), Step(2.5, {"body_fat": 1}), Step(1.5),
             Step(1.5, {"body_fat": None})], ("body_fat",)),
    Chapter("What colour was their skin?", "One Denisovan's genes carry variants linked today with dark skin and "
            "brown hair. They lived from Siberia to Taiwan, so it probably varied.",
            [Step(1.5, {"skin_melanin": 2, "show_hair": 1, "turn": 35}), Step(4, {"skin_melanin": 43}),
             Step(1.2, {"skin_melanin": None})], ("skin_melanin",)),
    Chapter("How hairy were they?", "One Denisovan genome has the same broken hair gene as living people, a hint of hair like ours. "
            "No Denisovan hair has been published.",
            [Step(1.5, {"beard_length_mm": 60, "width": 620, "height": -75}),
             Step(2.5, {"hair_pattern": 1, "fur_length_mm": 20, "beard_length_mm": 25, "face_hair": .3}),
             Step(3, {"fur_length_mm": 90, "beard_length_mm": 90, "face_hair": 1, "turn": 60}), Step(1),
             Step(2, {"hair_pattern": None, "beard_length_mm": None, "face_hair": None, "fur_length_mm": None,
                      "turn": None})],
            ("hair_pattern", "fur_length_mm", "beard_length_mm", "face_hair")),
    Chapter("One skull, many possible people", "Most of these sliders are open questions. "
            "New fossils and DNA could settle some of them.",
            [Step(2, {"skin_melanin": 10, "body_fat": .5, "beard_length_mm": 40, "turn": 15}),
             Step(2, {"skin_melanin": 38, "body_fat": None, "beard_length_mm": None, "hair_length_mm": 25, "nose_width": 1.3,
                      "turn": -5}),
             Step(2, {"skin_melanin": None, "nose_width": None, "hair_length_mm": None, "turn": -35}), Step(1.5)]),
]


def timeline(start: dict[str, float]) -> list[tuple[int, dict[str, float]]]:
    """(chapter number, every camera and slider value) for each frame."""
    start = {**CAMERA, **start}
    now, frames = dict(start), []
    for number, chapter in enumerate(CHAPTERS):
        for step in chapter.steps:
            assert step.changes.keys() <= now.keys(), step.changes.keys() - now.keys()
            goal = {k: start[k] if v is None else v for k, v in step.changes.items()}
            n = round(step.seconds * FPS)
            for i in range(1, n + 1):
                q = i / n
                q = q * q * (3 - 2 * q)
                frames.append((number, now | {k: round(now[k] + (v - now[k]) * q, 6) for k, v in goal.items()}))
            now |= goal
    return frames
