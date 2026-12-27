# Plan — Face: skin, nose, lips and ears over the skull

**Status:** Implemented (2026-12-27).

## Goal

A skin surface over the skull and muscles, with sliders for what bone can't tell us and a clear marking of which regions are supported by evidence.

## Where things stand (2026-12-27)

Built. See the [area doc](../../architecture/face.md).

## Workstreams

### WS1 — Skin from tissue depths

**Status:** Shipped.

**Exit criteria:**

- Skin sits at the published mean depth at each landmark, within 1 mm. *Reached 1.5 mm.*
- Skin never cuts into bone or muscle in the default pose.
- One slider scales the depth.

### WS2 — Nose, lips, eyes and ears

**Status:** Shipped.

**Exit criteria:**

- Default nose size comes from the published equations.
- Sliders cover nose size, lip fullness and ear size.
- Guessed regions are marked as such in the model.

## Phase exit criteria

- [x] Rig tests cover the skin.
- [x] Area doc written, with decisions for the choices made.
