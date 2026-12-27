# Plan — Script the path from downloads to source meshes

**Status:** Proposed (2026-12-27).

## Why

`scripts/build.py` covers everything from the two STL files onward. The steps before that are manual or were done once by hand.

| Step | State |
|---|---|
| Download from Sketchfab | Manual; needs an account. Links in `sources/README.md` |
| Unpack to `sources/` | Manual. Each download is a zip inside a zip. The STL is only copied and renamed, never edited |
| Check the files | Checksums in `sources/README.md`, compared by eye |
| Find each midline | `scripts/fit_midlines.py`. Its results are typed into `scripts/build.py` |
| Find the jaw socket (`FOSSA_ROOF`), tooth positions and muscle outlines | Read off renders by eye, then typed in as constants |

## Work

1. **`scripts/fetch_sources.py`.** Take the two downloaded zips as arguments, unpack in memory, check each STL against a SHA-256 constant, and write it to `sources/`. Leave the download itself manual.

   | Zip | Inner zip | STL |
   |---|---|---|
   | `harbin-cranium-3d-model.zip` | `source/Harbin_Cranium_Original.zip` | `Harbin_Cranium_Original/Harvin_Cranium_Original.stl` |
   | `penghu-mandible-denisovanh-longisurface-scan.zip` | `source/Penghu Mandible.zip` | `Penghu Mandible.stl` |

   The misspelling is in the original.
2. **Check the midlines in the build.** Have `build.py` or a test compare `PENGHU_PLANE` and `HARBIN_PLANE` with a fresh fit.
3. **List the hand-read landmarks.** Say in `docs/architecture/skull.md` which constants were read by eye, and script the ones with a clear definition, such as the deepest point of the jaw socket.

## Exit criteria

- Two downloaded zips and one documented sequence of commands give the same `output/` meshes.
- `docs/architecture/skull.md` separates fitted constants from hand-read ones.
- Nothing derived from the scans is committed ([Decision 0005](../architecture/decisions/0005-keep-scans-and-derived-meshes-out-of-the-repo.md)).
