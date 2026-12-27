# Decision 0009 — Default to human-like hair with fur as an option

**Status:** Accepted (2026-12-27).

**Current architecture:** [Hair](../hair.md).

**TL;DR.** In the context of adding hair, facing no preserved Denisovan hair, we defaulted to human-like growth and put ape-like fur on a slider, accepting that the pattern is judgement.

## Context

The project owner asked for a range from ape fur to living-human hair. We found no published Denisovan hair. We looked for genetic evidence:

- Living humans have a stop codon in the hair keratin gene KRT41P, where chimpanzees and gorillas have a working copy (Winter et al. 2001). Winter et al. argued that the loss was recent. We read the Denisova 3 genome at that position: all 27 reads carry the human stop.
- Meyer et al. 2012 reported that Denisova 3 carried variants associated today with dark skin, brown hair and brown eyes.

## Decision

1. The default was set to human-like growth, with dark brown hair.
2. One slider, `hair_pattern`, was added to run from human growth to ape fur, with separate length sliders.
3. All hair was coloured as a guess on the evidence map.
4. A second file with short ape fur was saved next to the main one.

## Alternatives considered

- **Default to fur** — rejected because the only gene we could check matches living humans.
- **Separate rigs for each look** — rejected because every later change would have to be made twice.
- **No hair** — kept as `show_hair` 0.

## Consequences

- The model looks more human, and more finished, than the evidence supports. KRT41P shows that one hair protein was lost. It says nothing direct about how dense or long the hair was.
- Denisova 3 was a different person from a different place than Harbin or Penghu 1, so the hair colour is borrowed.

## Walk-back options

- **If Denisovan hair or a better genetic marker is found** — change the defaults in `SLIDERS` in `scripts/rig.py`, or the pattern in `masks` in `scripts/hair.py`.
