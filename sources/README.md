# Source scans

The scans aren't in this repo ([Decision 0005](../docs/architecture/decisions/0005-keep-scans-and-derived-meshes-out-of-the-repo.md)).
Download them from Sketchfab (free account needed), and save the STL files here under these names.

| File | Model | Uploader | Label |
|---|---|---|---|
| `harbin_cranium.stl` | [Harbin Cranium 3D Model](https://sketchfab.com/3d-models/harbin-cranium-3d-model-6097d21a99694995a598966e4abcb56f) | nicamarvin2005 | CC BY |
| `penghu1_mandible.stl` | [Penghu Mandible Surface Scan](https://sketchfab.com/3d-models/none-9451c14d17f04c82ae96b67c2f98626a) | paleoGlasnost | CC BY |

Check them with `shasum -a 256 sources/*.stl`:

```
6bd2694ae01fd85d7cfd85adcec0a045de136815ba13647a508c5ef258244ac5  harbin_cranium.stl
b20377b430ad5199e66b15bdb2e126b9f2d6654511901febe230600d621b11ae  penghu1_mandible.stl
```

The CC BY labels may not be reliable. The Harbin mesh was built from the videos in Ni et al. 2021,
which are CC BY-NC-ND. The Penghu uploader says the scan was "ripped" from a museum archive.
Check the rights before you publish anything made from either file.
