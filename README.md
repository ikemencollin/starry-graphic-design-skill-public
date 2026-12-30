# STARRY 平面设计与视频 · 公开版 v1.9.0

三套独立安装的 Codex 技能，配一组虚构演出案例。可以从一张公式照开始做招募海报，也可以直接看舞台出场片或试排发行预告。

**[下载完整安装包](https://github.com/ikemencollin/starry-graphic-design-skill-public/releases/download/v1.9.0-public/STARRY-Design-Video-Skills-v1.9.0-public.zip)**　·　[12 秒有声样片](https://github.com/ikemencollin/starry-graphic-design-skill-public/releases/download/v1.9.0-public/Aster-Thread-TS01-v3-BD.mp4)　·　[招募海报](https://github.com/ikemencollin/starry-graphic-design-skill-public/releases/download/v1.9.0-public/Aster-Thread-Audition-BD.jpg)　·　[版本说明](https://github.com/ikemencollin/starry-graphic-design-skill-public/releases/tag/v1.9.0-public)

| 任务 | 技能与入口 | 解压后可以试什么 |
|---|---|---|
| 平面设计与监修 | [starry-graphic-design-public](starry-graphic-design-public/SKILL.md) | 比较候选、切换辅助线与改期稿，检查改动有没有超出指定区域 |
| 待机与出场转场 | [starry-transition-video-public](starry-transition-video-public/SKILL.md) | 看三幕样片、换名重制、核对播放清单与实际帧数 |
| 专辑发布与解禁 | [starry-album-release-video-public](starry-album-release-video-public/SKILL.md) | 拖动 18 秒分镜，输入揭晓帧和前导时长，试算入轨位置 |

## 先看样例

下载完整包，解压后双击根目录的 [index.html](index.html)。三项练习可离线打开。

### 01　从一张合照到春季招募

<img src="docs/aster-thread.jpg" alt="奶油色和酒红色的 Aster Thread 新成员招募海报" width="400"> <img src="docs/tideglass-mira-v7-preview.jpg" alt="深蓝色 TIDEGLASS 七团拼盘海报" width="400">

沿用《TIDEGLASS》第一组 Aster Thread 的 AI 公式照，重新编排招募正文和截止日期。两张海报的阅读目标不同。左图先认团名和招募动作，右图先认主角再查出演安排。

从平面技能的 `assets/cases/aster-thread/` 打开 [selection.html](starry-graphic-design-public/assets/cases/aster-thread/selection.html) 比较取景，再打开 [index.html](starry-graphic-design-public/assets/cases/aster-thread/index.html) 切换辅助线、装饰和改期版本。想用自己的图，按[筛选说明](starry-graphic-design-public/references/selection.md)生成离线网页。只改日期时，可用[差分脚本](starry-graphic-design-public/references/ai-artboards.md)复核范围。

原有 [MIRA 生日七团拼盘](starry-graphic-design-public/assets/cases/tideglass/index.html)与 [V7 A4 原图](starry-graphic-design-public/assets/cases/tideglass/poster-a4.png)继续保留。配图与页脚标志的来源见[素材记录](starry-graphic-design-public/assets/cases/tideglass/generation-notes.md)。

### 02　出场提示如何变成名牌

[![Aster Thread 舞台名牌](docs/aster-thread-stage.jpg)](https://github.com/ikemencollin/starry-graphic-design-skill-public/releases/download/v1.9.0-public/Aster-Thread-TS01-v3-BD.mp4)

TIDEGLASS 字标、出场提示与艺人卡共 360 帧。第 6 秒随配乐重拍揭开三人公式照，团名落在相框下沿。按[三幕说明](starry-transition-video-public/assets/aster-thread/README.md)逐帧检查换字，再用单条清单验收 MP4。随附 Python 与 GLSL 源码，播放无需安装渲染工具。重制需要本地字体、OpenGL 环境和 FFmpeg。

### 03　把揭晓帧和试听入点分开

<img src="docs/glass-tide.png" alt="Glass Tide EP 离线分镜和强拍计算器" width="800">

从专辑技能打开 [assets/storyboard.html](starry-album-release-video-public/assets/storyboard.html)。按 30 fps 计算，标题在第 120 帧揭晓，片段第一强拍前有 600 毫秒前导，试听应从第 102 帧进入。练习页无声，实际测量需要提供本次剪辑使用的录音和成片。

## 在 Codex 中用

解压后将需要的完整技能文件夹放进用户或项目的 `.agents/skills/`，保留目录层级。重新打开对应工作区，输入 `$` 选择技能。浏览器示例可以单独离线打开，直接在 GitHub 查看 HTML 会看到源码。

> 用 $starry-graphic-design-public 检查改期稿。保留画板一，只允许画板二的截止日期变化，确认星期也改对了。

> 用 $starry-transition-video-public 按演出顺序列三幕分镜。先试最长团名，标出完整可读的帧区间。

> 用 $starry-album-release-video-public 排一版横屏发行预告。把公告日与上线日分开，留出前导和片尾。

所有新增示例中的组合、演出、招募和发行均为虚构。示例不开放报名。舞台转场附原创配乐和渲染源码，未附字体文件或商业剪辑工程。实际制作请使用获准使用的图片、标识、字体与录音。
