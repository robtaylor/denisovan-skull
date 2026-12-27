# Neck, muscles and rig

*Reference: the current design as it stands in the code. The why lives in the linked decision records.*

`scripts/rig.py` builds `output/denisovan_rig.blend` from `rig_data.npz`. The skull stays put and the neck moves under it.

## Controls

`CONTROLS` holds one custom property per unknown, listed in `SLIDERS` in `scripts/rig.py`. Drivers use simple expressions, so Blender doesn't ask for permission to run scripts. `READOUT` shows the bend between the foramen magnum and C1.

## Neck

`scripts/neck.py` makes C1-C7 as smooth schematic shapes. All of it is invented, with Neanderthals as the stand-in ([Decision 0003](decisions/0003-use-neanderthals-as-the-stand-in-for-the-neck.md)).

- C1 and C2 sizes are guided by Neanderthal means.
- C3-C7 follow Neanderthals in kind, not number: shorter, wider bodies and longer, flatter spines.
- The default curve is 44 degrees. Published means are 40 for modern humans and 48 for Neanderthals.
- The 35 degree forward lean is judgement by eye ([Decision 0008](decisions/0008-lean-the-neck-forward-by-default.md)). A lean of 15 matches the average living adult.

Harbin itself gives two clues, both measured by eye. The foramen magnum is within about 2 degrees of level, and the condyles are about 57% of the way back from the brow.

## Chewing muscles

`scripts/muscles.py` makes each muscle as a closed sheet of fibres. `rig.py` finds the slider value that gives the target area ([Decision 0004](decisions/0004-scale-chewing-muscles-to-face-width.md)). A slider value of 1 is about living-human size.

| Muscle, per side | Living people | Default (x1.48) | Slider |
|---|---|---|---|
| Masseter | 5.2 +/- 1.1 cm2 | 7.7 cm2 | 1.69 |
| Temporalis, at the top of the orbit | 4.0 +/- 1.1 cm2 | 5.9 cm2 | 1.33 |

The front of temporalis follows Harbin's temporal line. Behind y = 10 mm the outline is an estimate, and the muscle inserts on the invented coronoid tip. Masseter starts on the cheekbone arch, and its lower outline is placed by eye. Lengths and areas are in `output/muscle_report.json`.

## Neck muscles

Trapezius, splenius, semispinalis and sternocleidomastoid start on Harbin's nuchal ridge. Their lower ends are invented. Trapezius flares out to the [shoulders](shoulders.md), and sternocleidomastoid ends at the breastbone. Their thickness is judgement and isn't scaled to Harbin.

## Video

`scripts/video.py` makes `output/denisovan_video.mp4`, a captioned tour of the sliders. `scripts/storyboard.py` lists the chapters, captions and slider moves. `video.py` starts several copies of Blender on `scripts/video_frames.py` to render the frames with EEVEE, then adds the captions. Slider values that return to their default are read from the rig. `--sheet` makes a page of stills instead, to check a change quickly. The last chapter is a page of credits, from `CREDITS`.

`scripts/narrate.py` records the narration as one clip per chapter in `output/narration/`. `video.py` slows down any chapter that is shorter than its clip, and makes a silent video if a clip is missing. The voice is a preset of [ZONOS3-Mini](https://github.com/Zyphra/ZONOS3-Mini), which must be running first. On an Apple Silicon Mac, install it as its `servers/mlx/README.md` says, then run this in its folder:

```sh
uv run --locked --package zonos3-mlx python -m zonos3_mlx servers/ggml/gguf/backbone-ptq.gguf --host 127.0.0.1 --port 1919 --tts-default-voices-dir assets/default_voices
```

It needs four of the model files: `backbone-ptq.gguf`, `zac-keep2.gguf`, `spk-encoder.gguf` and `steer.gguf`. Zyphra hasn't said whose voices the presets are based on.

`scripts/thumbnail.py` makes `output/denisovan_thumbnail.jpg`, half fossil and half face.

## Constraints

- There's no collision handling. With the jaw wide open, masseter dips up to 1.8 mm into the mandible.
- Neighbouring vertebrae overlap slightly.
- The model's muscle sections only roughly match the planes used in the scan studies.

## Implementation status

**Deferred:**

| Part | Gap | Tracking |
|---|---|---|
| Neck muscle size | Not calibrated to scan data | None |

## Decisions behind this

- [Decision 0003](decisions/0003-use-neanderthals-as-the-stand-in-for-the-neck.md)
- [Decision 0004](decisions/0004-scale-chewing-muscles-to-face-width.md)
- [Decision 0008](decisions/0008-lean-the-neck-forward-by-default.md)
