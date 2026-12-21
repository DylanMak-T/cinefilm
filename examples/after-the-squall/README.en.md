[← Back to Cinefilm](../../README.en.md)　/　Shot breakdown　·　[简体中文](README.md) · **English**

# After the Squall · 《潮汐以後》

> A storm has just passed. A lighthouse abandoned for years suddenly lights up again.

![A wet chain and bollard in the foreground, a ruined cottage and an unlit lighthouse across the water](opening.jpg)

If the lighthouse were lit from the start, we would see a working lighthouse. The shot gives us nearly five seconds to notice the ruined cottage and the dark lantern room. When the lamp comes on, the cottage windows stay black.

## From one sentence to one shot

| Time | What we see | What to check |
| --- | --- | --- |
| 0–5 s | A chain slips out of the lower left corner, revealing the sea | Keep the focal length fixed. Move the camera to separate the near shore, tower, and distant rocks through parallax |
| Around 5 s | Warm light appears inside the lantern room | The lamp tracks the tower. The cottage stays dark |
| Around 8.2 s | The beam faces the camera and the waves flash | Control the glass, light scattering in the mist, and glints on the water separately |
| 11–12 s | The beam turns left while the lamp holds its position | The railings and the lamp remain visible as the glare eases |

| First light · frame 155 | Beam facing the lens · frame 247 |
| :---: | :---: |
| ![The lamp begins to glow behind the glass](first-light.jpg) | ![The window grid remains visible through the flare](sweep.jpg) |

## Building a set from three stills

The production used three 2720 × 1530 images made with Nano Banana 3 in Google Flow. The first established the perspective, unlit tower, and rocky shore. The second held the viewpoint and removed the island to reveal the sea and sky behind it. The third supplied the near shore, bollard, and chain on a transparent background. The tower and rocks were isolated from the first image and projected onto geometry to control what they hide.

| Part of the set | Treatment |
| --- | --- |
| Near shore · about 12 m | The wet rock slopes away and the bollard sits on a curved surface. This layer leaves the frame first |
| Sea | A perspective mesh carries the waves. The wet line, foam, and spray have separate controls at the shore |
| Lighthouse · about 104 m | Curved surfaces and depth meshes support the tower, roof, and rocks. The glass anchors the light source |
| Horizon · about 2,000 m | The distant headland and sky extend beyond the frame to cover both ends of the camera move |

These distances belong to the virtual set. The **43 mm** camera traveled about 5.7 m right, 8.9 m forward, and 1 m up. The tower has no modeled back. A shot circling the island would need additional geometry and textures.

## Checking the light

![The first two rows show the lamp turning on. The next two show the beam moving across the lens](ignition.png)

Read each row from left to right. The first two rows cover frames 147–158, and the last two cover 241–252. Frame numbering starts at zero.

The first warm glimmer appears at frame 151. A 27 × 27 pixel patch centered on the projected lamp position has a mean grayscale value of at least 170 from frame 152 through the end. That threshold is specific to this shot. The adjacent frames tell us whether the lamp has slipped out of alignment or the flare has erased the window grid.

To repeat the measurement on your own film, set a `track_uv` point on a layer named `lantern`. Run the [sampling tool](../../scripts/measure_light.py) inside the shot directory. Use the video and `motion.csv` from the same render.

```sh
SKILL="$HOME/.agents/skills/cinefilm"
python3 "$SKILL/scripts/measure_light.py" output/final-01.mp4 \
  checks/final-01/motion.csv --layer lantern --radius 13 --threshold 170
```

## What changed over seven previews

1. **Takes 1 and 2.** A thin strip of sea appeared above dry rock in several frames. A revised occlusion boundary kept the dry rock in front of the water while the wet edge moved with the swell.
2. **Takes 3 and 4.** Spray looked like evenly spaced beads. Replacing some droplets with translucent mist and softening the white highlights made the crest read as a wave.
3. **Takes 5 and 6.** Narrowing the glow brought back the diagonal window bars. A slight change in the opening camera angle gave the tower more headroom.
4. **Take 7 and final export.** The last pass reduced water distortion and doubled the internal render dimensions. A few patches of foam near the shore still stretch slightly.

The final pass ran on an M1 Pro in `standard` mode at 3840 × 2160 internally, with three temporal samples per frame. The silent H.264 export contains 360 frames at 1920 × 1080 over 12 seconds. Decoding the film found no black frames or duplicate grayscale frames.

![Frame 330. The beam has passed the camera and reaches into the mist on the left](after-the-squall.jpg)

## Try the shot plan

[plan.en.json](plan.en.json) captures the direction, timing, and review points in English. Run this command from your working directory to create a single 12-second, 360-frame shot. This step runs locally without calling an image service.

```sh
SKILL="$HOME/.agents/skills/cinefilm"
python3 "$SKILL/scripts/new_film.py" films/after-the-squall \
  --idea 'A storm has just passed. A lighthouse abandoned for years suddenly lights up again.' \
  --plan "$SKILL/examples/after-the-squall/plan.en.json" \
  --seconds 12 --size 1920x1080 --fps 30
```

Check `brief.md` and `config/direction.json` in the new project. Then paste this into Codex.

```text
$cinefilm Continue films/after-the-squall. Follow brief.md to make a new take.
Check existing assets first. Place the near shore, tower, and horizon at
different depths and compose for a 43 mm lens. Turn on the lamp around
second five and keep it lit after the beam turns away. Show me a preview
and adjacent frames around the moment the lamp turns on.
```

The starter creates the project, frame range, and review points. Your new take still needs artwork, camera keyframes, and code for the spray and sweeping light. See the [local production guide](../../docs/local-workflow.en.md) for manual control.
