# Decision 0011 — Keep body fat at the living average with a slider

**Status:** Accepted (2026-12-27).

**Current architecture:** [Shoulders](../shoulders.md) and [Face](../face.md).

**TL;DR.** In the context of Denisovans living in cold places, facing mixed evidence on fat, we kept the living average as the default and added a `body_fat` slider.

## Context

The project owner suggested more fat under the skin, because many Denisovan sites are cold.

- **For:** Greenlandic Inuit carry a Denisovan-like stretch of DNA near TBX15 and WARS2, a region tied to body-fat distribution, and it was favoured by selection (Racimo et al. 2017).
- **Against:** Steegmann et al. 2002 thought Neanderthals were unlikely to keep enough surface fat to insulate them much, and proposed heat-producing brown fat instead.
- Not every site is cold. Penghu is off Taiwan, and there are Denisovan finds from southwest China.
- We found no study that measured facial fat against climate directly.

## Decision

1. The default stayed at the mean tissue depths of living adults, which already include ordinary fat.
2. `body_fat` was added, running from 0 (that mean) to 1 (heavy). It thickens the cheeks, chin, neck and shoulders, and leaves the brow and scalp alone.

## Alternatives considered

- **A fatter default** — rejected because no source gave a direction or an amount for the face.
- **Use `tissue_depth` for this** — rejected because it thickens the forehead as much as the cheeks, and fat doesn't.

## Consequences

- The amounts, up to about 15 mm in the cheeks and neck, are judgement.

## Walk-back options

- **If better evidence appears** — change the default in `SLIDERS`, or the pattern in `fat` in `scripts/face.py`.
