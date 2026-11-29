# 五阶段详细操作手册

## 工程目录结构（约定，所有脚本按此寻址）

```
<项目目录>/
├── package.json / tsconfig.json / remotion.config.ts   ← 从 assets/remotion-template 复制
├── scripts/
│   ├── voiceover.md          # 阶段1 口播脚本（含事实口径备注）
│   ├── storyboard.md         # 阶段1 分镜表
│   ├── caption_lines.py      # 阶段4 字幕配置（每项目手写）
│   └── synth_bgm.py          # 阶段3 BGM合成（参考 skill 的 example 改写）
├── public/
│   ├── voice/scene-01.mp3 …  # 阶段2 逐场景配音
│   ├── audio/bgm.wav         # 阶段3 合成BGM
│   ├── fonts/*.woff2         # 中文字体（注意版权，见 lessons-learned）
│   └── img/cutout/*.png      # 透明底产品图（RGBA）
├── src/
│   ├── index.ts / Root.tsx / fonts.ts / timeline.ts / CaptionTrack.tsx / Composition.tsx
│   ├── timeline.json         # 阶段2 make_timeline.py 生成（唯一事实源）
│   ├── captions.json         # 阶段4 build_captions.py 生成
│   └── scenes/S01….tsx       # 阶段3 每场景一个组件
└── out/
    ├── 成片.mp4 / cover-1080x1350.png / cover-2160x2700.png / subtitles.srt
    └── qa/                   # asr/ 渲染日志 目检拼图 qa-report.json 发布文案
```

Root.tsx 注册三个 composition：`Main`（成片）、`Cover`（1x 封面）、`Cover2x`（同组件 scale(2)，宽高×2 输出矢量无损放大版）。

## 阶段1：脚本与分镜

voiceover.md 必含：
- 头部元信息：画幅（用户确认时间）、目标时长、音色、素材来源路径
- **事实口径备注**：逐条列出素材中的价格/数字及其出处；标注哪些信息缺失（如"9800X3D 无首发价→不显示降幅"、"Intel 无数字→不编造"）
- 每场景口播词 + 预计时长（仅预估，最终以实测为准）
- 配音处理备注：段间隙、逐场景情绪 instruction、重读点

storyboard.md 每场景一行：口播词 | 画面元素 | 动效 | 字幕文案 | 素材 | 转场 | 音效。

场景结构模板（6–9 场景，60–90s）：钩子（3–8s）→ 背景逻辑 → 对比/证据 → 转折 → 核心证据（最长段，价格卡/数据卡）→ 补充证据 → 结论 → CTA。CTA 若原文案没有，新增时注明"不含事实主张，交用户确认"。

## 阶段2：配音与时间轴

```bash
# 试听（先1段，重点段优先）；DASHSCOPE_API_KEY 从环境变量读取
python <skill>/scripts/tts_synthesize.py \
  --text "<场景口播词>" --voice <授权音色id> --rate 1.08 \
  --instruction "兄弟聊天式，带感叹，价格数字重读" -o out/qa/audition.mp3

# 全量：逐场景合成到 public/voice/scene-XX.mp3（文件名序号=场景顺序）

# 实测时间轴
python <skill>/scripts/make_timeline.py --project . --gap 0.3 --tail 0.5 \
  --gap-before S04=0.4 --width 1080 --height 1350 --fps 30 --name my-video

# 拼全片试听（按 timeline 间隙拼接）
ffmpeg -i scene-01.mp3 -i scene-02.mp3 ... -filter_complex \
  "[0][1]...concat=n=N:v=0:a=1" out/qa/全片配音试听.mp3
```

读法验证要点：
- 英文专名逐个试听；中文读法（千问3）写进 TTS 文本，屏幕显示英文原名 → 阶段4 EXTRA_NORM 映射
- 大数字 TTS 可能念「两千五」而非「二五零零」→ 阶段4 DIGIT_VARIANTS 映射
- 型号数字（9700X）通常逐位念，ASR 也输出阿拉伯数字，无需变体
- TTS 可能自带尾缀笑声/语气词 → 保留音频，阶段4截断不进字幕

试听文件命名带项目名（如「试听-价格段.mp3」），避免多项目同名文件混淆。

## 阶段3：画面与封面

```bash
cp -r <skill>/assets/remotion-template/* <项目目录>/
npm install   # 或直接复制同版本(4.0.547) node_modules 省时间
npx remotion studio src/index.ts --port 3011 > out/qa/studio.log 2>&1 &
```

抠图（buddy-image-processing skill，需 connect_cloud_service 拿 clientTempToken）：
- matting 输出 RGBA 透明底；输入 >4MB 先转 jpg quality 92
- 抠完检查透明像素占比（应 >30%，只有 3–5% 说明失败）
- 复杂背景（主板上的内存条）抠不净 → 换白底官方产品图重抠，不要硬修
- **禁用 enhance 后处理**（会把透明通道填实）；小图放大用 PIL LANCZOS
- 拼抠图检查图目检 + 水印检查（素材原图水印先裁掉再抠）

排版红线：
- 安全区（3:4 / 1080×1350 实测）：左右 80、顶 120、底 240；字幕 bottom 245；右侧 x>920 留给平台互动列
- 口径小字放顶部右侧（top ~172），不要放底部（会压字幕）
- 中文标签/动词一律 `whiteSpace:'nowrap', flexShrink:0`
- 内容多的场景用固定 paddingTop 布局，不用居中自适应（防标题与卡片重叠）
- 涨跌配色先问语义：股市涨红跌绿；电商行情降价绿（好事）涨价红。向用户说明选择

目检闭环（每轮修改后必须复查）：
```bash
npx remotion still src/index.ts Main out/qa/frames/f380.png --frame=380
python <skill>/scripts/contact_sheet.py --frames out/qa/frames --out out/qa/check.jpg
# 用视觉工具看图：字幕/重叠/折行/贴边/黑帧，发现问题→修→重抓→再看
```

排版目检「三态」硬标准（lessons 64–67，项目五三连截图返工沉淀）：
1. **无重叠**：任何元素不得互压。卡片底边按实际渲染高度核算（top + padding×2 + 各行行高 + margin 累加），不能只看 top。
2. **无紧贴**：相邻元素间距 ≥40px，「紧贴不重叠」同样打回。头部（标题→小字→进度点）逐层算占位；用户说「太紧」时整组元素同步平移保持相对间距，别只挪第一个。
3. **线不穿字**：装饰 SVG 弧线/轨迹不得穿过任何文字，一律从元素下方绕行（先算被连接元素的实际占位区间）。

全帧缩略图看不出小字重叠与紧贴 → 头部/内容区必须**裁切放大**目检。收到用户一处排版反馈时，主动全工程扫描同类问题（其它场景 SVG 线/头部占位/间距）一次修完。交付后返工闭环：修→still 目检→**重渲染全片**→loudnorm→**从最终成片抽帧验证修复已进片**。

封面：Cover 组件独立设计（大标题+核心数字+产品图），`remotion still ... Cover` 出 1x；Cover2x 同组件 scale(2) 出 2x。缩到 390px 宽检查手机信息流里大字是否可读。

## 阶段4：字幕对齐

见 `caption-alignment.md`。命令：
```bash
python <skill>/scripts/asr_dump.py --project .
# 写 scripts/caption_lines.py（参考 scripts/caption_lines_example.py）
python <skill>/scripts/build_captions.py --project .
```
验收：exact_match 全场景通过；violations 空；SRT 单调；抓帧看高亮与排版。

## 阶段5：渲染交付

```bash
npx remotion render src/index.ts Main out/qa/render-raw.mp4 --crf=18 --image-format=png &
bash <skill>/scripts/finalize_audio.sh out/qa/render-raw.mp4 "out/成片.mp4"
python <skill>/scripts/contact_sheet.py --video "out/成片.mp4" \
  --times 3,12,20,30,37,41,45,50,55,62 --out out/qa/final-check.jpg --cols 5
```

QA 指标（qa-report.json 全项记录）：
- 视频：分辨率/帧率/时长与 timeline 一致，无黑帧花屏
- 音频：-16±0.5 LUFS，TP≤-1.4dB，无削波，无 >1.5s 异常静音（-45dB 阈值）
- 字幕：条数/匹配率/max cps/max vis/无违规
- 事实：价格溯源用户素材，口径小字在画面
- 封面：双尺寸 + 390px 检查
- 声明：AI 音色授权 + 简介 AI 声明

发布文案（titles-and-description.md）：3 备选标题（钩子式/数字式/反差式各一）+ 简介（正文摘要 + CTA + 事实口径 + AI 声明）+ 10 话题标签 + 发布参数建议。