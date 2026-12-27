# Decision 0012 — Colour the skin by melanin and default to dark

**Status:** Accepted (2026-12-27). Supersedes [Decision 0007](archive/0007-mark-guessed-parts-of-the-face-and-keep-it-neutral.md).

**Current architecture:** [Face](../face.md) and [Hair](../hair.md).

**TL;DR.** In the context of a request for a skin colour control, facing gene variants from one Denisovan, we replaced the clay tone with a melanin slider that starts in the dark range, accepting that the starting value is a weak guess.

## Context

Decision 0007 kept the skin a neutral clay tone because bone says nothing about colour, and left room for genetic evidence. The project owner then asked for a melanin slider and for hair on the bare part of the face.

- Meyer et al. 2012 reported that Denisova 3 carried variants associated today with dark skin, brown hair and brown eyes.
- That's one person. The associations come from living people and may not carry over to Denisovans.
- We found no published evidence on Denisovan facial hair.

## Decision

1. `skin_melanin` was added, in units of the share of the outer skin layer taken up by melanin. Jacques 1998 gives 1.3-6.3% for light, 11-16% for moderately pigmented and 18-43% for dark skin.
2. The default was set to 25%, inside the dark range. The hair already used the same evidence for its colour.
3. `face_hair` was added, from bare to furred, with a default of 0. The short-fur file uses 0.25.
4. The evidence map and the sliders for guessed parts were kept from Decision 0007. The map doesn't mark skin colour, because colour is a guess everywhere.

## Alternatives considered

- **Keep clay as the default** — rejected because it reads as light to medium skin, which is a claim with less support than dark.
- **A blend between two picked colours** — rejected because the absorption formula gives realistic steps and a slider with real units.

## Consequences

- The face looks more like a portrait, so viewers may trust it more than they should.
- Skin colour probably varied among Denisovans, who lived from Siberia to Taiwan.

## Walk-back options

- **If better evidence appears** — change the defaults in `SLIDERS` in `scripts/rig.py`.
