# Denisovan skull: Harbin cranium + Penghu 1 mandible

A 3D composite of the Harbin ("Dragon Man") cranium and the Penghu 1 mandible, with a posable
neck, muscles and face in Blender. It combines two individuals and fills the gaps with stated guesses,
so it isn't a reconstruction of one person.

The scans and the finished model aren't included, because their redistribution rights are
unclear. [sources/README.md](sources/README.md) says where to get the scans.

## Build

You need [uv](https://docs.astral.sh/uv/) and [Blender](https://www.blender.org/) 5.3. Download the two scans
first, as [sources/README.md](sources/README.md) explains.

```sh
uv run scripts/fetch_sources.py <harbin zip> <penghu zip>    # unpack and check the scans
uv run scripts/build.py                  # skull meshes, about 10 s
blender -b --python-exit-code 1 -P scripts/rig.py    # muscles, face and rig, about 30 s
blender -b output/denisovan_rig.blend --python-exit-code 1 -P scripts/test_rig.py
```

Open `output/denisovan_rig.blend` (or `output/denisovan_short_fur.blend` for the furry version), select `CONTROLS`, and use the sliders in Object Properties >
Custom Properties. Hover over a slider to see what it does.

## Playing with the rig

The sliders are at the bottom of the panel on the right, under Custom Properties. If they've gone,
click `CONTROLS` in the list at the top right, then the orange square tab. Drag a value sideways, or
double-click it to type. Backspace over a value resets it.

| To see | Set |
|---|---|
| Skull and muscles through the skin | `skin_opacity` 0.35 |
| Which parts are evidence and which are guesses | `show_evidence` 1, `show_hair` 0 |
| An open mouth | `jaw_open_deg` 25, `jaw_forward_mm` 5, `jaw_drop_mm` 2 |
| A more upright neck | `neck_lean_deg` 15 |
| Extra fat | `body_fat` 1 |
| Light, medium or dark skin | `skin_melanin` 3, 13 or 35 |
| Fuzz or fur on the face | `face_hair` 0.25 or 1 |
| Long ape fur | `hair_pattern` 1, `fur_length_mm` 90, `beard_length_mm` 100 |

## Colours

| Colour | Meaning |
|---|---|
| Bone | Fossil surface as scanned |
| Blue | Mirror image of fossil surface |
| Orange | Penghu 1 ramus, stretched to fit Harbin |
| Light red | Invented bone and teeth, including the whole neck |
| Dark red | Muscles, all invented |

Skin colour is a guess, set by `skin_melanin`. Set `show_evidence` to 1 to see which parts of the face rest on
evidence, and `skin_opacity` to 0 to hide it.

## Read more

- [How each part works now](docs/architecture/README.md)
- [Why it was done that way](docs/architecture/decisions/README.md)
- [References, and what each one was used for](docs/references.md)
