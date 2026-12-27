# Handoff — Denisovan model: sliders are done, source-data scripting is under way

**Created:** 2026-12-27
**Working tree:** clean, apart from untracked `.tldr/` and `.tldrignore`, which a local tool makes. Leave them out of commits.
**Branch:** main

## Goal & next-up

**Goal of this session:** add shoulders, body fat, skin melanin and face hair to the rig.

**Next session should pick up:** checking the midlines in the build, step 2 of [the source-data plan](../plans/script-the-source-data.md).

**Verification command:**

```sh
uv run scripts/build.py && blender -b --python-exit-code 1 -P scripts/rig.py
blender -b output/denisovan_rig.blend --python-exit-code 1 -P scripts/test_rig.py
uv run scripts/fit_midlines.py
uv run docs/scripts/doctool.py lint
# Expect: RIG SAVED, ALL PASS, planes close to the constants in build.py, and 0 errors. About a minute in all.
```

The built files are in `output/`. To see the model, open `output/denisovan_rig.blend`. The README explains the sliders.

## Done this session

| Commit | Subject | Notes |
|---|---|---|
| `04f1c75` | Add shoulders and a body-fat slider | Decisions 0010 and 0011 |
| `b61991a` | Add skin melanin and face hair, and put body fat on the face | Decision 0012 replaces 0007 |

The commit that adds this file also adds `scripts/fit_midlines.py` and the source-data plan.

## Open follow-ups (priority-ordered)

### 1. Script the source data (small)

See [the plan](../plans/script-the-source-data.md). The project owner asked for this. Step 1, `scripts/fetch_sources.py`, is done. The two original zips were in the owner's Downloads folder on 2026-12-27.

### 2. Choose a licence (small, needs the owner)

The repo is public and has none. MIT was suggested for the code and hasn't been answered.

### 3. Tidy extreme slider settings (small)

- `body_fat` at 1: a faint line across the neck where the two skin grids meet, and a cleft under the chin.
- `neck_lean_deg` near 5: the tip of a neck vertebra shows through the nape.

## Critical context

- Always pass `--python-exit-code 1` before `-P`. Without it Blender hides script failures.
- The tests miss things that look wrong, so render after geometry changes. `test_rig.py` writes views when given a folder: add `-- <folder>`. For skin and hair, render with EEVEE, because the Workbench views don't show materials.
- One ray isn't enough to tell inside from outside. `Bone.inside` in `scripts/muscles.py` takes a majority of three.
- The project owner is new to Blender, so keep instructions simple. After a rebuild, **File > Revert** loads the new file.

## References

- [Source-data plan](../plans/script-the-source-data.md)
- [Decision 0012](../architecture/decisions/0012-colour-the-skin-by-melanin-and-default-to-dark.md)

## Migration note

- Follow-up 1 is already in its plan.
- Follow-up 2 becomes a decision once the owner chooses.
- Follow-up 3 is already under Constraints in `face.md` and `shoulders.md`.
- Move the rendering tip to `CLAUDE.md` if it proves useful.
- Then `git rm docs/handoffs/denisovan-model-handoff.md` in the same commit.
