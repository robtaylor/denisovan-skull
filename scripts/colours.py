"""What the model's colours mean (sRGB, 0-255). Used by build.py, face.py and video.py."""

PROVENANCE = {      # bones and teeth
    "original": (222, 208, 180),
    "mirrored": (150, 185, 205),
    "stretched": (226, 160, 84),
    "invented": (205, 105, 105),
}
SUPPORT = {         # skin, with show_evidence at 1
    "supported": (96, 150, 110),
    "partly": (214, 178, 92),
    "guess": (196, 92, 84),
}
