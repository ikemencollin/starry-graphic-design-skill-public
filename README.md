# STARRY 平面设计与监修 V2.0

> 帮我做张活动海报，风格还没想好。

把这句话发给 Codex 就能开始。手边有活动文案、排期表或聊天截图，直接发过去，AI 会先整理已有信息，再问还缺什么。

**[下载平面设计 Skill](https://github.com/ikemencollin/starry-graphic-design-skill-public/releases/download/v2.0.0-public/STARRY-Graphic-Design-v2.0.0-public.zip)**　·　[下载设计与视频完整包](https://github.com/ikemencollin/starry-graphic-design-skill-public/releases/download/v2.0.0-public/STARRY-Design-Video-Skills-v2.0.0-public.zip)　·　[打开 KN. 风格导航](https://moodboard.wrdks.live/#guide)　·　[版本说明](https://github.com/ikemencollin/starry-graphic-design-skill-public/releases/tag/v2.0.0-public)

<a href="docs/workflow-v2.png"><img src="docs/workflow-v2.png" width="660" alt="从一句话到活动海报。确认用途和尺寸，核对演出四项资料，看图选风格，试排并交付成图和可编辑稿。"></a>

## 第一次做活动海报

1. **说清用途。** 发手机、线下打印还是都要？是否必须按 A4 比例？没有硬性要求时，AI 会结合照片和信息量推荐画幅。
2. **把手边的资料发给 AI。** 演出会优先核对 TT、各场 OPEN 与 START、场地名称、参演艺人正式名称和公式照。暂不公布的资料可以只用于核对。遇到不确定的艺名和照片，可以授权支持浏览器操作的 AI 查微博官宣。需要登录时请在自己的浏览器里完成。
3. **看图选方向。** 打开 [KN. 风格导航](https://moodboard.wrdks.live/#guide)，点「平面海报」，给喜欢的样图点爱心。在同一标签页的愿望清单里指定主参考或加备注，选择「提交并生成长图」，下载后发回聊天。已有参考图也可以直接发。
4. **选交付方式。** 首次使用会检查当前可用的制作工具。建议保留一份能改文字、换照片的稿件，另导出发布图。没有设计软件时，也可以用支持生图的 AI 直接做图。

首次安装时，解压后把整个 `starry-graphic-design-public` 文件夹放入用户或项目的 `.agents/skills/`，重新打开工作区，选择 `$starry-graphic-design-public`。更新时请先保留自己改过的文件。

## 完整包里还有什么

平面设计升级至 2.0，两套视频技能沿用 1.9.0，三套都能独立安装。[查看旧版 1.9.0](https://github.com/ikemencollin/starry-graphic-design-skill-public/releases/tag/v1.9.0-public)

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

## 更多提示词

完整包按同样的方法安装需要的技能。示例请下载后在浏览器中打开。

> 用 $starry-graphic-design-public 检查改期稿。保留画板一，只允许画板二的截止日期变化，确认星期也改对了。

> 用 $starry-transition-video-public 按演出顺序列三幕分镜。先试最长团名，标出完整可读的帧区间。

> 用 $starry-album-release-video-public 排一版横屏发行预告。把公告日与上线日分开，留出前导和片尾。

所有新增示例中的组合、演出、招募和发行均为虚构。示例不开放报名。舞台转场附原创配乐和渲染源码，未附字体文件或商业剪辑工程。实际制作请使用获准使用的图片、标识、字体与录音。
