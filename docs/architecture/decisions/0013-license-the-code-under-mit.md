# Decision 0013 — License the code under MIT

**Status:** Accepted (2026-12-27).

**Current architecture:** [Skull](../skull.md).

**TL;DR.** In the context of a public repo with no licence, facing the fact that nobody could legally reuse it, we put the code and documents under MIT, accepting that the scans and everything made from them stay outside it.

## Context

The repo was public but had no licence, so default copyright applied. The scans have unclear rights and were already kept out of the repo ([Decision 0005](0005-keep-scans-and-derived-meshes-out-of-the-repo.md)).

## Decision

1. `LICENSE` holds the MIT licence. It covers the code and documents in the repo. The project owner chose it.
2. The README says that it doesn't cover the scans, or models and pictures made from them.

## Alternatives considered

- **No licence** — rejected because nobody else could reuse or change the code.

## Consequences

- Anyone can reuse the scripts, including commercially, if they keep the notice.
- Someone who builds the model still has to check the scans' rights before sharing it.

## Walk-back options

- **If the rights holders clear the scans** — license the models separately, in a new record.
