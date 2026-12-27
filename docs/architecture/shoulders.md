# Shoulders

*Reference: the current design as it stands in the code. The why lives in the linked decision records.*

`scripts/shoulders.py` describes the collarbones, shoulder blades, upper arms, breastbone, first ribs and the flesh over them. All of it is schematic. `scripts/face.py` turns the shapes into meshes and `scripts/rig.py` attaches them.

## Evidence

| Part | Basis |
|---|---|
| Collarbone length, 165 mm | Mean of five Sima de los Huesos adults ([Decision 0010](decisions/0010-borrow-collarbones-from-sima-de-los-huesos.md)) |
| Collarbone curve and angles (20 degrees back, 6 up) | Judgement |
| Shoulder blade, arm, breastbone, ribs, chest | Judgement |
| Fat pattern | Judgement ([Decision 0011](decisions/0011-keep-body-fat-at-the-living-average-with-a-slider.md)) |

## Controls

| Slider | Effect |
|---|---|
| `shoulder_width` | Collarbone length. The shoulder blade, arm and skin move with its outer end |
| `shoulder_height_deg` | Turns the collarbone about its inner end |
| `body_fat` | Thickens the cheeks, chin, neck and shoulders |

## How it works

Positions are relative to C7. The whole girdle follows `CHEST`, which moves with C7 but stays upright. `COLLARBONE_L` and `COLLARBONE_R` sit at the inner ends, and `SHOULDER_L` and `SHOULDER_R` at the outer ends.

The skin uses two grids: 1.25 mm for the head and neck, and 2.5 mm below z = -160. Both sample the same neck and shoulder shape, and the coarse grid copies the fine one's lowest layer, so the two meshes meet without a visible step. They aren't welded.

## Constraints

- There are no chest or arm muscles, only skin shaped as if there were.
- The chest stays upright however the neck leans.
- With the neck nearly upright (`neck_lean_deg` about 5), the tip of a neck vertebra shows through the nape.
- With `body_fat` at 1, part of a long beard sinks into the skin, because hair is draped in the default pose.
- The upper trapezius ends near the outer collarbone and has no lower part.

## Implementation status

Complete as a bust. No elbows, ribcage or thoracic spine.

## Decisions behind this

- [Decision 0010](decisions/0010-borrow-collarbones-from-sima-de-los-huesos.md)
- [Decision 0011](decisions/0011-keep-body-fat-at-the-living-average-with-a-slider.md)
