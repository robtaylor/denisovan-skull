# Face

*Reference: the current design as it stands in the code. The why lives in the linked decision records.*

`scripts/face.py` builds the skin as an implicit surface on a 1.25 mm grid, from the muscles that `scripts/rig.py` writes to `output/muscle_data.npz`. `rig.py` runs it and adds the result to the rig, so the skin always matches the muscles.

## Skin

The skin lies at the published mean depth of living adults at 25 landmarks (`DEPTHS`), with values in between interpolated ([Decision 0006](decisions/0006-build-the-face-from-living-adults-tissue-depths.md)). The landmarks are placed by eye and snapped to the nearest bone. Depth is measured to the nearest skin, before the nose, lips and eyelids are added. The script stops if any landmark is more than 1.5 mm from its mean. `output/face_report.json` lists them all.

Skin also stays about 4 mm outside the muscles, which is judgement. The cheek over the ramus is therefore about 1.5 mm deeper than the mean, because the masseter is larger than in living people.

## Features

| Part | Basis |
|---|---|
| Nose tip | Equations from Rynn et al. 2010, fed with landmarks read from Harbin by eye. It lands 26.4 mm in front of the nasion-prosthion line |
| Nose width, 48 mm | Judgement, from an aperture about 34 mm wide |
| Mouth width, 58 mm | Judgement |
| Lips, eyelids, eye position, ears | Judgement |
| Throat | Judgement; the rest of the neck wraps the modelled muscles |

`show_evidence` colours the skin by support ([Decision 0007](decisions/0007-mark-guessed-parts-of-the-face-and-keep-it-neutral.md)): green for bone plus tissue data, yellow for thick cheek areas, red for guesses.

## Movement

The skin follows the jaw and the chest point by weights, taken from the nearest muscle where one is close. The mesh is split along the mouth so that it opens.

## Constraints

- `body_fat` thickens the cheeks, chin, neck and [shoulders](shoulders.md) only. `tissue_depth` thickens everything.
- The skin doesn't react to the muscle, vertebra or ramus sliders. Large values can push flesh through it.
- The sternocleidomastoid shows through very slightly when the jaw opens wide.
- There's no tongue, gum or mouth lining.
- Per-vertex values must be averaged by position (`blur`), not along mesh edges. Marching cubes makes sliver triangles, and edge averaging leaves speckles.

## Implementation status

Complete for a neutral face. No expression or skin detail. Hair has [its own doc](hair.md).

## Decisions behind this

- [Decision 0006](decisions/0006-build-the-face-from-living-adults-tissue-depths.md)
- [Decision 0007](decisions/0007-mark-guessed-parts-of-the-face-and-keep-it-neutral.md)
