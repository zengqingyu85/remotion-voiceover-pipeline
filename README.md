# Remotion Voiceover Pipeline

把一篇口播文案做成带配音、动态画面、高亮字幕、配乐的成片——五阶段可复用流水线，沉淀自两条完整交付的竖版短视频（小红书编辑风 76.6s + 抖音黑色科技风 66.3s，均 3:4 / 1080×1350 / 30fps）。

可作为 WorkBuddy / Claude 类 Agent 的 Skill 使用（`SKILL.md` 为入口），也可当作独立的视频制作方法论 + 脚本工具箱。

## 五阶段流水线

```
文案素材 ──► ① 脚本分镜 ──► ② TTS配音+实测时间轴 ──► ③ Remotion动态画面+封面
                                                          │
              成片+QA报告+发布文案 ◄── ⑤ 渲染质检 ◄── ④ ASR字级字幕强制对齐
```

每阶段有明确产出与验收，阶段之间停下等人工确认（Agent 模式下为硬闸门）。

## 核心设计

- **实测时间轴驱动一切**：时长以 ffprobe 实测为准（绝不按字数估算），`timeline.json` 是全工程唯一事实源——画面窗口、字幕时间、BGM 卡点全部由它派生。
- **字幕强制对齐（无专用服务）**：TTS 干净人声 → ASR 字级时间戳 → 原文案逐字映射。字幕显示规范写法（英文专名/阿拉伯数字），时间贴合真实发音。读法变体（「两千五」↔2500、「千问3」↔Qwen3）通过映射表处理。
- **事实红线**：价格/参数只能来自用户素材，缺失数据不编造（无首发价不出降幅、无数字只画趋势）。
- **零版权风险配乐**：numpy/scipy 纯代码合成 BGM（鼓组+pluck+pad），画面事件卡点音效，口播 0.25s 平滑斜坡闪避。
- **质检闭环**：抓帧 → contact sheet 拼图 → 视觉目检 → 修复 → 复查；两遍 loudnorm 到 -16 LUFS / TP -1.5dB；封面 390px 缩略图检查。

## 目录

```
SKILL.md                       # Agent 技能入口（触发条件+硬性规则+快速路径）
scripts/
  tts_synthesize.py            # 百炼 TTS 合成（DASHSCOPE_API_KEY 环境变量鉴权）
  make_timeline.py             # ffprobe 实测 → timeline.json
  asr_dump.py                  # 批量 ASR 字级时间戳（断点续跑）
  build_captions.py            # 字幕对齐引擎 → SRT + captions.json + 对齐报告
  caption_lines_example.py     # 字幕配置示例（显示/读法/高亮三元组+变体表）
  contact_sheet.py             # 关键帧/成片抽帧拼图目检
  finalize_audio.sh            # 两遍 loudnorm + 响度/削波/静音复测
  synth_bgm_example.py         # 110BPM 暗黑电子 BGM 完整参考实现
assets/remotion-template/      # Remotion 4.0.547 + React 19 工程骨架
references/
  pipeline-stages.md           # 各阶段详细命令与验收清单
  caption-alignment.md         # 对齐原理与变体处理
  lessons-learned.md           # 37 条实战踩坑与修复方案
```

## 依赖

- Node.js ≥ 18，Remotion 4.0.547（模板已锁版本）
- Python ≥ 3.9：numpy / scipy / Pillow
- ffmpeg / ffprobe（PATH 中可用）
- 阿里百炼 API Key（`DASHSCOPE_API_KEY` 环境变量，Token Plan）：TTS 用 qwen-audio-3.0-tts-plus，ASR 用 qwen-audio-3.0-asr-flash。也可替换为其它 TTS/ASR 服务，只要 ASR 能输出词级时间戳
- 中文字体 woff2 自备（**模板不含字体**：请使用可商用字体如思源黑体/霞鹜文楷，放 `public/fonts/` 并对应修改 `src/fonts.ts`）

## 快速开始

```bash
# 1. 建工程
cp -r assets/remotion-template my-video && cd my-video && npm install
mkdir -p public/voice public/fonts public/audio scripts

# 2. 逐场景配音（先试听确认音色与读法）
export DASHSCOPE_API_KEY=sk-sp-xxxx
python ../scripts/tts_synthesize.py --text "口播词" --rate 1.08 -o public/voice/scene-01.mp3

# 3. 实测时间轴
python ../scripts/make_timeline.py --project . --gap-before S04=0.4

# 4. 写场景组件（src/scenes/）与 BGM，Studio 预览
npm run studio

# 5. 字幕对齐
python ../scripts/asr_dump.py --project .
# 参照 caption_lines_example.py 写 scripts/caption_lines.py
python ../scripts/build_captions.py --project .

# 6. 渲染 + 音频归一 + 质检
npm run render
bash ../scripts/finalize_audio.sh out/qa/render-raw.mp4 out/final.mp4
python ../scripts/contact_sheet.py --video out/final.mp4 --times 3,12,20,30 --out out/qa/check.jpg
```

## 合规提醒

- 复刻音色必须取得本人授权；发布简介带 AI 配音/AI 画面声明
- API Key 只从环境变量读取，禁止提交进仓库
- 商业字体（微软雅黑等）不可随仓库分发

## License

MIT