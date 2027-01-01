# Skull

*Reference: the current design as it stands in the code. The why lives in the linked decision records.*

`scripts/fetch_sources.py` unpacks the two downloads into `sources/`, where each scan is recognised by its checksum. `scripts/build.py` turns the two scans into one jointed skull. It writes meshes, `fit_report.json` and `rig_data.npz` to `output/`.

## What the fossils are called

The cranium is *Homo longi*, the species named from it. The model uses it because it's nearly complete and because proteins and DNA link it to Denisovans. Researchers disagree on whether Harbin is a Denisovan or Denisovans are part of *Homo longi* ([Decision 0014](decisions/0014-call-the-harbin-cranium-homo-longi.md)). Penghu 1 was identified as Denisovan from its proteins. The sources are in [the references](../references.md#fossils).

## Alignment

Each fossil is moved so its symmetry plane is x = 0. The planes are the constants `PENGHU_PLANE` and `HARBIN_PLANE` in `scripts/fit_midlines.py`. Run on its own, that script fits them again and fails if either is further out than `TOLERANCE`. It works by matching each fossil to its own mirror image: the whole cranium for Harbin, and the front of the chin for Penghu 1. Neither fossil is scaled ([Decision 0001](decisions/0001-combine-harbin-and-penghu-1-without-scaling.md)). Penghu 1 is cut at the midline and its better side is mirrored.

| Check | Model | Published |
|---|---|---|
| Penghu bicondylar breadth | 137.4 mm | 139 mm |
| Penghu superior length, before stretching | 104.8 mm | 103.5 mm |
| Penghu condyle width | 19.9 mm | 19.6 mm |
| Harbin upper M2 | 16.1 x 13.5 mm | 16.6 x 13.6 mm |

Penghu's condyles are 59.3 mm from the midline. Harbin's fossae are deepest at about 60 mm.

## Jaw fit

The condyles sit 2 mm below the fossa roof (`JOINT_SPACE`) and the jaw is pitched 1.5 degrees (`OPENING_DEG`). The ramus is lengthened 12.5 mm vertically and 3.7 mm backwards, along its own lean, until the second molars nearly touch ([Decision 0002](decisions/0002-lengthen-the-ramus-to-make-the-bite-fit.md)). Ramus height (M70a) becomes about 72.5 mm, against 60 mm in Penghu 1.

## Where the constants come from

| Constant | Source |
|---|---|
| `PENGHU_PLANE`, `HARBIN_PLANE` | Fitted, then rounded. Checked by `scripts/fit_midlines.py` |
| `FOSSA_ROOF`, the deepest point of the jaw socket | Read by eye. Every build measures it on both sides and stops if the average is further away than `FOSSA_TOLERANCE`. They agree within 0.2 mm |
| Ramus lengthening | Solved in each build from the gap between the second molars |
| `OPENING_DEG`, `RAMUS_AXIS` | Read by eye from Penghu's tooth row and ramus |
| `UPPER`, `LOWER` tooth positions | Read by eye; see [Invented parts](#invented-parts) |
| `JOINT_SPACE`, `HINGE_BELOW_CONDYLE`, `BITE_GAP` | Judgement |
| Muscle outlines in `scripts/muscles.py` | Read by eye. The back of `TEMPORAL_LINE` is an estimate and the lower ends in `NECK` are invented |
| Face landmarks in `scripts/face.py` (`DEPTHS`, `acanthion`) | Placed by eye. `DEPTHS` positions are snapped to the nearest bone |

The two tolerances are judgement. The by-eye values other than `FOSSA_ROOF` have no automatic check, because their edges aren't sharply defined on the bone.

## Invented parts

The coronoid tips and missing teeth are schematic. Tooth positions follow the visible sockets and sizes are judgement. There are no third molars: Penghu 1 never developed them, and none are added to Harbin.

## Constraints

- All the added height is in the ramus. A deeper corpus or less-worn teeth would share it.
- The scans' provenance limits what can be published ([Decision 0005](decisions/0005-keep-scans-and-derived-meshes-out-of-the-repo.md)). The MIT licence covers the code and documents only ([Decision 0013](decisions/0013-license-the-code-under-mit.md)).

## Implementation status

Complete.

## Decisions behind this

- [Decision 0001](decisions/0001-combine-harbin-and-penghu-1-without-scaling.md)
- [Decision 0002](decisions/0002-lengthen-the-ramus-to-make-the-bite-fit.md)
- [Decision 0005](decisions/0005-keep-scans-and-derived-meshes-out-of-the-repo.md)
- [Decision 0013](decisions/0013-license-the-code-under-mit.md)
- [Decision 0014](decisions/0014-call-the-harbin-cranium-homo-longi.md)
