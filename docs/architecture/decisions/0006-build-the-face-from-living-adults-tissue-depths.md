# Decision 0006 — Build the face from living adults tissue depths

**Status:** Accepted (2026-12-27).

**Current architecture:** [Face](../face.md).

**TL;DR.** In the context of putting skin on the skull, facing no Denisovan soft tissue, we used mean depths of living adults over our own muscles, accepting that the face may look more modern than it should.

## Context

The pooled table by Hona and Stephan (2023) gives mean depths at 25 landmarks from over 19,500 adults. Campbell et al. (2021) argue that modern human means don't transfer well to extinct hominins, and offer equations from chimpanzees. Denisovans are far closer to us than to chimpanzees. The muscles had already been scaled up for Harbin's size.

## Decision

1. Skin depth at the 25 landmarks was set to the published means, unscaled, and interpolated between them.
2. Skin was also kept at least a fixed distance outside the modelled muscles, so the larger masseter widens the cheek.
3. The nose tip was placed with the equations of Rynn et al. 2010, as printed in Bulut et al. 2019.
4. One slider scales the depth.

## Alternatives considered

- **Chimpanzee equations** — rejected because Denisovans are a sister group to Neanderthals and close to modern humans.
- **Scale the depths with face width, as for the muscles** — rejected because we found no evidence that fat and skin scale that way.
- **Sculpt by hand in Blender** — rejected because it can't be rebuilt or checked against numbers.
- **Use the Sculta modelling engine** — rejected because its documentation shows no support for the shape keys, weights and drivers that the rig needs.

## Consequences

- Every depth can be tested against its source.
- The nose equations come from modern faces, and Harbin's nose opening is much wider than theirs.
- The skin doesn't react to the muscle sliders.

## Walk-back options

- **If tissue data for archaic humans or a better method appears** — change `DEPTHS` in `scripts/face.py`.
