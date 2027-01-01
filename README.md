# Denisovan head: Harbin cranium + Penghu 1 mandible

A 3D model of what a Denisovan's head may have looked like, which you can pose and change with sliders in Blender,
a free 3D program. The skull joins two fossils: the Harbin ("Dragon Man") cranium from China and the Penghu 1 jaw
from Taiwan. The neck, muscles, face, hair and shoulders are added by scripts.

The Harbin cranium has its own species name, *Homo longi*. It's used here because it's nearly complete, and because
ancient proteins and DNA link it to Denisovans. Researchers disagree on the names: some call Harbin a Denisovan, and
others count Denisovans as part of *Homo longi*. The papers are in [the references](docs/references.md#fossils).

It combines two individuals and fills the gaps with stated guesses, so it isn't a reconstruction of one person.
You don't need to know Blender or programming to use it.

- [Build the model](#build-the-model): do this first
- [Look around and play](#look-around-and-play)
- [Save, picture, print](#save-picture-print)
- [Change the model](#change-the-model)
- [If something goes wrong](#if-something-goes-wrong)

## Build the model

The finished model isn't included, because it's unclear whether the scans may be passed on. You download the two scans
yourself, and your computer builds the model from them. This has only been tested on a Mac.

1. **Install [Blender](https://www.blender.org/download/) 5.3.** It's free, and it shows the model.
2. **Get this project.** On its GitHub page, choose **Code > Download ZIP** and unpack it.
3. **Get the two scans.** Follow the links in [sources/README.md](sources/README.md). You need a free Sketchfab account.
   The builder needs the zip files themselves. If Safari unpacks them for you, turn off **Settings > General >
   Open "safe" files after downloading** and download them again.
4. **Install uv.** It's a free tool that runs the scripts and fetches what they need. On a Mac, open the Terminal app,
   paste the command for macOS from [uv's install page](https://docs.astral.sh/uv/getting-started/installation/), and
   press Return. Then close Terminal and open it again.
5. **Go to the project folder and say where Blender is.** Type `cd` and a space, drag the project folder onto the
   Terminal window, and press Return. Then paste this line, which is for a Mac. Repeat both whenever you open a new Terminal.

   ```sh
   alias blender=/Applications/Blender.app/Contents/MacOS/Blender
   ```

6. **Unpack and check the scans.** If you saved them somewhere other than Downloads, change the paths.

   ```sh
   uv run scripts/fetch_sources.py ~/Downloads/harbin-cranium-3d-model.zip ~/Downloads/penghu-mandible-denisovanh-longisurface-scan.zip
   ```

7. **Build.** The first line makes the skull. The second adds everything else and ends with `RIG SAVED`.
   Together they take about a minute, plus some downloading the first time.

   ```sh
   uv run scripts/build.py
   blender -b --python-exit-code 1 -P scripts/rig.py
   ```

The results are in the `output` folder:

| File | What it is |
|---|---|
| `denisovan_rig.blend` | The model with all its sliders. Start here |
| `denisovan_short_fur.blend` | The same model, opened with short fur |
| `print_cranium.stl`, `print_mandible.stl` | The skull and jaw as solids for 3D printing, in mm |
| `denisovan_skull.glb` | The skull alone, for other 3D programs |

## Look around and play

Open `output/denisovan_rig.blend` in Blender.

| To | Do this |
|---|---|
| Turn the view | Drag with the middle mouse button, or two fingers on a trackpad |
| Zoom | Scroll, or pinch on a trackpad |
| Slide the view | Hold Shift while turning |
| See it from the front or side | View > Viewpoint > Front or Right |

The sliders are at the bottom of the panel on the right, under **Custom Properties**. If they've gone, click `CONTROLS`
in the list at the top right, then the orange square tab. Drag a value sideways, or double-click it to type.
Hover over a slider to see what it does. Backspace over a value resets it.

Things to try:

| To see | Set |
|---|---|
| Skull and muscles through the skin | `skin_opacity` 0.35 |
| Only the skull, muscles and neck | `skin_opacity` 0 |
| Which parts of the face are evidence and which are guesses | `show_evidence` 1, `show_hair` 0 |
| An open mouth | `jaw_open_deg` 25, `jaw_forward_mm` 5, `jaw_drop_mm` 2 |
| A more upright neck | `neck_lean_deg` 15 |
| Extra fat | `body_fat` 1 |
| Light, medium or dark skin | `skin_melanin` 3, 13 or 35 |
| Fuzz or fur on the face | `face_hair` 0.25 or 1 |
| Long ape fur | `hair_pattern` 1, `fur_length_mm` 90, `beard_length_mm` 100 |

### What the colours mean

| Colour | Meaning |
|---|---|
| Bone | Fossil surface as scanned |
| Blue | Mirror image of fossil surface |
| Orange | Penghu 1 ramus, stretched to fit Harbin |
| Light red | Invented bone and teeth, including the whole neck |
| Dark red | Muscles, all invented |

With `show_evidence` at 1, green skin rests on bone and tissue measurements, yellow is weaker and red is a guess.
Skin and hair colour are guesses everywhere.

## Save, picture, print

- **Keep your version:** use **File > Save As** and pick a folder outside `output`. Building again replaces the files in `output`.
- **Make a picture:** set up the view, choose **View > Render Viewport Preview**, then **Image > Save As** in the window that opens.
- **Make the video:** run `uv run scripts/video.py`. It took about 20 minutes on an M4 Pro Mac. It shows the sliders at work and saves `output/denisovan_video.mp4`.
  `scripts/storyboard.py` holds its captions, narration and movements, in plain text you can edit. The video is silent
  unless you [record the narration](docs/architecture/neck-and-muscles.md#video) first.
- **Print the skull:** open the two `print_` files in your 3D printing program. They're life size.

Check the scans' rights before you share pictures, videos, prints or files made from them.
[sources/README.md](sources/README.md) explains the doubt.

## Change the model

Many changes only need the sliders and **File > Save As**. To change what the build itself makes, edit a script in a
plain text editor, then repeat step 7 of the build. If the model is open in Blender, **File > Revert** loads the new one.

| To change | Edit |
|---|---|
| A slider's starting value or range | `SLIDERS` in `scripts/rig.py`. The first number is the starting value |
| The look of the short-fur file, or add another look | `LOOKS` in `scripts/rig.py` |
| The size or place of the invented teeth | `UPPER` and `LOWER` in `scripts/build.py` |
| How thick the face is at each landmark | `DEPTHS` in `scripts/face.py` |
| Eyes, mouth and nose width | `EYE`, `MOUTH_HALF` and `NOSE_HALF` in `scripts/face.py` |
| Hair colour and hairline | `COLOUR` and `HAIRLINE` in `scripts/hair.py` |
| Collarbones | `CLAVICLE_MM` in `scripts/shoulders.py` |

For example, to start with lighter skin, find this line in `scripts/rig.py` and change `25` to `13`:

```python
    "skin_melanin": (25, 1, 43, ...
```

The two chewing-muscle sliders are the exception: the build works out their starting values from `TARGET_CM2`
in `scripts/muscles.py`.

After a change, look at the model from several sides and run the checks. They look for things like the jaw
hitting the skull or bone poking through the skin, and end with `ALL PASS`.

```sh
blender -b output/denisovan_rig.blend --python-exit-code 1 -P scripts/test_rig.py
```

## If something goes wrong

| Problem | Try |
|---|---|
| `command not found: uv` | Close the terminal, open a new one and repeat step 5. If it still fails, repeat step 4 |
| `command not found: blender` | Repeat step 5 |
| `can't unpack` | Check the file names in step 6. The downloads must still be zip files; see step 3 |
| `no STL matches the checksum` | One download is missing or isn't the original file. Download both again |
| The sliders have gone | Click `CONTROLS` in the list at the top right, then the orange square tab |
| Skin, bone or muscle pokes through | Move the last slider back towards its starting value. Extreme settings can do this |
| Blender is slow | Set `show_hair` to 0 |

## Read more

- [How each part works now](docs/architecture/README.md)
- [Why it was done that way](docs/architecture/decisions/README.md)
- [References, and what each one was used for](docs/references.md)

## Licence

The code and documents are under the [MIT licence](LICENSE). It doesn't cover the scans, or models and pictures
made from them ([Decision 0013](docs/architecture/decisions/0013-license-the-code-under-mit.md)).
