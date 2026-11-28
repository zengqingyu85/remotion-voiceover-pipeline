# -*- coding: utf-8 -*-
"""阶段2：ffprobe 实测每段配音时长 → 生成 src/timeline.json（时间轴唯一事实源）。
用法: python make_timeline.py --project <工程目录> [--gap 0.3] [--tail 0.5] [--fps 30] [--width 1080] [--height 1350]
约定: 配音文件为 public/voice/scene-01.mp3 ... scene-NN.mp3（按序号即场景顺序）。
特殊间隙: --gap-before S04=0.4 可给指定场景设置不同的段前间隙（可多次传入）。
原则: 时长绝不按字数估算，一律 ffprobe 实测。
"""
import argparse, json, os, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument('--project', required=True)
ap.add_argument('--gap', type=float, default=0.3)
ap.add_argument('--tail', type=float, default=0.5)
ap.add_argument('--fps', type=int, default=30)
ap.add_argument('--width', type=int, default=1080)
ap.add_argument('--height', type=int, default=1350)
ap.add_argument('--gap-before', action='append', default=[], help='如 S04=0.4')
ap.add_argument('--name', default='voiceover-video')
args = ap.parse_args()

root = os.path.abspath(args.project)
vdir = os.path.join(root, 'public', 'voice')
files = sorted(f for f in os.listdir(vdir) if f.startswith('scene-') and f.endswith('.mp3'))
if not files:
    print('ERROR: public/voice/ 下没有 scene-XX.mp3', file=sys.stderr); sys.exit(1)

special = {}
for kv in args.gap_before:
    k, v = kv.split('='); special[k] = float(v)

def probe_sec(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                          '-of', 'csv=p=0', path], capture_output=True, text=True)
    return round(float(out.stdout.strip()), 3)

scenes, cursor, manifest = [], 0.0, []
for i, f in enumerate(files):
    sid = f'S{i+1:02d}'
    dur = probe_sec(os.path.join(vdir, f))
    gap = 0.0 if i == 0 else special.get(sid, args.gap)
    start = round(cursor + gap, 3)
    end = round(start + dur, 3)
    scenes.append({'id': sid, 'audio': f'voice/{f}', 'start': start, 'end': end,
                   'duration': dur, 'gapBefore': gap})
    manifest.append({'id': sid, 'file': f'voice/{f}', 'duration_sec': dur,
                     'size_bytes': os.path.getsize(os.path.join(vdir, f))})
    cursor = end

total = round(cursor + args.tail, 3)
tl = {'project': args.name,
      'canvas': {'width': args.width, 'height': args.height, 'fps': args.fps},
      'durationSec': total, 'durationFrames': round(total * args.fps),
      'tailPadSec': args.tail, 'scenes': scenes}
os.makedirs(os.path.join(root, 'src'), exist_ok=True)
os.makedirs(os.path.join(root, 'out', 'qa'), exist_ok=True)
json.dump(tl, open(os.path.join(root, 'src', 'timeline.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
json.dump({'scenes': manifest, 'total_voice_sec': round(sum(m['duration_sec'] for m in manifest), 3),
           'total_timeline_sec': total},
          open(os.path.join(root, 'out', 'qa', 'voice-manifest.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
print(f'timeline: {len(scenes)} scenes, voice={cursor}s, total={total}s = {tl["durationFrames"]} frames @{args.fps}fps')
for s in scenes:
    print(f"  {s['id']} {s['start']:7.3f} - {s['end']:7.3f} ({s['duration']}s, gap {s['gapBefore']})")