# 放映包验收

## 随包样片与批量练习

核对随包的 12 秒有声样片时，按[单条验收说明](../assets/aster-thread/README.md#核对随包样片)操作。下文是另一项需要自己准备素材的批量练习。

## 虚构场次练习

[场次清单](show.example.json)演示一场三组演出，第二组待补。每条转场 8 秒，待机 12 秒，全场无音轨。当前放映目录只应有以下三个文件。此处仅定义练习规格，媒体另备。

```text
playback/
  Holding.mp4
  TS01-Aster Thread.mp4
  TS03-Soda Atlas.mp4
```

用单独的目录保存清单和报告。在技能目录运行以下命令，替换文件位置。需要 Python 3.10 以上，且命令行能直接运行 ffmpeg 和 ffprobe。将报告保存为 UTF-8。

```sh
python scripts/check_show.py playback references/show.example.json --decode > before.json
```

补片时保留原编号，将第二组文件加入新目录。复制清单为 `complete.json`，把 `pending` 设为 `[]`。先读过首轮报告的 `errors` 和 `review`，再与新目录比较。

```sh
python scripts/check_show.py playback-new complete.json --decode --baseline before.json --replace TS02 > after.json
```

`--replace` 可列多个编号，也可列 `loop`、`still`、`logo`。未列出的文件若增删、改名或内容发生变化，脚本会报告差异。基线应来自同一场次的合格版本。

## 改成自己的场次

| 字段 | 填写和检查方式 |
|---|---|
| `acts`、`pending` | 每组给出编号和正式显示名。成片按 `TS01-显示名.mp4` 命名。暂缓组仍列入出演表，另把编号写入 `pending` |
| `size`、`fps`、`frames` | 宽高写整数，帧率可写 `30000/1001`，片长写实际整数帧数。不同规格分目录验收 |
| `codec`、`pixel_format` | 填入播放机认可的编码和像素格式。核验的是平均帧率，另查时间戳是否均匀 |
| `loop`、`loop_frames`、`still`、`logo` | 待机影片另填帧数。静态背景和透明标识按同一画幅提供 PNG。无需交的文件从配置中去掉 |
| `audio`、`loop_audio` | `silent` 要求无音轨，`required` 要求单音轨，`same` 还会比较转场间的音频包，`any` 不限音轨数。静音音轨仍算一条音轨 |
| `audio_start_tolerance_ms` | 可选。检查首条音频流与视频流起点的毫秒差。对拍需另看内容 |
| `hold_frame`、`black_tail_min` | 从 0 开始填落版帧。若导播要求结尾落黑，可填写最短黑场帧数。两项均需 `--decode` |

## 怎样读报告

- 退出码 0 表示所设检查通过，1 表示存在不符，2 通常是输入或依赖出错。清单外的旧视频、工程和子目录也会报错。除文件校验值外，默认只查元数据和必要的图片通道。
- 加 `--decode` 会完整解码影片，核对帧数。待机的 `seam_mae` 是首尾两帧的小图平均灰度差，可与片内最大步差 `max_step_mae` 比较。落黑用缩小后的平均亮度估算，暗场需要人工确认。
- `pending` 有值时仍有缺项。若落版中央区域重复，`review` 会提示查图。即使没有提示，也要把各组实际落版帧按出演顺序排在一起，比对照片、姓名和文件名。
- 解压后重跑同一清单。透明标识各在深浅底试一次，再实播两轮待机和相邻两条转场。交接中区分软件解码、模拟裁切和现场实机测试。
