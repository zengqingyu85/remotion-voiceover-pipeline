# -*- coding: utf-8 -*-
"""阶段4前置：对每段TTS配音跑 qwen-audio-3.0-asr-flash，导出含words字级时间戳的完整JSON。
用法: python asr_dump.py --project <工程目录>
鉴权：环境变量 DASHSCOPE_API_KEY（只从环境读取，绝不写死/入库）。
输入：public/voice/scene-XX.mp3（自动扫描全部）
输出：out/qa/asr/scene-XX.json（原始响应，已存在则跳过=可断点续跑）
"""
import argparse, base64, json, os, sys, urllib.request, urllib.error

ap = argparse.ArgumentParser()
ap.add_argument('--project', required=True)
args = ap.parse_args()
ROOT = os.path.abspath(args.project)
API_URL = "https://token-plan.cn-beijing.maas.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"

key = os.environ.get("DASHSCOPE_API_KEY", "").strip()
if not key:
    print("ERROR: 未设置 DASHSCOPE_API_KEY", file=sys.stderr); sys.exit(1)

outdir = os.path.join(ROOT, "out", "qa", "asr")
os.makedirs(outdir, exist_ok=True)

vdir = os.path.join(ROOT, "public", "voice")
nums = sorted(f[6:8] for f in os.listdir(vdir) if f.startswith('scene-') and f.endswith('.mp3'))
for num in nums:
    src = os.path.join(ROOT, "public", "voice", f"scene-{num}.mp3")
    dst = os.path.join(outdir, f"scene-{num}.json")
    if os.path.exists(dst) and os.path.getsize(dst) > 200:
        print(f"skip scene-{num} (cached)"); continue
    data = base64.b64encode(open(src, "rb").read()).decode("ascii")
    payload = {
        "model": "qwen-audio-3.0-asr-flash",
        "input": {"messages": [{"role": "user", "content": [
            {"input_audio": {"data": f"data:audio/mp3;base64,{data}"}},
            {"text": "请转写这段音频"},
        ]}]},
        "parameters": {"format": "mp3", "language_hints": ["zh", "en"]},
    }
    req = urllib.request.Request(API_URL, data=json.dumps(payload).encode(),
        method="POST", headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=600) as resp:
            result = json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        print(f"scene-{num} HTTP {e.code}: {e.read().decode(errors='replace')[:400]}", file=sys.stderr); sys.exit(1)
    if not result.get("text"):
        print(f"scene-{num} 识别失败: {json.dumps(result, ensure_ascii=False)[:400]}", file=sys.stderr); sys.exit(1)
    json.dump(result, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"scene-{num} OK: {result['text'][:60]}")
print("ALL DONE")