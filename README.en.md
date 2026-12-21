<div align="center">

# Cinefilm · A short film from one sentence

[English](#user-content-cinefilm-en)　·　[简体中文](#user-content-cinefilm-zh)

[![Codex Skill](https://img.shields.io/badge/Codex-Skill-72A822?style=plastic)](SKILL.md "Read the skill instructions (Chinese)")
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-007EC6?style=plastic)](https://www.python.org/downloads/macos/ "Get Python for macOS")
[![C++20](https://img.shields.io/badge/C%2B%2B-20-1B76AB?style=plastic)](assets/starter/src/ "Browse the C++ renderer")
[![Apple Metal](https://img.shields.io/badge/Apple-Metal-7263BC?style=plastic)](assets/starter/shaders/ "Explore the Metal shaders")
[![FFmpeg H.264](https://img.shields.io/badge/FFmpeg-H.264-19B98E?style=plastic)](https://ffmpeg.org/download.html "Get FFmpeg")

https://github.com/user-attachments/assets/6b4e2e09-4232-4b09-83b5-6705cc2fe178

**After the Squall** · 《潮汐以後》　/　12 s　/　1920 × 1080　/　30 fps　/　One continuous shot

</div>

<details name="cinefilm-language">
<summary><strong>简体中文</strong>　·　一句话电影短片</summary>

<div id="cinefilm-zh" align="center">

[English](#user-content-cinefilm-en)　·　**简体中文**

**给 Codex 一句场景描述，得到一支短片和一份能改机位、调光、重新渲染的工程。**

[快速开始](#快速开始) · [提示词示例](#提示词示例) · [灯塔案例](#灯塔案例) · [工作原理](#工作原理) · [本地复拍](#本地复拍) · [常见问题](#常见问题)

</div>

> 暴雨过后，一座荒废多年的灯塔突然重新亮起。

前五秒，铁链和系缆柱慢慢从左下角退出。观众有时间看清塌陷的屋顶，确认灯室里一片漆黑。等第一束暖光穿过海雾，镜头仍然留在海上。谁点的灯？

Cinefilm 把这类场景分成可以单独修改的部分。Codex 设计镜头、准备静态素材，按需要改写工程里的渲染代码。三维摄像机决定不同距离的景物怎么移动，Metal 逐帧计算画面，FFmpeg 输出 MP4。**想让灯晚两秒亮，或让镜头再慢一点，可以在同一份工程里重拍。**

## 快速开始

### 1. 准备一台 Mac

| 需要什么 | 用途 |
| --- | --- |
| 能读写项目、运行本地命令的 Codex | 读入 Skill，制作素材、编写镜头并审片 |
| 支持 Metal 的 Mac 和 Apple Command Line Tools | 用 `clang++` 编译 C++20 / Objective-C++ 渲染器 |
| Python 3.9 或更高版本 | 创建工程、调度渲染、检查输出。基础脚本只用标准库 |
| FFmpeg 和 ffprobe | 编码和检查视频。FFmpeg 需要包含 `libx264` |
| 自备分层图片，或可用的 Google Flow 图片模式 | 有素材就能从本机开始。需要新图时，默认工作流使用已登录的浏览器访问 [Google Flow](https://flow.google.com/) |

在终端检查环境。缺编译工具时运行 `xcode-select --install`。已安装 Homebrew 的用户可用 `brew install ffmpeg` 补齐视频工具。

```sh
python3 --version
xcrun --find clang++
ffmpeg -hide_banner -encoders | grep -w libx264
ffprobe -version
```

### 2. 安装 Skill

把仓库克隆到 [Codex 的个人技能目录](https://learn.chatgpt.com/docs/build-skills)。已经安装过同名技能时，先确认保留哪一份。

```sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/DylanMak-T/cinefilm.git "$HOME/.agents/skills/cinefilm"
```

只在一个项目使用时，也可以把它装到该项目的 `.agents/skills/cinefilm`。选择一种安装位置即可。回到 Codex，输入 `$cinefilm` 查找技能。列表尚未更新时，重启 Codex。

### 3. 在 Codex 里说一句话

在有写入权限的创作目录打开 Codex，粘贴下面这句。后面的提示词都在 Codex 对话框里使用。

```text
$cinefilm 暴雨过后，一座荒废多年的灯塔突然重新亮起。
```

默认交付 **12 秒、横屏 1080p、30 fps、无声** 的 H.264 短片。工程放在当前目录的 `films/<片名>/`。第一次制作会经历素材准备、试拍、审片和正式输出。只想先看构思，可以在结尾加上「只写分镜，先不要生图或渲染」。

| 想看什么 | 在单镜头工程里打开 |
| --- | --- |
| 第一版试拍 | `previews/preview-01.mp4` |
| 正式成片 | `output/final-01.mp4` |
| 镜头设计与修正记录 | `brief.md` |
| 关键帧拼图、参数及素材指纹 | `checks/final-01/contact.jpg` 和同目录的 `run.json` |
| 当时的配置、代码、提示词 | `checks/final-01/recipe/`，原始图片另存于工程的 `assets/` |

## 提示词示例

从 **时间和天气、主体、一个可见的变化** 写起。要控制镜头，再补充观众站在哪里、何时看见变化。

**控制点灯时机**

```text
$cinefilm 雨后的蓝调时刻，从系缆柱后缓慢向右前方移动。海上只有一座废弃灯塔。
前 5 秒灯室全暗，然后暖光亮起，扫过镜头，最后停在左侧海雾里。12 秒，一镜到底。
```

**用自己的图片做竖屏短片**

```text
$cinefilm 只用我放在素材目录里的远山、屋顶和前景松枝，不上传，不生图。
雪停了，松枝从镜头前掠过，露出山腰唯一亮着的窗。竖屏 9:16，8 秒，24 fps。
```

**把同一场景拍成三镜**

```text
$cinefilm 先拍海湾里起伏的红浮标，再切到灯室里的透镜，最后回到海湾。
光束扫过浮标时，让缺了一角的白漆闪一下。只要风声和海浪声，保留无声版。
```

**接着改上一版**

```text
$cinefilm 继续 films/灯塔 这个工程。保留上一版机位和素材，把点灯推迟到第 7 秒。
先出一版预览，跟上一版同步对比，检查光束转过去以后灯芯有没有熄灭。
```

## 灯塔案例

同一条镜头的三个时刻。注意左下角的系缆柱、灯室的窗格和水面反光。

| 开场 · 0.00 秒 | 点灯后 · 5.17 秒 | 扫过镜头 · 8.23 秒 |
| :---: | :---: | :---: |
| ![近处的系缆柱挡住海面，远处灯塔熄灭](examples/after-the-squall/opening.jpg) | ![前景已经退出，塔顶透出暖光](examples/after-the-squall/first-light.jpg) | ![光束正对镜头，浪面出现暖色的碎光](examples/after-the-squall/sweep.jpg) |

这支片用 Google Flow 的 Nano Banana 3 图片模式制作了 **3 张静态图**。一张定下熄灯的塔和海岸，一张补齐岛后的海天，一张提供带透明通道的近岸。塔与礁石从母图中单独提取。海浪、飞沫、扫光和倒影由本片的代码控制。

- **空间**　43 mm 固定焦距。机位向右约 5.7 米、向前约 8.9 米、升高约 1 米。片中这些距离用于布景标定。
- **审片**　对比第 65 帧和第 80 帧，近柱、灯室、远礁分别向左移动约 88、8、3 像素。可以从成片里量到近快远慢的视差。
- **耗时**　Apple M1 Pro 上，7 次预览的渲染与编码合计约 27.8 秒，正式版单次为 **11.183 秒**。生图、写代码、编译和审片时间另计。

[看完整拆解、点灯连续帧和可加载的分镜计划 →](examples/after-the-squall/README.md#user-content-cinefilm-zh)

## 工作原理

```mermaid
flowchart LR
    A["一句创意"] --> B["Codex<br/>分镜与素材规划"]
    B --> C["自备图片或 Flow<br/>分层与补景"]
    B --> D["Python<br/>工程与时间线"]
    C --> E["C++ 与 Metal<br/>几何、运镜与渲染"]
    D --> E
    E --> F["FFmpeg<br/>试拍与审片"]
    F -->|修正| E
    F -->|通过| G["正式输出<br/>合片与可选环境音"]
```

| 模块 | 实现与入口 | 解决的问题 |
| --- | --- | --- |
| 导演与分镜 | [SKILL.md](SKILL.md) · [导演流程](references/directing.md) | 观众先看到什么、何时揭示主体、是否需要切镜 |
| 工程初始化 | [new_film.py](scripts/new_film.py) | 将时长、帧率和分镜切点转换成各镜的帧范围 |
| 静态美术 | [素材准备](references/flow.md) · [显露与遮挡](references/reveal.md) | 前景移开以后，补齐原本被挡住的背景 |
| 三维场景 | [scene.cpp](assets/starter/src/scene.cpp) · [mesh.hpp](assets/starter/src/mesh.hpp) | 按深度投影贴图，支持深度网格和带 UV 的三角形 OBJ |
| 摄影与渲染 | [camera.json](assets/starter/config/camera.json) · [renderer.mm](assets/starter/src/renderer.mm) · [着色器](assets/starter/shaders/) | 插值相机位置和角度，处理透视、景深、快门采样、光晕与颗粒 |
| 审片与复拍 | [film.py](assets/starter/film.py) · [takes.py](scripts/takes.py) | 编码、检查帧率与色彩、保存版本、同步比较和恢复 |
| 剪辑与声音 | [assemble.py](assets/assemble.py) · [delivery.py](assets/starter/delivery.py) | 按选定版本拼接镜头，另存带同步环境音的副本 |

### 什么时候需要建模

远山、建筑立面和树枝可以放在不同距离的面片上。机位横移时，近处树枝扫过画面，远山只移动一点。需要看见山路起伏时，可以给贴图配深度网格。镜头要绕过建筑转角时，就得补齐侧墙、背面和接触阴影。

这也是选题的边界。风景、建筑、产品小幅运镜和氛围空镜很适合从这里开始。大幅环绕、近景人物表演、真实流体和复杂反射通常需要专门的模型、动作或着色器。参见[环境与几何](references/world.md)。

## 本地复拍

用 Codex 创作时，它会替你操作下面的工具。想手动调机位，先进入**已有素材**的单镜头工程。多镜头工程则进入 `shots/<镜号>/`。

```sh
python3 film.py preview
python3 film.py profile
python3 film.py final
```

`preview` 用约一半的宽高检查运动。`profile` 抽帧估算渲染时间，可跳过。`final` 按工程分辨率输出。预览和正式版分别从 `01` 开始递增，保留旧版。

| 想调整 | 改哪里 |
| --- | --- |
| 推近、横移、对焦 | `config/camera.json` 的 `keys`、`focal_mm` 和 `focus_m` |
| 远近关系、遮挡、取景范围 | `config/scene.json` 的 `layers`、`z` 和 `rect` |
| 高光、颗粒、曝光 | `bloom`、`grain` 和 `exposure`，特殊局部效果写在工程的 `shaders/` |
| 近景材质与接触阴影 | 默认 `standard`。用 `python3 film.py preview --quality high` 单次试拍增强版 |
| 比较或取回旧版 | [复拍命令与素材校验](docs/local-workflow.md#比较与恢复) |
| 合片与环境音 | [多镜头与声音](docs/local-workflow.md#多镜头与声音) |

[从空目录建工程、配置图层到导出成片 →](docs/local-workflow.md#user-content-cinefilm-zh)　·　[完整参数说明 →](references/render.md)

## 常见问题

**要调用 AI 视频模型吗？**

默认流程只在需要时使用 AI 静态图片。用户已有合适素材时可以直接复用。画面运动由本机渲染器计算。Codex 和外部生图服务各自可能涉及账号、网络或用量费用。

**能直接复现《潮汐以後》吗？**

可以在页首观看完整短片，或用[分镜计划](examples/after-the-squall/plan.json)开始试拍。影片的原始分层素材和专用海浪、灯光代码留在原工程。用同一句话开拍会得到新的版本。要复拍自己的作品，请保留整份工程及素材。

**为什么新建工程后提示 `Missing assets`？**

`new_film.py` 负责创建工程。把远景、主体、近景放到 `assets/layers/`，按实际文件修改 `config/scene.json`，或让 Codex 继续准备美术。至少保留两个不同深度的可见世界图层。

**Windows 或 Linux 能直接渲染吗？**

随附的渲染器依赖 Apple Metal、Foundation 和 CoreGraphics。其他系统可以阅读脚本、准备素材和分镜，直接运行这套渲染器需要 Mac。

**工程里会留下什么？**

配置、实际使用的提示词、源码、素材指纹和检查图保存在本地工程。分享前检查 `prompts/`、`checks/` 和素材授权。可选的[项目记忆](references/memory.md)只在 `~/Documents/video` 下且记忆文件齐备时使用，普通项目无需配置。仓库不含个人记忆或账号凭据。

**如何更新？**

按上文安装且未改动本地技能时，执行 `git -C "$HOME/.agents/skills/cinefilm" pull --ff-only`。已建影片拥有独立的源码和配置，更新 Skill 不会改写已拍的片子。

</details>

<details name="cinefilm-language" open>
<summary><strong>English</strong>　·　Getting started with Cinefilm</summary>

<div id="cinefilm-en" align="center">

**English**　·　[简体中文](#user-content-cinefilm-zh)

**Describe a scene to Codex. Get a short film and a project you can relight, reframe, and render again.**

[Quick start](#quick-start) · [Prompts](#prompts) · [The lighthouse shot](#the-lighthouse-shot) · [How it works](#how-it-works) · [Reshoots](#reshoots) · [FAQ](#faq)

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

[See the shot breakdown, frame sequence, and ready-to-load shot plan →](examples/after-the-squall/README.md)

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

Landscapes, architecture, atmosphere, and gentle product shots work well with this approach. Wide orbits, close-up performances, complex reflections, and realistic fluids usually require custom models, motion, or shaders. The [geometry notes](references/world.md) and internal skill references are in Chinese. The [hands-on guide](docs/local-workflow.md) covers the local workflow in English.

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
| Comparing or recovering takes | [Compare and restore](docs/local-workflow.md#compare-and-restore) |
| Joining shots and adding ambience | [Editing and sound](docs/local-workflow.md#editing-and-sound) |

[Build your first project and export a film →](docs/local-workflow.md) · [Full parameter reference in Chinese →](references/render.md)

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

</details>

<!-- Edit README.md and copy it to README.en.md to keep both URLs in sync. -->
