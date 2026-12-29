# TIDEGLASS 01 · Aster Thread

[观看 9 秒样片](preview.mp4) · 1920 × 1080 · 30p · H.264 / BT.709 · 无音轨

这是一张虚构的演出出场卡。水光、玻璃浪带、珍珠、轨道和旋转晶体均由 [着色器](glass.frag) 逐帧绘制。[渲染脚本](render.py) 根据文字的实际轮廓排版，用三张独立蒙版控制换幕。可以单独试换演出名、艺人名和编号。

## 三幕如何衔接

帧从 0 开始，表内含首尾帧。

| 帧 | 画面 | 现场检查 |
| --- | --- | --- |
| 0–83 | 深蓝海面上亮出 TIDEGLASS。第 56 帧开始收字，第 78 帧晶体推近、亮度达峰。 | 核对开场字标与晶体的净距。 |
| 84–137 | 晶体退回，NEXT ARTIST 和出场编号落稳，色调转向浅紫。 | 第 112 帧核对编号，确认侧屏没有切掉文字。 |
| 138–269 | 浪带从左至右擦出 Aster Thread。第 164 帧起保留完整名牌至末帧，约 3.53 秒。 | 核对长名字、底行与最亮的浪尖。末帧可直接切现场。 |

## 在本地重制

播放成片无需安装依赖。重新渲染需要 Python、支持 OpenGL 3.3 的图形环境，以及带 libx264 的 FFmpeg。运行前让终端能直接执行 `ffmpeg`。示例在 Windows、Python 3.14、ModernGL 5.13 与 Pillow 13 下验证。Linux 无窗口环境可加 `--egl`，需已配置 EGL。

默认字形使用 Bodoni Moda 正体与斜体可变字体、Inter Medium。包内不含字体文件。可用 `--roman`、`--italic` 和 `--sans` 分别指定有使用权的本地字体文件。默认文件名见脚本开头。换成中文时请为相应字形指定支持中文的字体。

在脚本目录执行以下命令。先看第三幕的一帧，再渲染全片。

```sh
python -m pip install Pillow moderngl
python render.py --still 175 --out card.png
python render.py --out render.mp4
```

换成另一组虚构艺人时，使用同样的参数试帧和导出。

```sh
python render.py --show TIDEGLASS --artist "Paper Parade" --number 02 --still 189 --out check02.png
python render.py --show TIDEGLASS --artist "Paper Parade" --number 02 --out cue02.mp4
```

默认保留已有输出，明确需要覆盖时加 `--force`。活动名最多 20 个字符，艺人名最多 36 个字符，编号最多 4 个字符。艺人名按第一个空格分成斜体与正体两段。长名会等比缩小，正式播放前请在目标观看距离复核可读性。实际屏幕的接缝、遮挡和切换时机需现场确认。

## 用随附成片跑一次验收

在技能目录旁新建空目录 `screen`，把 `preview.mp4` 复制进去，命名为 `TS01-Aster Thread.mp4`。在技能根目录运行以下命令。

```sh
python scripts/check_show.py "../screen" assets/aster-thread/single.json --decode
```

本例用[单条清单](single.json)检查 270 帧、无音轨和第 188 帧的落版。命令成功时报告应显示 `ok` 与 `decoded` 都为 `true`，`pending` 和 `errors` 为空。另附的 `references/show.example.json` 是独立的批量演练，含待机、暂缓和不同帧数，不适用于本条成片。
