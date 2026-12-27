# Decision 0004 — Scale chewing muscles to face width

**Status:** Accepted (2026-12-27).

**Current architecture:** [Neck, muscles and rig](../neck-and-muscles.md).

**TL;DR.** In the context of sizing the chewing muscles, facing no direct evidence, we scaled living-human areas by face width squared, accepting that this is an assumption about size.

## Context

The first calibration matched living people. The project owner argued that archaic chewing muscles should be larger, because tougher food goes with bigger mouths. Harbin's very wide face and Penghu's large teeth and thick corpus (20.7 mm at M1, against a mean of 14.0 in early *H. sapiens*) point the same way. Penghu's low ramus and small condyle don't obviously do so. Published estimates conflict: some put Neanderthal muscles above recent humans, others put them level with robust modern people, and Eng et al. put masseter and temporalis slightly smaller in *H. heidelbergensis* than in us (all cited in Godinho et al. 2018).

## Decision

1. Area was multiplied by (162.4 / 133.5) squared, which is 1.48. The numbers are Harbin's face width and the mean of 224 modern men.
2. The sliders were kept so that 1 means living-human size.

## Alternatives considered

- **Living-human size** — rejected because the head is much larger than a living person's.
- **An increase based on diet** — rejected because we found no figure for how much muscle a diet adds.
- **Fill the space behind the cheekbone arch** — rejected because that opening predicts muscle size poorly (Godinho et al.).

## Consequences

- Masseter became 7.7 cm2 and temporalis 5.9 cm2 per side, which makes the lower face broad and square.
- Neck muscles weren't scaled, so the two groups follow different rules.

## Walk-back options

- **If Denisovan or better archaic estimates appear** — change `TARGET_CM2` in `scripts/muscles.py`.
