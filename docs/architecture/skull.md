# Skull

*Reference: the current design as it stands in the code. The why lives in the linked decision records.*

`scripts/build.py` turns the two scans into one jointed skull. It writes meshes, `fit_report.json` and `rig_data.npz` to `output/`.

## Alignment

Each fossil is moved so its symmetry plane is x = 0. The planes are the constants `PENGHU_PLANE` and `HARBIN_PLANE`. `scripts/fit_midlines.py` finds them by matching each fossil to its own mirror image: the whole cranium for Harbin, and the front of the chin for Penghu 1. Neither fossil is scaled ([Decision 0001](decisions/0001-combine-harbin-and-penghu-1-without-scaling.md)). Penghu 1 is cut at the midline and its better side is mirrored.

| Check | Model | Published |
|---|---|---|
| Penghu bicondylar breadth | 137.4 mm | 139 mm |
| Penghu superior length, before stretching | 104.8 mm | 103.5 mm |
| Penghu condyle width | 19.9 mm | 19.6 mm |
| Harbin upper M2 | 16.1 x 13.5 mm | 16.6 x 13.6 mm |

Penghu's condyles are 59.3 mm from the midline. Harbin's fossae are deepest at about 60 mm.

## Jaw fit

The condyles sit 2 mm below the fossa roof (`JOINT_SPACE`) and the jaw is pitched 1.5 degrees (`OPENING_DEG`). The ramus is lengthened 12.5 mm vertically and 3.7 mm backwards, along its own lean, until the second molars nearly touch ([Decision 0002](decisions/0002-lengthen-the-ramus-to-make-the-bite-fit.md)). Ramus height (M70a) becomes about 72.5 mm, against 60 mm in Penghu 1.

## Invented parts

The coronoid tips and missing teeth are schematic. Tooth positions follow the visible sockets and sizes are judgement. There are no third molars: Penghu 1 never developed them, and none are added to Harbin.

## Constraints

- All the added height is in the ramus. A deeper corpus or less-worn teeth would share it.
- The scans' provenance limits what can be published ([Decision 0005](decisions/0005-keep-scans-and-derived-meshes-out-of-the-repo.md)).

## Implementation status

Complete.

## Decisions behind this

- [Decision 0001](decisions/0001-combine-harbin-and-penghu-1-without-scaling.md)
- [Decision 0002](decisions/0002-lengthen-the-ramus-to-make-the-bite-fit.md)
- [Decision 0005](decisions/0005-keep-scans-and-derived-meshes-out-of-the-repo.md)
