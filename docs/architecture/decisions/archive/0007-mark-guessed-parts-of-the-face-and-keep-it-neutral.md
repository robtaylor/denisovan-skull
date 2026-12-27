# Decision 0007 — Mark guessed parts of the face and keep it neutral

**Status:** Superseded by [Decision 0012](../0012-colour-the-skin-by-melanin-and-default-to-dark.md).

**Current architecture:** [Face](../../face.md).

**TL;DR.** In the context of a face that looks convincing, facing parts that bone can't predict, we added an evidence map and left out hair and real skin colour, accepting a plainer result.

## Context

A finished face looks equally certain everywhere. The brow, vault and chin sit on fossil bone. The ears, lips, eyelids, nose wings and throat rest on almost nothing.

## Decision

1. The skin got a second set of colours: green for bone plus tissue data, yellow for thick cheek areas where living people vary a lot, red for guesses.
2. The base colour was a clay tone, with no hair, eyebrows, wrinkles or pores.
3. Each guessed part got its own slider.

## Alternatives considered

- **A lifelike portrait** — rejected because hair and skin colour would dominate the impression and have no support here.
- **Leave the guessed parts off** — rejected because a face without lips or ears is hard to read, and looks wrong for the wrong reason.

## Consequences

- Viewers can check any area with one slider.
- The clay tone and brown eyes are still choices, and shouldn't be read as evidence.

## Walk-back options

- **If genetic evidence on colouring is worth showing** — add it as an option with its source, and supersede this record.
