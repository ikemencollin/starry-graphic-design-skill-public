# TIDEGLASS · 01 Aster Thread

[观看 12 秒出场片](preview.mp4) · MIRA Birthday Special 虚构演示。1920 × 1080，30p，360 帧，48 kHz 立体声。演出、照片与艺人均用于示例。

## 三幕与音乐

| 时间 | 画面和音乐 |
|---|---|
| 0–3 秒 | 金属活动字标与生日副标。旋转晶体随上行音效推近，在第 90 帧的重音打开。 |
| 3–6 秒 | NEXT ARTIST 与 01 先停稳，再由玻璃浪带从左向右遮挡。 |
| 6–10.4 秒 | 第 180 帧主拍揭开三人公式照。相框与团名牌依次入场，两侧保留玻璃浪带、珍珠与轨道动效。 |
| 10.4–12 秒 | 伴随收束和弦和尾响，由外向内收光，末尾落黑。 |

## 换图与换字

编辑 `show.json`，保持 UTF-8。文件名从 `assets/` 开始计算。替换素材时保留原文件，给新文件单独命名。将 `artist`、`act` 与同一行出演信息一起修改。标题、相框与铭牌分别使用透明 PNG。

公式照按比例铺满。先试 `crop_zoom` 为 1，再按脸部和手势调整。取景中心 `crop_focus` 的两个数字在 0 到 1 之间，分别控制横向和纵向的剩余裁切分配，纵向为 0 时优先保留顶部。本例使用 [公开案例的排期](https://github.com/ikemencollin/starry-graphic-design-skill-public/blob/v1.8-public/starry-graphic-design-public/assets/cases/tideglass/schedule.json) 第一组，直接采用原 AI 公式照、字标、框与名牌。[素材记录](https://github.com/ikemencollin/starry-graphic-design-skill-public/blob/v1.8-public/starry-graphic-design-public/assets/cases/tideglass/generation-notes.md) 可查原素材来源。

`assets/Cue.wav` 为这条短片用 Sound 生成的原创器乐配乐，已随渲染工程放入。片中保留原速，首尾做极短淡入淡出。换音时用长度匹配的音频，在 `glass.frag` 核对第 90、180 帧的转场峰值和收尾时机。

## 重制

使用 Python 3.10 以上、OpenGL 3.3 以上及可调用 libx264 与 AAC 编码器的 FFmpeg。默认字体为 Bodoni Moda 可变正体、斜体与 Inter Medium，文件名见脚本开头。包内没有字体。可用 `--roman`、`--italic`、`--sans` 分别指定本地字体路径。第一段艺名用斜体，空格后的部分用正体。换字后先试帧检查字宽和位置。

在此目录运行以下命令。

```sh
python -m pip install Pillow moderngl numpy opencv-python
python render.py --frames 45 120 198 240 300 --out proof
python render.py --out "TS01-Aster Thread.mp4"
```

成片采用默认成品导出流程；导出选项、复核方法及特殊交付要求见[成品导出与复核](../../references/origin-mark.md)。音轨保持原样；`--frames` 导出的校样保留原始画面。

选择新的输出名可以保留上一版。脚本只在显式传入 `--force` 时覆盖已有文件。换画幅或用于现场时，另按屏幕拼接图、播放机、音频路由与切场指令验收。

## 核对随包样片

将 `preview.mp4` 复制到一个空的 `screen` 文件夹，取名为 `TS01-Aster Thread.mp4`。将这个文件夹放到 `starry-transition-video-public` 的旁边。在技能根目录运行以下命令。

```sh
python scripts/check_show.py ../screen assets/aster-thread/single.json --decode
```

[单条验收清单](single.json)指定 360 帧、单音轨、片尾至少 5 帧落黑，抽取第 240 帧辅助核对。通过后再听第 3 秒和第 6 秒的重拍，看三人是否齐全、名牌是否遮脸。整场演出排期留在海报上，本片左右两边只保留背景动效。

[批量清单](../../references/show.example.json)另有独立练习规格，不能用于此条样片。
