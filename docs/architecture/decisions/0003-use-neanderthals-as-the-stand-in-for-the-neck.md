# Decision 0003 — Use Neanderthals as the stand-in for the neck

**Status:** Accepted (2026-12-27).

**Current architecture:** [Neck, muscles and rig](../neck-and-muscles.md).

**TL;DR.** In the context of adding a neck, facing no usable Denisovan vertebrae, we used Neanderthal proportions and exposed the unknowns as sliders, accepting that the whole neck is invented.

## Context

The skull gives the position and angle of the joint with C1, and little about the rest. We found no measurements for the one neck vertebra kept at Jinniushan. The first version used modern-human proportions and a 25 degree curve, which turned out to be straighter than either published mean.

## Decision

1. C1 and C2 were sized from Neanderthal means, and C3-C7 follow Neanderthals in kind.
2. The default curve was set to 44 degrees, between the modern (40) and Neanderthal (48) means.
3. Lean, curve, length and vertebra size became sliders.

## Alternatives considered

- **Modern human neck** — rejected because Neanderthals are closer relatives of Denisovans.
- **Sima de los Huesos neck** — a reasonable choice, but the sources we had gave fuller data for Neanderthals.

## Consequences

- The neck looks plausible and proves nothing about Denisovans.
- Neck discs don't fossilise, so even the Neanderthal curve is uncertain.

## Walk-back options

- **If Denisovan neck vertebrae are described** — replace the constants in `scripts/neck.py`.
