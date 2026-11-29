---
name: remotion-voiceover-pipeline
description: 口播文案→成片的五阶段可复用流水线（脚本分镜→TTS配音实测时长→Remotion动态画面→ASR字级字幕强制对齐→渲染质检交付），沉淀自五条完整交付的竖版短视频（小红书编辑风+抖音黑色科技风，含 3 分钟长视频）。凡用户要求"把文案做成动画视频/口播视频/带货行情片/知识解说片"、提到"五阶段视频流程/Remotion口播流水线/字幕强制对齐/TTS配音驱动画面"时使用本技能。内含阶段闸门（每阶段停下等确认）、事实红线（价格数字只来自用户素材）、实测时间轴、读法变体字幕映射、透明产品图抠图、代码合成BGM卡点、两遍loudnorm、抓帧目检闭环等实战验证的做法与可直接运行的脚本。
agent_created: true
---

# Remotion 口播视频五阶段流水线

把一篇口播文案做成带配音、动态画面、高亮字幕、配乐的成片。全流程五个阶段，每阶段有明确产出与验收，**阶段之间必须停下向用户汇报并等回复「继续」**，不得自动推进。

## 硬性规则（不可跳过）

1. **开工前确认画幅与风格**：用 AskUserQuestion 一次问齐**正片画幅**（横版 1920×1080 / 竖版 1080×1920 / 4:5 1080×1350）与**封面画幅**（3:4 = 1080×1440，别与 4:5 混）两项 + 视觉风格。禁止自行假设。画幅事后改 = 全部场景重排。
2. **事实红线**：价格、参数、日期等事实只能来自用户提供的素材，绝不编造、绝不"合理推测"补数字。素材里没有首发价就不显示降幅；没有具体数字就只画趋势曲线不出数字。画面加口径小字（如「价格来自博主实测行情，以电商实时价为准」）。
3. **API Key 只从环境变量读取**（如 `DASHSCOPE_API_KEY`），绝不写进代码/配置/仓库。发布到 GitHub 前跑一遍密钥扫描。
4. **配音音色须用户授权**：复刻音色需确认授权；发布简介带 AI 配音/AI 画面声明。
5. **时长以 ffprobe 实测为准**，绝不按字数估算。时间轴（timeline.json）是全工程唯一事实源。
6. **不做静态 PPT 轮播**：每场景必须有真实动效（spring 弹入、数字滚动、曲线生长、粒子、悬浮等）。
7. **每阶段完成即汇报**：完成了什么、产出哪些文件、需要用户确认什么，然后停下。

## 五阶段总览

| 阶段      | 产出                                            | 验收                 |
| ------- | --------------------------------------------- | ------------------ |
| 1 脚本分镜  | scripts/voiceover.md + storyboard.md          | 用户确认文案与分镜          |
| 2 配音时间轴 | public/voice/scene-XX.mp3 + src/timeline.json | 试听确认音色/读法          |
| 3 画面封面  | src/scenes/*.tsx + 封面双尺寸                      | contact sheet 目检通过 |
| 4 字幕对齐  | out/subtitles.srt + src/captions.json         | 全场景精确匹配、无违规        |
| 5 渲染交付  | 成片 mp4 + QA 报告 + 发布文案                         | 响度/目检/事实全项 PASS    |

详细操作手册见 `references/pipeline-stages.md`（各阶段命令与检查清单）、`references/caption-alignment.md`（字幕对齐原理与变体处理）、`references/lessons-learned.md`（实战踩坑清单）。

## 快速执行路径

### 阶段1：脚本与分镜

把用户文案拆成 6–9 个场景（钩子→逻辑→证据→转折→结论→CTA），写 `scripts/voiceover.md`（含事实口径备注、读法处理、情绪标注重读点）和 `scripts/storyboard.md`（每场景：口播词/画面元素/动效/字幕/素材/音效）。目标 60–90 秒。**停下等确认。**

### 阶段2：配音与时间轴

1. 先出 1 段试听（重点段，如价格段）给用户确认音色与专名/数字读法；英文专名读音逐个验证（如 Qwen3 读「千问3」——TTS 文本写中文读法，屏幕显示英文原名，阶段4做映射）。
2. 用 `scripts/tts_synthesize.py`（百炼 qwen-audio-3.0-tts-plus；WorkBuddy 环境也可用本机 bailian-tts 技能），授权音色 + `--rate 1.08` + `--instruction` 控情绪，逐场景合成 `public/voice/scene-XX.mp3`。
3. 跑 `python scripts/make_timeline.py --project <工程目录> [--gap-before S04=0.4]` 实测生成 timeline.json（段间 0.3s、转折段前 0.4s、尾部 0.5s）。
4. 拼全片试听交用户。**停下等确认。**

### 阶段3：Remotion 画面与封面

1. 复制 `assets/remotion-template/` 为工程骨架（package.json/tsconfig/remotion.config/src 基础件），`npm install` 或复用同版本 node_modules。字体 woff2 放 public/fonts（版权注意，见 lessons-learned）。
2. 产品图必须**独立抠图、透明底、无水印**（buddy-image-processing matting；带复杂背景的图抠不净就换白底产品图重抠；**不要用 enhance，会破坏透明通道**；放大用 PIL LANCZOS）。
3. 每场景一个组件，动效按实测时长排；关键内容进安全区（3:4 参考：左右 80 / 顶 120 / 底 240，字幕 bottom 245）；长词/标签加 `whiteSpace:'nowrap', flexShrink:0` 防折行。
4. BGM 用 numpy/scipy 纯代码合成（参考 `scripts/synth_bgm_example.py`：鼓组+pluck+pad，低通 11kHz，峰值 -14dBFS，重点画面卡点音效），Composition 挂 0.25s 平滑斜坡闪避（口播 0.16 / 间隙 0.3）。
5. `npx remotion still` 抓关键帧 → `python scripts/contact_sheet.py --frames ... --out ...` 拼图 → 视觉工具逐帧目检 → 修复 → 复查。**目检硬标准「三态」（lessons 64–67）**：①无重叠；②相邻元素间距 ≥40px（紧贴也算问题）；③装饰 SVG 线不穿任何文字（弧线从元素下方绕）。头部/内容区必须**裁切放大**目检，全帧缩略看不出小字重叠与紧贴。收到用户一处排版反馈时，主动全工程扫描同类问题一次修完。
6. Studio 起预览用后台任务托管（`run_in_background`，日志落盘；**不要接管道 head、不要 `&` 起进程**——随 shell 退出被杀）。**停下等确认。**

### 阶段4：字幕强制对齐

1. `python scripts/asr_dump.py --project <目录>` 对每段配音跑 ASR 字级时间戳。
2. 写工程 `scripts/caption_lines.py`（格式见 `scripts/caption_lines_example.py`）：显示文本/读法文本/高亮词三元组 + DIGIT_VARIANTS（两千五↔2500）+ EXTRA_NORM（千问3↔Qwen3）。
3. `python scripts/build_captions.py --project <目录>` → SRT + captions.json + alignment-report.json。要求全场景 exact_match；违规则修 caption_lines（碎句合并、变体补映射）重跑。注意：captions.json 顶层是 `{version, source, captions}` dict，修复脚本要结构感知并 print 实际存储值验证写入（lessons 54）；DIGIT_VARIANTS 按本项目 ASR 实际写法定整词粒度，不跨项目照抄（lessons 50/57）；EXTRA_NORM 只作用显示侧，方向反写（lessons 56）。
4. 后处理与终检：同场景零间隙中点 ±0.02 修出 0.04s 并同步 SRT（lessons 52）；单条 cps 超限优先借后条停顿（lessons 55）；**全部后处理跑完后**再跑全量终检（cps≤9 / vis≤20 / dur≥0.8 / gap≥0.04 / SRT 与 json 逐条一致），终检直接读文件不信脚本返回值。
5. CaptionTrack 用模板版（captions.json 全局时间驱动 + renderTokens 关键词着色）。抓帧目检字幕不重叠不折行。**停下等确认。**

### 阶段5：渲染质检交付

1. `npx remotion render src/index.ts Main out/qa/render-raw.mp4 --crf=18 --image-format=jpeg --jpeg-quality=92`（后台跑，比 png 快约一半；追求极致静帧才用 png）。
2. `bash scripts/finalize_audio.sh out/qa/render-raw.mp4 out/成片.mp4` 两遍 loudnorm 到 -16 LUFS / TP -1.5dB，自动复测削波与异常静音。**复测 TP 若略超 -1.5（AAC 编码过冲）**：`-c:v copy -af volume=-0.2dB` 补一刀再复测（lessons 61）。
3. `python scripts/contact_sheet.py --video out/成片.mp4 --times ... --out ...` 成片抽帧目检（每场景至少 1 帧 + 重点画面加抽）。
4. 写 qa-report.json（全项检查）+ titles-and-description.md（3 备选标题 + 简介含事实口径与 AI 声明 + 10 标签）。
5. present_files 交付成片/封面/文案/SRT/QA 报告。

## 可复用资源清单

- `scripts/make_timeline.py` — ffprobe 实测 → timeline.json（已在交付项目回归验证）
- `scripts/asr_dump.py` — 批量 ASR 字级时间戳（断点续跑，--project 参数化）
- `scripts/build_captions.py` + `caption_lines_example.py` — 字幕对齐通用引擎（已回归验证：22 条 8/8 匹配）
- `scripts/contact_sheet.py` — 关键帧/成片抽帧拼图目检
- `scripts/finalize_audio.sh` — 两遍 loudnorm + 复测一条龙
- `scripts/synth_bgm_example.py` — 110BPM 暗黑电子 BGM 完整参考实现（改 BPM/调式/时长即换风格）
- `assets/remotion-template/` — Remotion 4.0.547 + React 19 工程骨架（timeline.ts 场景窗口 / Composition BGM 闪避 / CaptionTrack 高亮字幕轨 / fonts 延迟加载）
- `references/pipeline-stages.md` — 各阶段详细命令、目录结构、验收清单
- `references/caption-alignment.md` — 对齐原理、变体映射规则、约束指标
- `references/lessons-learned.md` — 五条片子全部踩坑与修复方案（68 条，含交付后排版返工「三态」硬标准）
