<div align="center">

# Cinefilm · A short film from one sentence

[简体中文](README.md) · **English**

**Describe a scene to Codex. Get a short film and a project you can relight, reframe, and render again.**

[![Codex Skill](https://img.shields.io/badge/Codex-Skill-72A822?style=plastic)](SKILL.md "Read the skill instructions (Chinese)")
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-007EC6?style=plastic)](https://www.python.org/downloads/macos/ "Get Python for macOS")
[![C++20](https://img.shields.io/badge/C%2B%2B-20-1B76AB?style=plastic)](assets/starter/src/ "Browse the C++ renderer")
[![Apple Metal](https://img.shields.io/badge/Apple-Metal-7263BC?style=plastic)](assets/starter/shaders/ "Explore the Metal shaders")
[![FFmpeg H.264](https://img.shields.io/badge/FFmpeg-H.264-19B98E?style=plastic)](https://ffmpeg.org/download.html "Get FFmpeg")

[Quick start](#quick-start) · [Prompts](#prompts) · [The lighthouse shot](#the-lighthouse-shot) · [How it works](#how-it-works) · [Reshoots](#reshoots) · [FAQ](#faq)

https://github.com/user-attachments/assets/6b4e2e09-4232-4b09-83b5-6705cc2fe178

**After the Squall** · 《潮汐以後》　/　12 seconds　/　One continuous shot　/　1920 × 1080　/　30 fps

</div>

> A storm has just passed. A lighthouse abandoned for years suddenly lights up again.

For five seconds, a chain and a mooring bollard slip out of the lower left corner. We have time to notice the collapsed roof and the dark lantern room. A warm beam cuts through the sea mist. The camera stays offshore. Who turned the light on?

Cinefilm gives you control over what changes in a shot. Codex plans the camera move, prepares still images, and adapts the renderer for the scene. A 3D camera gives near and distant objects different paths across the frame. Metal renders each frame and FFmpeg encodes the MP4. **You can delay the light by two seconds or slow the camera down while keeping the same set.**

## Quick start

### 1. Check your Mac

| What you need | What it does |
| --- | --- |
| Codex with permission to edit the project and run local commands | Reads the skill, prepares assets, builds the shot, and reviews the result |
| A Mac with Metal support and Apple Command Line Tools | Compiles the C++20 and Objective-C++ renderer with `clang++` |
| Python 3.9 or later | Creates projects, runs renders, and checks the output using the standard library |
| FFmpeg with `libx264`, plus ffprobe | Encodes H.264 and checks the exported file |
| Your own layered images or access to [Google Flow](https://flow.google.com/) | Bring your own artwork to work locally. When the shot needs new stills, the default workflow uses Flow in a signed-in browser |

Check the tools in Terminal. If the compiler is missing, run `xcode-select --install`. If you use Homebrew, you can install the video tools with `brew install ffmpeg`.

```sh
python3 --version
xcrun --find clang++
ffmpeg -hide_banner -encoders | grep -w libx264
ffprobe -version
```

### 2. Install the skill

Clone this repository into your [personal Codex skills directory](https://learn.chatgpt.com/docs/build-skills). If you already have a skill called `cinefilm`, check which copy you want to keep.

```sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/DylanMak-T/cinefilm.git "$HOME/.agents/skills/cinefilm"
```

For a project-specific installation, use `.agents/skills/cinefilm` inside that project. Choose one location. Type `$cinefilm` in Codex to find the skill. Restart Codex if it has not appeared yet.

### 3. Describe the shot in Codex

Open a writable project folder in Codex. Paste this line into the conversation.

```text
$cinefilm A storm has just passed. A lighthouse abandoned for years suddenly lights up again.
```

By default you get a **12-second, silent, landscape 1080p film at 30 fps** in H.264. Codex creates a project under `films/<title>/`, then prepares the artwork, renders a preview, reviews the shot, and exports the finished film. To try the planning step alone, add “Give me the shot plan only. Hold off on image generation and rendering.”

| What to look for | Where to find it in a single-shot project |
| --- | --- |
| First preview | `previews/preview-01.mp4` |
| First final export | `output/final-01.mp4` |
| Direction and revisions | `brief.md` |
| Contact sheet, settings, and asset checksums | `checks/final-01/contact.jpg` and `run.json` in the same folder |
| Code, configuration, and prompts for that take | `checks/final-01/recipe/`. The source images stay in `assets/` |

## Prompts

Start with the time of day, the weather, a subject, and one visible change. To direct the camera, say where the viewer stands and when the change should become apparent.

**Time the first light**

```text
$cinefilm Blue hour after rain. Ease forward and right from behind a mooring bollard.
Keep the abandoned lighthouse dark for five seconds. A warm beam sweeps past
the camera and settles in the mist to the left. One continuous 12-second shot.
```

**Make a vertical film from your images**

```text
$cinefilm Use only the mountain, rooftops, and pine branches in my assets folder.
Keep the files local and skip image generation. Snow has stopped falling.
The branches slide past to reveal the only lit window on the hillside.
Vertical 9:16, 8 seconds, 24 fps.
```

**Cover one scene in three shots**

```text
$cinefilm Start on a red buoy bobbing in the bay. Cut to the lens turning inside
the lantern room, then return to the bay. Catch the chipped white paint on
the buoy as the beam passes. Add only wind and waves. Keep the silent master.
```

**Revise a take**

```text
$cinefilm Continue the project in films/beacon. Keep the camera and artwork.
Delay the first light until second seven. Render a preview, compare it in sync
with the last take, and check that the lamp stays lit as the beam turns away.
```

## The lighthouse shot

Watch the bollard at the lower left, the panes in the lantern room, and the reflection on the water.

| Opening · 0.00 s | First light · 5.17 s | Beam facing the lens · 8.23 s |
| :---: | :---: | :---: |
| ![A bollard partly hides the sea while the lighthouse is dark](examples/after-the-squall/opening.jpg) | ![The foreground clears as the lamp comes on](examples/after-the-squall/first-light.jpg) | ![The beam sweeps across the lens and catches the waves](examples/after-the-squall/sweep.jpg) |

*After the Squall* used **three stills** made in Google Flow with Nano Banana 3. One established the unlit tower and shore. A second filled in the sea and sky behind the island. A third supplied the transparent foreground. The tower and rocks came from the first still. Code written for this shot animated the waves, spray, beam, and reflections.

- **Camera move.** A fixed 43 mm lens traveled roughly 5.7 m right, 8.9 m forward, and 1 m up. These distances describe the virtual set.
- **Parallax.** Between frames 65 and 80, the bollard moved about 88 pixels left, the lantern room 8 pixels, and the distant rock 3 pixels. Those shifts were measured in the finished film.
- **Render time.** On an Apple M1 Pro, rendering and encoding all seven previews took about 27.8 seconds in total. The final pass took **11.183 seconds**. Artwork, programming, compilation, and review took additional time.

[See the shot breakdown, frame sequence, and ready-to-load shot plan →](examples/after-the-squall/README.en.md)

## How it works

```mermaid
flowchart LR
    A["Scene idea"] --> B["Codex<br/>Shot design"]
    B --> C["Your stills or Flow<br/>Layers and clean plates"]
    B --> D["Python<br/>Project and timing"]
    C --> E["C++ and Metal<br/>Camera and rendering"]
    D --> E
    E --> F["FFmpeg<br/>Preview and review"]
    F -->|Revise| E
    F -->|Approve| G["Final cut<br/>Optional ambience"]
```

| Stage | Entry points | Responsibility |
| --- | --- | --- |
| Direction | [SKILL.md](SKILL.md) · [Directing notes](references/directing.md) | Decide what the viewer notices first, when to reveal the subject, and when to cut |
| Project setup | [new_film.py](scripts/new_film.py) | Convert durations, frame rates, and cut points into frame ranges |
| Artwork | [Image preparation](references/flow.md) · [Occlusion](references/reveal.md) | Fill the background that becomes visible as the foreground moves away |
| Spatial layout | [scene.cpp](assets/starter/src/scene.cpp) · [mesh.hpp](assets/starter/src/mesh.hpp) | Project textures at different depths, with depth meshes or triangulated OBJ geometry with UVs |
| Camera and lighting | [camera.json](assets/starter/config/camera.json) · [renderer.mm](assets/starter/src/renderer.mm) · [Shaders](assets/starter/shaders/) | Interpolate camera poses and render perspective, defocus, shutter samples, bloom, and grain |
| Review and reshoots | [film.py](assets/starter/film.py) · [takes.py](scripts/takes.py) | Encode, check timing and color, compare takes, and restore an earlier version |
| Editing and sound | [assemble.py](assets/assemble.py) · [delivery.py](assets/starter/delivery.py) | Join selected takes and export a separate copy with synchronized ambience |

### When does a shot need more geometry?

Mountains, façades, and branches can sit on planes at different depths. As the camera tracks sideways, a nearby branch sweeps across the frame while the mountains barely move. A depth mesh can give a winding road its contours. Once the camera rounds a corner, the building needs side walls, a back, and contact shadows.

Landscapes, architecture, atmosphere, and gentle product shots work well with this approach. Wide orbits, close-up performances, complex reflections, and realistic fluids usually require custom models, motion, or shaders. The [geometry notes](references/world.md) and internal skill references are in Chinese. The [hands-on guide](docs/local-workflow.en.md) covers the local workflow in English.

## Reshoots

Codex can run these commands for you. To work by hand, open a single-shot project **with its assets in place**. In a multi-shot project, enter `shots/<id>/` first.

```sh
python3 film.py preview
python3 film.py profile
python3 film.py final
```

`preview` renders at roughly half the output width and height. The optional `profile` step samples frames to estimate render time. `final` uses the project resolution. Previews and final exports have separate counters starting at `01`, so earlier takes stay available.

| To change | Look here |
| --- | --- |
| Camera movement, lens, and focus | `keys`, `focal_mm`, and `focus_m` in `config/camera.json` |
| Depth, overlap, and framing | `layers`, `z`, and `rect` in `config/scene.json` |
| Highlights, grain, and exposure | `bloom`, `grain`, and `exposure`. Custom local effects live in `shaders/` |
| Surface detail and contact shadows | Start with `standard`. Try `python3 film.py preview --quality high` for one enhanced preview |
| Comparing or recovering takes | [Compare and restore](docs/local-workflow.en.md#compare-and-restore) |
| Joining shots and adding ambience | [Editing and sound](docs/local-workflow.en.md#editing-and-sound) |

[Build your first project and export a film →](docs/local-workflow.en.md) · [Full parameter reference in Chinese →](references/render.md)

## FAQ

**Does it use a generative video model?**

The default workflow uses AI for still artwork when needed. You can supply your own images. The local renderer calculates motion. Codex and image services may require accounts, connectivity, or usage fees.

**Can I reproduce the exact lighthouse film?**

Watch the complete film at the top of this page or start a new take with the [English shot plan](examples/after-the-squall/plan.en.json). The original layered assets and custom wave and lighting code remain in the production project. Keep your own project and source images together for repeatable renders.

**Why does a new project report `Missing assets`?**

`new_film.py` creates the project structure. Put the background, subject, and foreground in `assets/layers/`, then match the filenames in `config/scene.json`. You can also ask Codex to prepare the artwork. Keep visible world layers at two or more distinct depths.

**Can I render on Windows or Linux?**

The bundled renderer uses Apple Metal, Foundation, and CoreGraphics. You can plan shots and prepare assets on other systems. You need a Mac to run this renderer.

**What stays in the project?**

The project stores configuration, prompts, source code, asset checksums, and review images locally. Check `prompts/`, `checks/`, and asset permissions before sharing. Optional [project memory](references/memory.md) only runs under `~/Documents/video` with the required memory files present. The repository includes no personal notes or credentials.

**How do I update?**

If you followed the personal installation above and have no local edits, run `git -C "$HOME/.agents/skills/cinefilm" pull --ff-only`. Existing films keep their own code and configuration when you update the skill.
