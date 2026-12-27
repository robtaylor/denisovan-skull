# Decision 0008 — Lean the neck forward by default

**Status:** Accepted (2026-12-27).

**Current architecture:** [Neck, muscles and rig](../neck-and-muscles.md).

**TL;DR.** In the context of choosing a resting neck pose, facing no Denisovan neck or shoulder bones, we leaned the neck forward 35 degrees instead of 15, accepting that this is judgement by eye.

## Context

The neck first leaned 15 degrees. Measured from C7 to the ear, that put the head at about 49 degrees above horizontal, the mean of 122 living adults (48.8, SD 6.8). The project owner compared renders and found the forward pose more realistic. They also noted that the real angle depends on the collarbones and shoulders. We found no published Denisovan collarbone or shoulder blade.

## Decision

1. The default lean was set to 35 degrees, with the neck curve unchanged at 44.
2. The throat was tied to the position of C7, so that it moves back with the spine.

## Alternatives considered

- **Keep 15 degrees** — rejected because matching the average living posture isn't evidence for a head of this shape.

## Consequences

- The head sits at about 34 degrees by the same measure, roughly two standard deviations further forward than the living mean. The comparison is approximate: the published angle uses skin markers, ours uses bone.
- The bend between skull and C1 went from -8.5 to 11.5 degrees.

## Walk-back options

- **If shoulders are modelled or a neck is found** — set `neck_lean_deg` in `SLIDERS` in `scripts/rig.py` and rebuild. The skin follows.
