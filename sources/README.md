# Source scans

The scans aren't in this repo ([Decision 0005](../docs/architecture/decisions/0005-keep-scans-and-derived-meshes-out-of-the-repo.md)).
Download both from Sketchfab in their original format (free account needed). Then unpack and check them:

```sh
uv run scripts/fetch_sources.py ~/Downloads/harbin-cranium-3d-model.zip ~/Downloads/penghu-mandible-denisovanh-longisurface-scan.zip
```

It saves these files here, or stops without saving if either checksum is wrong.

| File | Model | Uploader | Label |
|---|---|---|---|
| `harbin_cranium.stl` | [Harbin Cranium 3D Model](https://sketchfab.com/3d-models/harbin-cranium-3d-model-6097d21a99694995a598966e4abcb56f) | nicamarvin2005 | CC BY |
| `penghu1_mandible.stl` | [Penghu Mandible Surface Scan](https://sketchfab.com/3d-models/none-9451c14d17f04c82ae96b67c2f98626a) | paleoGlasnost | CC BY |

The script reads the expected SHA-256 checksums from this list:

```
6bd2694ae01fd85d7cfd85adcec0a045de136815ba13647a508c5ef258244ac5  harbin_cranium.stl
b20377b430ad5199e66b15bdb2e126b9f2d6654511901febe230600d621b11ae  penghu1_mandible.stl
```

The CC BY labels may not be reliable. The Harbin mesh was built from the videos in Ni et al. 2021,
which are CC BY-NC-ND. The Penghu uploader says the scan was "ripped" from a museum archive.
Check the rights before you publish anything made from either file.
