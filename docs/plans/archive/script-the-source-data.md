# Plan — Script the path from downloads to source meshes

**Status:** Implemented (2026-12-27).

## Why

`scripts/build.py` covers everything from the two STL files onward. The steps before that were manual or done once by hand when this plan was written.

| Step | State |
|---|---|
| Download from Sketchfab | Manual; needs an account. Links in `sources/README.md` |
| Unpack to `sources/` | `scripts/fetch_sources.py`. Each download is a zip inside a zip. The STL is only copied and renamed, never edited |
| Check the files | `scripts/fetch_sources.py`, by SHA-256 |
| Find each midline | `scripts/fit_midlines.py`. Its results are typed into `scripts/build.py` |
| Find the jaw socket (`FOSSA_ROOF`), tooth positions and muscle outlines | Read off renders by eye, then typed in as constants |

## Work

1. **`scripts/fetch_sources.py`.** Done 2026-12-27. The download itself stays manual.
2. **Check the midlines in the build.** Done 2026-12-27: `scripts/fit_midlines.py` holds the planes and checks them. Have `build.py` or a test compare `PENGHU_PLANE` and `HARBIN_PLANE` with a fresh fit.
3. **List the hand-read landmarks.** Done 2026-12-27: `build.py` also checks the jaw socket. Say in `docs/architecture/skull.md` which constants were read by eye, and script the ones with a clear definition, such as the deepest point of the jaw socket.

## Exit criteria

- Two downloaded zips and one documented sequence of commands give the same `output/` meshes.
- `docs/architecture/skull.md` separates fitted constants from hand-read ones.
- Nothing derived from the scans is committed ([Decision 0005](../../architecture/decisions/0005-keep-scans-and-derived-meshes-out-of-the-repo.md)).
