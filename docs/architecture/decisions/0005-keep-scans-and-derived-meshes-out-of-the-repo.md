# Decision 0005 — Keep scans and derived meshes out of the repo

**Status:** Accepted (2026-12-27).

**Current architecture:** [Skull](../skull.md).

**TL;DR.** In the context of a public repo, facing unclear rights to both scans, we published only code, text and checksums, accepting that readers must download the scans themselves.

## Context

Both scans were labelled CC BY on Sketchfab. The Harbin mesh was built from videos in a CC BY-NC-ND paper, and the Penghu uploader wrote that the scan was "ripped" from a museum archive. The labels may not have been the uploaders' to give.

## Decision

1. Scans, meshes, the Blender file and renders were excluded by `.gitignore`.
2. `sources/README.md` records where the scans came from and their SHA-256 checksums.

## Alternatives considered

- **Commit everything with attribution** — rejected because attribution doesn't fix a licence the uploader couldn't grant.
- **Make the repo private** — rejected because the owner preferred it public, and the code can be.

## Consequences

- The repo is small and anyone can rebuild the model.
- The repo can't show a picture of the result.
- If Sketchfab removes a scan, new readers can't rebuild.

## Walk-back options

- **If the rights holders give permission** — add the meshes and renders, and supersede this record.
