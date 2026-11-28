# -*- coding: utf-8 -*-
"""阶段2：阿里百炼 TTS 合成单段配音（qwen-audio-3.0-tts-plus，Token Plan HTTP 端点）。
用法:
  python tts_synthesize.py --text "口播词" -o public/voice/scene-01.mp3 \
    [--voice <音色id，复刻音色需本人授权>] [--rate 1.08] [--instruction "情绪指令"]
鉴权: 环境变量 DASHSCOPE_API_KEY（sk-sp- Token Plan key）。绝不把 key 写进代码。
WorkBuddy 用户也可直接用本机 bailian-tts 技能（功能等价，支持更多音色管理）。
"""
import argparse, json, os, sys, urllib.request, urllib.error

TP_URL = "https://token-plan.cn-beijing.maas.aliyuncs.com/api/v1/services/audio/tts/SpeechSynthesizer"

ap = argparse.ArgumentParser()
ap.add_argument('--text', required=True)
ap.add_argument('-o', '--output', required=True)
ap.add_argument('--voice', default=None, help='音色id；缺省用模型默认音色')
ap.add_argument('--rate', type=float, default=1.08)
ap.add_argument('--instruction', default=None, help='情绪/风格指令，如「兄弟聊天式，价格数字重读」')
ap.add_argument('--format', default='mp3', choices=['mp3', 'wav'])
ap.add_argument('--sample-rate', type=int, default=24000)
ap.add_argument('--model', default='qwen-audio-3.0-tts-plus')
args = ap.parse_args()

key = os.environ.get('DASHSCOPE_API_KEY', '').strip()
if not key:
    print('ERROR: 未设置 DASHSCOPE_API_KEY', file=sys.stderr); sys.exit(1)

inp = {'text': args.text, 'format': args.format, 'sample_rate': args.sample_rate}
if args.voice: inp['voice'] = args.voice
if args.instruction: inp['instruction'] = args.instruction
if args.rate != 1.0: inp['rate'] = args.rate
payload = {'model': args.model, 'input': inp}
req = urllib.request.Request(TP_URL, data=json.dumps(payload).encode('utf-8'), method='POST',
    headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {key}'})
try:
    with urllib.request.urlopen(req, timeout=300) as resp:
        result = json.loads(resp.read().decode('utf-8'))
except urllib.error.HTTPError as e:
    print(f'HTTP {e.code}: {e.read().decode(errors="replace")[:400]}', file=sys.stderr); sys.exit(1)

try:
    url = result['output']['audio']['url']
except (KeyError, TypeError):
    print(f'合成失败: {json.dumps(result, ensure_ascii=False)[:800]}', file=sys.stderr); sys.exit(1)

os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
with urllib.request.urlopen(url, timeout=120) as resp:
    data = resp.read()
open(args.output, 'wb').write(data)
print(f'OK: {args.output} ({len(data)} bytes)')