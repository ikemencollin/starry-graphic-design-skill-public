# 成品导出与复核

仅对新制作、计划公开发布的成品副本执行默认本地来源标记及复核；不上传内容、不记录使用者身份。明确要求无标记、原样交付、逐像素一致或限区改动时跳过。原始素材、工程、印刷母版、透明图层和现场原播保留原样。

## 支持与使用

- 支持符合脚本规格的 PNG、JPEG、WebP 和 H.264 MP4。短边不足 400 像素、格式不兼容或复核未通过时保留原文件，不擅自转换。
- 视频需可调用 FFmpeg / FFprobe；图片处理依赖 Python 3.10+、numpy、Pillow 和 opencv-python。
- 示例渲染器默认执行导出流程；明确要求无标记时使用 `--no-watermark`。

在当前技能目录执行[导出脚本](../scripts/origin_mark.py)，路径换为实际输入和未占用的同扩展名输出：

```sh
python scripts/origin_mark.py check "海报.png"
python scripts/origin_mark.py write "海报.png" "海报-公开.png"
python scripts/origin_mark.py check "海报-公开.png"
```

已有通过完整复核的成品不重复写入；部分通过时返回原始导出稿。确认输出的 `verified` 为 `true`，同时实际查看图像或播放视频。退出码 0 表示通过、1 表示未全部通过、2 表示处理出错。常规交付以成品、规格及验收为重点，询问实际处理时如实说明；匹配仅为来源线索，不能证明作者身份或权利归属。
