[← Cinefilm](../../README.md)

# After the Squall · 《潮汐以後》

[English](#user-content-cinefilm-en)　·　[简体中文](#user-content-cinefilm-zh)

<details name="cinefilm-language">
<summary><strong>简体中文</strong>　·　镜头拆解</summary>

<div id="cinefilm-zh" align="center">

[English](#user-content-cinefilm-en)　·　**简体中文**

**暴雨過後，一座荒廢多年嘅燈塔突然重新亮起。**

</div>

![开场，潮湿的系缆柱和铁链占据近景，守灯屋破败，塔顶熄灭](opening.jpg)

先让观众看清一座废弃的塔。如果开场就点灯，观众只会看到一座正在工作的灯塔。于是镜头在黑暗的灯室前停留了将近五秒，守灯屋的窗户则从头到尾都保持黑暗。

## 把一句话变成镜头

| 时刻 | 观众看到什么 | 制作时看哪里 |
| --- | --- | --- |
| 0–5 秒 | 前景的铁链从左下退出，露出海面 | 固定焦距，靠相机位移拉开近岸、灯塔与远礁的运动差 |
| 约 5 秒 | 灯室第一次出现暖光 | 塔身与灯芯一起移动，守灯屋的窗洞仍然黑着 |
| 约 8.2 秒 | 扫光正对镜头，水面跟着一亮 | 把玻璃、空气中的散射和水面碎光分开控制 |
| 11–12 秒 | 光束向左移，灯芯留在原处 | 光束离开后仍能认出塔顶的铁栏和亮着的灯 |

| 初亮 · 第 155 帧 | 迎面扫光 · 第 247 帧 |
| :---: | :---: |
| ![第 155 帧，灯室刚刚亮起](first-light.jpg) | ![第 247 帧，在暖色高光中仍能辨认窗格](sweep.jpg) |

## 三张图片如何撑起空间

原片在 Google Flow 里用 Nano Banana 3 图片模式得到三张 2720 × 1530 图。第一张确定透视、塔身和岩岸。第二张按相同视角移除岛屿，补出后方的海天。第三张提供近岸、系缆柱和铁链的透明前景。塔与岩岸从第一张图中提取，和新增的局部几何一起参与遮挡。

| 布景 | 本片的处理 |
| --- | --- |
| 近岸 · 约 12 米 | 湿岩有倾斜，系缆柱有半圆柱表面。相机前进时，这层最先退出画面 |
| 海面 | 透视网格承担波浪，岸线单独处理湿边、泡沫和飞沫 |
| 灯塔 · 约 104 米 | 用圆弧和深度网格支撑塔身、屋顶与礁石。以灯室玻璃为基准定位发光点 |
| 远景 · 约 2,000 米 | 把海岬和天空投到远处，给相机两端的视野留出余量 |

这些是虚构布景的坐标。相机使用 **43 mm** 固定焦距，向右约 5.7 米、向前约 8.9 米、升高约 1 米。塔后侧没有建模，换成绕塔一周的镜头需要额外的几何与贴图。

## 怎么知道灯亮对了

![灯室连续帧，上半组从黑暗到点亮，下半组记录正面扫光及恢复](ignition.png)

上两行是第 147–158 帧，下两行是第 241–252 帧。每组从左至右阅读，帧号从 0 开始。

第 151 帧出现暖色。以预测的灯芯位置为中心，在成片上逐帧读取 27 × 27 像素区域，平均灰度从第 152 帧起一直达到 170 或以上。这个阈值只服务于本镜头。窗格是否被高光淹没、灯芯是否偏离塔身，还需看连续帧。

有自己的同名图层 `lantern` 和追踪点 `track_uv` 时，可以在拍好的单镜头目录里用同一套[取样工具](../../scripts/measure_light.py)。视频和 `motion.csv` 必须出自同一次渲染。

```sh
SKILL="$HOME/.agents/skills/cinefilm"
python3 "$SKILL/scripts/measure_light.py" output/final-01.mp4 \
  checks/final-01/motion.csv --layer lantern --radius 13 --threshold 170
```

## 七轮试拍改了什么

1. **第一、二版**　有几帧海面穿过礁石，在干岩上方悬成一小片。重新定义干岩遮水的边界，只让湿边跟随浪头。
2. **第三、四版**　飞沫像等距的珠子。把部分水滴换成半透明水雾，减小浪尖过白的反光。
3. **第五、六版**　收窄灯室高光，保住玻璃斜格。调整相机起点，给塔尖上方多留一点天空。
4. **第七版与正式输出**　减小水纹位移，正式版采用两倍空间取样。近岸个别白沫仍有轻微拉伸。

最终版在 M1 Pro 上用 `standard` 模式渲染，内部 3840 × 2160，每帧 3 次时间采样，输出 1920 × 1080 的无声 H.264 文件。12 秒共 360 帧，解码检查未发现全黑帧或重复灰度帧。

![第 330 帧，灯光越过镜头，照向左侧海雾](after-the-squall.jpg)

## 在自己的项目里试拍

[plan.json](plan.json) 把原片的镜头设计整理成可读取的分镜计划。下面的命令会在当前工作目录创建一个 12 秒、360 帧的单镜头工程，无需调用生图服务。

```sh
SKILL="$HOME/.agents/skills/cinefilm"
python3 "$SKILL/scripts/new_film.py" films/after-the-squall \
  --idea '暴雨过后，一座荒废多年的灯塔突然重新亮起。' \
  --plan "$SKILL/examples/after-the-squall/plan.json" \
  --seconds 12 --size 1920x1080 --fps 30
```

打开新工程的 `brief.md` 和 `config/direction.json`，核对机位、动作与检查时刻。然后在 Codex 里输入下面的指令。

```text
$cinefilm 继续 films/after-the-squall，按 brief.md 的计划拍一条新片。
先检查已有素材。把近岸、塔和海天放在不同深度，按 43 mm 的视野布置相机。
第 5 秒左右点灯，扫光离开后保持灯芯亮着。先给我看预览和点灯前后的连续帧。
```

这里提供剧照和分镜。新建命令只生成工程、帧范围和检查时刻。静态素材、实际相机关键帧、浪花与扫光逻辑仍需为新片制作。手动操作可参考[本地制作指南](../../docs/local-workflow.md#user-content-cinefilm-zh)。

</details>

<details name="cinefilm-language" open>
<summary><strong>English</strong>　·　Shot breakdown</summary>

<div id="cinefilm-en" align="center">

**English**　·　[简体中文](#user-content-cinefilm-zh)

**A storm has just passed. A lighthouse abandoned for years suddenly lights up again.**

</div>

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

The starter creates the project, frame range, and review points. Your new take still needs artwork, camera keyframes, and code for the spray and sweeping light. See the [local production guide](../../docs/local-workflow.md) for manual control.

</details>

<!-- Edit README.md and copy it to README.en.md to keep both URLs in sync. -->
