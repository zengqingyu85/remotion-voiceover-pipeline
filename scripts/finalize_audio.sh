#!/usr/bin/env bash
# 阶段5：两遍 loudnorm 到 -16 LUFS / TP -1.5dB + 响度复测 + 削波/静音检查
# 用法: bash finalize_audio.sh <render-raw.mp4> <final.mp4>
# 前置: Remotion 渲染 npx remotion render src/index.ts Main out/qa/render-raw.mp4 --crf=18 --image-format=png
set -e
RAW="$1"; FINAL="$2"
[ -z "$RAW" ] || [ -z "$FINAL" ] && { echo "usage: finalize_audio.sh <raw.mp4> <final.mp4>"; exit 1; }

# 第一遍：测量
ffmpeg -hide_banner -i "$RAW" -af loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json -f null - 2> pass1.log
M=$(python - "$PWD/pass1.log" << 'EOF'
import re, sys, json
log = open(sys.argv[1], encoding='utf-8', errors='replace').read()
m = re.search(r'\{[^{}]*input_i[^{}]*\}', log, re.S)
d = json.loads(m.group(0))
print(f"measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}")
EOF
)
echo "pass1: $M"

# 第二遍：线性归一（视频流直拷不重编码）
ffmpeg -hide_banner -y -i "$RAW" -c:v copy \
  -af "loudnorm=I=-16:TP=-1.5:LRA=11:${M}:linear=true" \
  -ar 48000 -c:a aac -b:a 192k "$FINAL" 2> pass2.log

# 复测
echo "== verify loudness =="
ffmpeg -hide_banner -i "$FINAL" -af loudnorm=I=-16:TP=-1.5:print_format=json -f null - 2>&1 | grep -E '"input_i"|"input_tp"'
echo "== clipping =="
ffmpeg -hide_banner -i "$FINAL" -af astats=metadata=1 -f null - 2>&1 | grep -E "Peak level" | head -2
echo "== abnormal silence (>1.5s @ -45dB) =="
ffmpeg -hide_banner -i "$FINAL" -af silencedetect=n=-45dB:d=1.5 -f null - 2>&1 | grep silence || echo "NO_ABNORMAL_SILENCE"
rm -f pass1.log pass2.log
echo "DONE: $FINAL"