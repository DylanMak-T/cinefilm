[← Cinefilm](../README.md)

# Cinefilm · Local production

[English](#user-content-cinefilm-en)　·　[简体中文](#user-content-cinefilm-zh)

<details name="cinefilm-language">
<summary><strong>简体中文</strong>　·　从新建工程到复拍</summary>

<div id="cinefilm-zh" align="center">

[English](#user-content-cinefilm-en)　·　**简体中文**

[新建工程](#新建工程) · [准备素材](#给第一条镜头准备素材) · [预览与输出](#预览与输出) · [比较与恢复](#比较与恢复) · [声音](#多镜头与声音) · [排查问题](#排查问题)

</div>

如果习惯让 Codex 执行，直接在对话框中使用 `$cinefilm` 即可。这里演示底层命令，方便你检查配置、更换素材，或在已经拍好的工程里重做一个镜头。

## 新建工程

下面假定技能安装在个人目录，当前工作目录是存放影片的位置。项目级安装请把 `SKILL` 改成真实的绝对路径。

```sh
SKILL="$HOME/.agents/skills/cinefilm"
python3 "$SKILL/scripts/new_film.py" films/beacon \
  --idea '暴雨过后，一座荒废多年的灯塔突然重新亮起。' \
  --seconds 12 --size 1920x1080 --fps 30
cd films/beacon
python3 film.py --help
```

`new_film.py` 不联网。目录已存在时会停止，续拍请直接进入原目录。默认画质是 `standard`，新建时加 `--quality high` 会把增强画质写入工程。要加载带时间点的计划，参考[灯塔分镜](../examples/after-the-squall/README.md#在自己的项目里试拍)。

```text
beacon/
├── brief.md                 创意、观看顺序与试拍笔记
├── assets/
│   ├── original/            原始素材
│   ├── layers/              底板和透明图层
│   ├── depth/               深度图
│   └── geometry/            带 UV 的 OBJ
├── config/
│   ├── scene.json           输出规格、图层和光学参数
│   └── camera.json          机位、焦距、焦点与时间
├── prompts/                 素材来源和制作指令
├── src/  shaders/           本镜头的代码与着色器
├── film.py                  编译、渲染和编码
├── delivery.py  ambience.py 审片和声音
└── previews/  output/  checks/
```

## 给第一条镜头准备素材

模板给了三个示例位置。可以按下表放入你有权使用的图片，也可以改 [scene.json](../assets/starter/config/scene.json) 里的 `file`。所有路径都相对本片的 `assets/`，不要重复填写 `assets/`。

| 文件 | 画面 | 检查 |
| --- | --- | --- |
| `assets/layers/distance.png` | 一张不透明的远景 | 近景完全移出后，海天仍然连续，四角不露底 |
| `assets/layers/subject.png` | 带透明通道的主体 | 塔尖和栏杆没有白边，轮廓后方没有第二座塔 |
| `assets/layers/near.png` | 靠近镜头的前景 | 系缆柱有足够的画外余量，移动时看不到素材裁边 |

首轮可以让 Codex 根据三张图校准构图。把下面这段话粘贴到打开了工程目录的 Codex 中。

```text
$cinefilm 继续当前工程。只用 assets/layers 里的三张图，先核对透明通道和画幅。
让近景先退出，主体保持清晰，检查首尾两帧会不会露底。先做预览，暂不输出正式版。
```

### 手动校准

- `z` 以米为单位。保留至少两个不同深度的可见世界图层。越靠近相机，横移时通常走得越快。
- `rect` 是标定帧上的 `[左, 上, 宽, 高]`，相对整幅画面归一化。全画幅是 `[0, 0, 1, 1]`。一张 16:9 远景铺到 16:9 输出上时，可用 `[-0.10, -0.10, 1.20, 1.20]` 给四周留余量。更换了素材比例就要重新校准。
- [camera.json](../assets/starter/config/camera.json) 里 `keys` 的 `t` 从 0 严格递增至 1。位置依次为右、下、前，旋转依次为偏航、俯仰、滚转。让镜头抬高时，第二个位置分量减小。
- 转折发生在第 5 秒时，可以给 `scene.json` 顶层增加 `"review_seconds": [4.9, 5.0, 5.2]`，让检查图包含这些时刻。它只负责抽帧，点灯逻辑仍要写入场景或着色器。

[美术与补景](../references/flow.md) · [镜头参数](../references/render.md) · [水面、风与 OBJ](../references/world.md)

## 预览与输出

进入单镜头目录，先生成预览。

```sh
python3 film.py preview
open previews/preview-01.mp4
open checks/preview-01/contact.jpg
```

从头到尾看一次，再暂停看遮挡边缘、地平线和灯芯。若只想评估增强画质，用同机位试拍第二版。

```sh
python3 film.py preview --quality high
python3 film.py profile
```

`--quality high` 仅覆盖这一次。`profile` 按工程设置抽样，估算不含编码的渲染时间。希望正式版也使用增强画质时，在 `final` 后同样加 `--quality high`。选好再输出。

```sh
python3 film.py final
python3 delivery.py review final-01 --frames 150 155 247
```

以上帧号适用于 12 秒、30 fps 的例子。短片时长不同请改成片内帧号，或省去 `--frames`。检查 `output/final-01.mp4` 和 `checks/review-final-01-01/` 中的连续帧。每轮都用实际生成的编号。

## 比较与恢复

在同一个镜头下，比较两次画幅、帧数和帧率相同的预览。第一版在上方或左侧。

```sh
SKILL="$HOME/.agents/skills/cinefilm"
python3 "$SKILL/scripts/takes.py" compare preview-01 preview-02
```

若要从旧版继续，恢复到全新目录。下例使用 `preview-01`，也可以指定 `final-01`。

```sh
python3 "$SKILL/scripts/takes.py" restore preview-01 ../beacon-replay
cd ../beacon-replay
python3 film.py preview
```

`recipe/` 保存当时的代码、配置和提示词。工具会将素材与 `run.json` 中的 SHA-256 逐一核对。换图时用新文件名，保留原件，否则无法从快照中恢复原图。

## 多镜头与声音

新建时给 `new_film.py` 加上 `--plan path/to/plan.json`，传入[多镜头分镜计划](../references/directing.md#拍攝計劃)。每镜填写独立的 `id`、动作 `action` 和机位 `camera`。`end` 从全片开头累计计时，可选的 `review_seconds` 则从该镜头开头计时。下面的两镜示例共 8 秒。

```json
{
  "world": "黄昏的海湾，一只红色浮标漂在尚未亮灯的灯塔下方。",
  "shots": [
    {"id": "bay", "end": 4, "action": "浮标随涌浪升起。", "camera": "贴近水面向右横移。"},
    {"id": "lamp", "end": 8, "action": "塔灯亮起。", "camera": "固定机位对准透镜。", "review_seconds": [0.5, 1.5]}
  ]
}
```

每个镜号会有自己的 `shots/<镜号>/film.py`。逐镜准备素材并分别输出预览和正式版，回到含 `plan.json` 的影片根目录。如果两镜的首版编号都是 `preview-01` 和 `final-01`，就可以按下列命令合片。

```sh
python3 assemble.py preview bay=preview-01 lamp=preview-01
python3 assemble.py final bay=final-01 lamp=final-01
python3 delivery.py review cut-final-01
```

合片顺序取自计划，每个镜头都需要指定版本。输出在 `output/cut-final-01.mp4`。查看切点两侧，确认人物朝向、光照、潮水和运动没有突然重置。

需要海浪和风声时，把这段示例保存为影片根目录的 `config/sound.json`。若已有配置，另存为其他文件并用 `--config` 指定。

```json
{
  "seed": 17,
  "tracks": [
    {"effect": "waves", "gain_db": -20},
    {"effect": "wind", "gain_db": -25}
  ]
}
```

单镜头运行 `python3 delivery.py sound final-01`，多镜头运行 `python3 delivery.py sound cut-final-01`。工具会保留无声母版，另存 48 kHz 双声道 AAC 版本。请试听音量、起止和动作同步。更多声效见[声音时间线](../references/delivery.md#声音时间线)。

## 排查问题

| 症状 | 先检查 |
| --- | --- |
| `Missing assets` | `scene.json` 的每个文件都要能在 `assets/` 下找到。缺少图层时，先准备素材或删除未使用的示例层 |
| `Missing clang++` 或无法创建 Metal 设备 | 确认使用支持 Metal 的 Mac，运行 `xcrun --find clang++`，并查看本轮 `render.log` |
| 编码器找不到 `libx264` | 运行 `ffmpeg -hide_banner -encoders \| grep -w libx264`，核对终端正在调用哪一个 FFmpeg |
| 画面边缘漏底 | 扩充底板或缩短镜头位移，检查首尾帧。提高采样无法补齐缺失的画面 |
| 版本恢复报素材变化 | 找回对应版本的原图，核对路径和指纹，保留当前文件的独立副本 |

</details>

<details name="cinefilm-language" open>
<summary><strong>English</strong>　·　From first setup to a reshoot</summary>

<div id="cinefilm-en" align="center">

**English**　·　[简体中文](#user-content-cinefilm-zh)

[Setup](#create-a-project) · [Artwork](#prepare-the-first-shot) · [Export](#preview-and-export) · [Restore](#compare-and-restore) · [Sound](#editing-and-sound) · [Troubleshooting](#troubleshooting)

</div>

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

`new_film.py` runs offline and stops if the destination exists. To resume a film, enter its directory. New projects use `standard` quality by default. Add `--quality high` when creating a project to save enhanced quality as its default. To start with timed review points, try the [lighthouse shot plan](../examples/after-the-squall/README.md#try-the-shot-plan).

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

</details>

<!-- Edit local-workflow.md and copy it to local-workflow.en.md to keep both URLs in sync. -->
