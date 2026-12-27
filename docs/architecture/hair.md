# Hair

*Reference: the current design as it stands in the code. The why lives in the linked decision records.*

`scripts/hair.py` grows head hair, a beard, eyebrows and fur on the skin. `scripts/rig.py` calls it after the face is added.

## Evidence

| Part | Basis |
|---|---|
| Human-like default | Denisova 3 has the same broken hair keratin gene as living humans. Repeat the check with `uv run scripts/check_hair_gene.py` |
| Dark brown | Variants in Denisova 3, one individual |
| Hairline, eyebrows and beard area | Judgement, drawn by eye from living people |
| Fur area | Judgement, drawn by eye. The face and ears are bare, as in chimpanzees |
| Length, density, curl, how it lies | Judgement |

All hair turns red with `show_evidence` ([Decision 0009](decisions/0009-default-to-human-like-hair-with-fur-as-an-option.md)).

## How it works

Each strand is grown once, at its longest, by stepping along the skin. It follows a combing direction, then gravity, and is pushed out of the skin and ears. A Geometry Nodes modifier then trims each strand to the slider length, adds curl, and moves it with the skin at its root.

`hair_pattern` blends lengths. At 0, scalp, beard and eyebrows have their human lengths and fur has none. At 1, scalp and fur share `fur_length_mm`, eyebrows vanish and the beard keeps its own slider. Values in between mix the two.

## Looks

`rig.py` saves the same rig with different slider values (`LOOKS`):

| File in `output/` | Sliders |
|---|---|
| `denisovan_rig.blend` | Defaults |
| `denisovan_short_fur.blend` | `hair_pattern` 1, `fur_length_mm` 18, `beard_length_mm` 25, `hair_curl` 0.15 |

## Constraints

- Strands are far thicker and fewer than real hair.
- Hair doesn't collide with anything when the pose changes. It moves rigidly with its root.
- Long hair is draped over the shoulders in the default pose only.
- Hair is draped over ears of the default size. A few strands stick out there.
- Hair hides when `skin_opacity` is 0.3 or less.

## Implementation status

Complete for a head that isn't moving. No hair physics.

## Decisions behind this

- [Decision 0009](decisions/0009-default-to-human-like-hair-with-fur-as-an-option.md)
