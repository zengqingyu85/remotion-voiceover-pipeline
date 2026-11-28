# -*- coding: utf-8 -*-
"""质检目检：关键帧 → contact sheet 拼图（供视觉检查）。
用法:
  python contact_sheet.py --frames out/qa/frames --out out/qa/check.jpg [--cols 4] [--cell-w 405]
  python contact_sheet.py --video out/final.mp4 --times 3,12,20,30 --out out/qa/final-check.jpg
--video 模式用 ffmpeg 按秒抽帧到临时目录再拼图。
拼完必须用视觉工具逐帧检查：字幕完整性/折行、元素重叠、贴边截断、黑帧花屏。
"""
import argparse, os, subprocess, tempfile
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('--frames', help='已有关键帧目录（png/jpg，按文件名排序）')
ap.add_argument('--video', help='成片路径，配合 --times 抽帧')
ap.add_argument('--times', help='逗号分隔秒数，如 3,12,20')
ap.add_argument('--out', required=True)
ap.add_argument('--cols', type=int, default=4)
ap.add_argument('--cell-w', type=int, default=405)
args = ap.parse_args()

files = []
if args.video:
    assert args.times, '--video 需要 --times'
    tmp = tempfile.mkdtemp(prefix='cs-')
    for t in args.times.split(','):
        dst = os.path.join(tmp, f't{t.strip()}.png')
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', t.strip(),
                        '-i', args.video, '-frames:v', '1', dst], check=True)
        files.append(dst)
else:
    assert args.frames, '需要 --frames 或 --video'
    files = sorted(os.path.join(args.frames, f) for f in os.listdir(args.frames)
                   if f.lower().endswith(('.png', '.jpg', '.jpeg')))

ims = [Image.open(f).convert('RGB') for f in files]
w = args.cell_w
h = round(w * ims[0].height / ims[0].width)
rows = (len(ims) + args.cols - 1) // args.cols
sheet = Image.new('RGB', (w * args.cols, h * rows), (20, 20, 20))
for i, im in enumerate(ims):
    sheet.paste(im.resize((w, h), Image.LANCZOS), ((i % args.cols) * w, (i // args.cols) * h))
os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
sheet.save(args.out, quality=90)
print(f'saved {args.out} ({len(ims)} frames, {args.cols}x{rows})')