# Decision 0010 — Borrow collarbones from Sima de los Huesos

**Status:** Accepted (2026-12-27).

**Current architecture:** [Shoulders](../shoulders.md).

**TL;DR.** In the context of giving the neck something to sit on, facing no published Denisovan collarbone or shoulder blade, we borrowed the collarbone length from Sima de los Huesos and invented the rest, accepting that width is the only sourced number.

## Context

The project owner pointed out that the neck angle depends on the shoulders, and agreed to model them on Neanderthals and Sima de los Huesos. Five adult collarbones from Sima average 165 mm (García-González et al. 2024). Seven Neanderthals average 161.4 (Trinkaus et al. 2014). Men in one modern CT sample average 156.1.

Neanderthals and Denisovans are sister groups. The Sima people lived about 430,000 years ago and their nuclear DNA puts them on the Neanderthal side (Meyer et al. 2016). They're cousins of the Denisovans, not ancestors. Long collarbones appear in both Sima and later Neanderthals, which makes them a reasonable guess for a sister group.

## Decision

1. Collarbone length was set to 165 mm, with a slider from 0.85 to 1.15 times that.
2. Shoulder blade, upper arm, breastbone, first ribs, chest shape and resting angles were drawn by eye.
3. Everything was coloured as invented on the bones and as a guess on the skin.

## Alternatives considered

- **Neanderthal mean** — nearly the same number. Sima was preferred because it lies closer in time to the split.
- **Scale up to Harbin's head or to the large Denisovan leg bones from Taiwan** (Kaifu et al. 2026, preprint) — rejected because collarbone length doesn't follow either in a way we could source.

## Consequences

- The neck angle is no better supported than before. The shoulders show what it implies, but they don't measure it.

## Walk-back options

- **If a Denisovan collarbone is found** — change `CLAVICLE_MM` in `scripts/shoulders.py`.
