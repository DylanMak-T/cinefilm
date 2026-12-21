[← Back to Cinefilm](../README.en.md)　/　Local production　·　[简体中文](local-workflow.md) · **English**

# From first setup to a reshoot

Use `$cinefilm` in Codex to have it run the workflow. The commands below let you inspect settings, replace an image, or reshoot just one part of a film yourself.

## Create a project

Start in the folder where you keep your films. These examples assume a personal installation. For a project-specific installation, point `SKILL` to the absolute path of the skill folder.

```sh
SKILL="$HOME/.agents/skills/cinefilm"
python3 "$SKILL/scripts/new_film.py" films/beacon \
  --idea 'A storm has just passed. A lighthouse abandoned for years suddenly lights up again.' \
  --seconds 12 --size 1920x1080 --fps 30
cd films/beacon
python3 film.py --help
```

`new_film.py` runs offline and stops if the destination exists. To resume a film, enter its directory. New projects use `standard` quality by default. Add `--quality high` when creating a project to save enhanced quality as its default. To start with timed review points, try the [lighthouse shot plan](../examples/after-the-squall/README.en.md#try-the-shot-plan).

```text
beacon/
├── brief.md                 Idea, direction, and notes from previews
├── assets/
│   ├── original/            Source images
│   ├── layers/              Background and transparent layers
│   ├── depth/               Depth maps
│   └── geometry/            UV-mapped OBJ meshes
├── config/
│   ├── scene.json           Output, layers, and optical effects
│   └── camera.json          Camera path, lens, focus, and timing
├── prompts/                 Sources and image instructions
├── src/  shaders/           Code and shaders for this shot
├── film.py                  Build, render, and encode
├── delivery.py  ambience.py Review and sound
└── previews/  output/  checks/
```

## Prepare the first shot

The template expects three images. Supply images you have permission to use, or change the `file` entries in [scene.json](../assets/starter/config/scene.json). Each path starts **inside** the project's `assets/` directory. For example, use `layers/distance.png` in the JSON file.

| File in your project | Content | Check |
| --- | --- | --- |
| `assets/layers/distance.png` | Opaque background | The sea and sky continue behind the subject and fill all four corners throughout the move |
| `assets/layers/subject.png` | Subject with transparency | No pale fringe around the tower or railings and no second tower left in the background |
| `assets/layers/near.png` | Foreground close to the camera | The bollard has enough margin outside the frame to move without exposing a hard edge |

You can ask Codex to line up these layers. Open the new project folder and paste this prompt.

```text
$cinefilm Continue this project. Use only the three images in assets/layers.
Check their alpha channels and aspect ratios. Let the foreground leave first.
Keep the subject sharp and check both ends of the move for uncovered pixels.
Render a preview and wait before making the final export.
```

### Line up the camera and layers

- `z` sets distance in meters. Keep visible world layers at two or more distinct depths. A nearby object crosses the frame faster when the camera moves sideways.
- `rect` defines `[left, top, width, height]` in normalized frame coordinates at the reference pose. Full frame is `[0, 0, 1, 1]`. For a 16:9 background in a 16:9 film, try `[-0.10, -0.10, 1.20, 1.20]` to leave a margin on every side. Recheck the rectangle if the image proportions change.
- In [camera.json](../assets/starter/config/camera.json), each `t` in `keys` must increase strictly from 0 to 1. Position is right, down, forward. Rotation is yaw, pitch, roll. To raise the camera, decrease the second position component.
- For a light that turns on at five seconds, add `"review_seconds": [4.9, 5.0, 5.2]` at the top level of `scene.json`. This adds frames to the contact sheet. The scene or shader code controls when the light actually turns on.

More detail in Chinese · [Artwork](../references/flow.md) · [Camera settings](../references/render.md) · [Water, wind, and OBJ](../references/world.md)

## Preview and export

From the shot folder, render a preview first.

```sh
python3 film.py preview
open previews/preview-01.mp4
open checks/preview-01/contact.jpg
```

Watch the whole shot, then pause on occluding edges, the horizon, and the lamp. Try a second take with the same camera to evaluate the enhanced quality setting.

```sh
python3 film.py preview --quality high
python3 film.py profile
```

The quality override applies to one run. `profile` samples the saved settings to estimate render time, excluding encoding. To keep enhanced quality on the final pass, append `--quality high` to the `final` command too.

```sh
python3 film.py final
python3 delivery.py review final-01 --frames 150 155 247
```

These frame numbers fit the 12-second, 30 fps example. For a shorter shot, use frame numbers inside the actual range or omit `--frames`. Check `output/final-01.mp4` and the adjacent frames under `checks/review-final-01-01/`. Substitute the actual take number on later runs.

## Compare and restore

Compare previews with the same dimensions, frame count, and frame rate. The first take appears above or to the left of the second.

```sh
SKILL="$HOME/.agents/skills/cinefilm"
python3 "$SKILL/scripts/takes.py" compare preview-01 preview-02
```

To continue from an earlier take, restore it to a new directory. This example uses `preview-01`. You can also restore a final take such as `final-01`.

```sh
python3 "$SKILL/scripts/takes.py" restore preview-01 ../beacon-replay
cd ../beacon-replay
python3 film.py preview
```

The `recipe/` folder preserves code, settings, and prompts. The tool checks the original assets against the SHA-256 values in `run.json`. Give replacements new filenames and keep the originals. A snapshot alone cannot recover a missing image.

## Editing and sound

For multiple shots, pass a plan to `new_film.py` with `--plan path/to/plan.json`. Give each shot its own `id`, a cumulative `end` time in seconds, and an `action` and `camera` description. The optional `review_seconds` entries are relative to the start of each shot. Here is a two-shot example.

```json
{
  "world": "A bay at dusk. A red buoy floats below an unlit lighthouse.",
  "shots": [
    {"id": "bay", "end": 4, "action": "The buoy rises on a swell.", "camera": "Track right at water level."},
    {"id": "lamp", "end": 8, "action": "The lamp comes on.", "camera": "Hold on the lens.", "review_seconds": [0.5, 1.5]}
  ]
}
```

Each shot has its own `shots/<id>/film.py`. Prepare the artwork and render a preview and final take for each shot. Return to the film root containing `plan.json`. With first takes named `preview-01` and `final-01`, run the following.

```sh
python3 assemble.py preview bay=preview-01 lamp=preview-01
python3 assemble.py final bay=final-01 lamp=final-01
python3 delivery.py review cut-final-01
```

The plan determines the order. Select exactly one take per shot. Check `output/cut-final-01.mp4` on both sides of each cut for changes in direction, lighting, tide, or motion.

For waves and wind, save this example as `config/sound.json` in the film root. If you already have settings, choose another filename and pass it with `--config`.

```json
{
  "seed": 17,
  "tracks": [
    {"effect": "waves", "gain_db": -20},
    {"effect": "wind", "gain_db": -25}
  ]
}
```

Run `python3 delivery.py sound final-01` for one shot or `python3 delivery.py sound cut-final-01` for a cut. The silent master stays intact. A new copy gets a 48 kHz stereo AAC track. Listen for levels, clean starts and stops, and sync. The [sound reference in Chinese](../references/delivery.md#声音时间线) lists the other effects.

## Troubleshooting

| Symptom | First check |
| --- | --- |
| `Missing assets` | Check every filename in `scene.json` under `assets/`. Supply the missing artwork or remove unused example layers |
| `Missing clang++` or Metal device unavailable | Use a Metal-capable Mac, run `xcrun --find clang++`, and inspect the take's `render.log` |
| FFmpeg cannot find `libx264` | Run `ffmpeg -hide_banner -encoders \| grep -w libx264`. Check which FFmpeg installation your shell resolves |
| Gaps at the edges | Extend the background or shorten the camera move. Inspect the first and last frames |
| Asset mismatch during restore | Locate the original image for that take and verify its path and checksum. Keep your current version separately |
