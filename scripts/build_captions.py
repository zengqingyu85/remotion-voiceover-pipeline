# -*- coding: utf-8 -*-
"""阶段4：ASR字级时间戳 → 原文案映射 → SRT + captions.json + alignment-report.json

前置：先跑 asr_dump.py 得到 out/qa/asr/scene-XX.json（含 words 字级时间戳）。
配置：在工程 scripts/caption_lines.py 定义 SCENE_LINES 与 DIGIT_VARIANTS（见 references/caption-alignment.md）。
用法：python build_captions.py --project <工程目录>

核心原则：
- 字幕文本 = 原文案（显示英文专名/阿拉伯数字），时间 = ASR 实测；
- 读法变体（口播中文数字↔显示阿拉伯数字、中文读音↔英文专名）通过 DIGIT_VARIANTS / norm 映射；
- TTS 尾缀笑声等非文案内容：ASR 尾部多出的字符截断不进字幕；
- 约束：视觉字宽≤20（英文字符按0.5折算）、语速≤9、时间单调无重叠、条间≥0.04s；
- 单条时长<0.8s 视为过碎，应并入相邻句（在 caption_lines.py 里合并后重跑）。
"""
import argparse, importlib.util, json, os, re, sys

ap = argparse.ArgumentParser()
ap.add_argument('--project', required=True)
ap.add_argument('--max-cps', type=float, default=9.0)
ap.add_argument('--max-vis', type=float, default=20.0)
args = ap.parse_args()

ROOT = os.path.abspath(args.project)
os.chdir(ROOT)
spec = importlib.util.spec_from_file_location('caption_lines', os.path.join(ROOT, 'scripts', 'caption_lines.py'))
cfg = importlib.util.module_from_spec(spec); spec.loader.exec_module(cfg)
SCENE_LINES = cfg.SCENE_LINES
DIGIT_VARIANTS = getattr(cfg, 'DIGIT_VARIANTS', [])
EXTRA_NORM = getattr(cfg, 'EXTRA_NORM', [])  # [(口播写法, 显示写法)] 如 ('千问3','qwen3')

tl = json.load(open('src/timeline.json', encoding='utf-8'))
PUNCT = set('，。、：；？！「」“”‘’"-· ')

def norm(s):
    s = re.sub(r'[\s，。、：；？！「」“”‘’"\-·]', '', s).lower()
    for spoken, shown in EXTRA_NORM:
        s = s.replace(spoken.lower(), shown.lower())
    return s

def find_sents(o):
    if isinstance(o, dict):
        if 'sentence' in o: return o['sentence']
        for v in o.values():
            r = find_sents(v)
            if r is not None: return r
    if isinstance(o, list):
        for v in o:
            r = find_sents(v)
            if r is not None: return r
    return None

def char_timeline(words):
    """ASR词 → 字符级时间轴，词内按字符数均分"""
    out = []
    for w in words:
        txt = w['text'].strip()
        if not txt: continue
        b, e = w['begin_time'], w['end_time']
        n = len(txt)
        for k, ch in enumerate(txt):
            out.append((ch.lower(), b + (e - b) * k / n, b + (e - b) * (k + 1) / n))
    return out

report = {'method': 'qwen-audio-3.0-asr-flash 字级时间戳 + 原文案映射（词级强制对齐等效方案）',
          'note': '读法变体按 DIGIT_VARIANTS/EXTRA_NORM 映射；TTS非文案尾缀截断；约束 cps<=9 / vis<=20',
          'scenes': []}
all_captions, srt_entries = [], []

for scene in tl['scenes']:
    sid = scene['id']; num = sid[1:]
    raw = json.load(open(f'out/qa/asr/scene-{num}.json', encoding='utf-8'))
    sents = find_sents(raw)
    if isinstance(sents, dict): sents = [sents]
    words = [w for s in sents for w in s.get('words', [])]
    ctl = [(c, b, e) for c, b, e in char_timeline(words) if c not in PUNCT and c.strip()]
    asr_norm = ''.join(c for c, _, _ in ctl)

    lines = SCENE_LINES[sid]
    read_parts = []
    for _, read, _ in lines:
        rn = norm(read)
        for disp, spoken in DIGIT_VARIANTS:
            rn = rn.replace(spoken.lower(), disp.lower())
        read_parts.append(rn)
    read_norm = ''.join(read_parts)

    trailing = ''
    if asr_norm.startswith(read_norm):
        trailing = asr_norm[len(read_norm):]
        ctl = ctl[:len(read_norm)]
        asr_norm = read_norm
    match = (asr_norm == read_norm)
    scene_rep = {'id': sid, 'asr_chars': len(asr_norm), 'script_chars': len(read_norm),
                 'exact_match': match, 'trimmed_tail': trailing, 'lines': []}

    def time_at(idx):
        if match:
            return ctl[idx][1], ctl[idx][2]
        r = idx / max(1, len(read_norm) - 1)
        j = min(len(ctl) - 1, int(r * (len(ctl) - 1)))
        return ctl[j][1], ctl[j][2]

    pos = 0
    for (display, _, hls), rn in zip(lines, read_parts):
        b_ms, _ = time_at(pos)
        _, e_ms = time_at(pos + len(rn) - 1)
        start = round(scene['start'] + b_ms / 1000, 3)
        end = round(scene['start'] + e_ms / 1000, 3)
        pos += len(rn)
        disp_clean = display.strip('，。、：； ')
        vis = sum(0.5 if ord(c) < 128 else 1.0 for c in re.sub(r'\s', '', disp_clean))
        dur = end - start
        cps = round(vis / dur, 2) if dur > 0 else 0
        cap = {'scene': sid, 'text': display.rstrip('，。'), 'from': start, 'to': end,
               'tokens': [{'text': h, 'color': c} for h, c in hls]}
        all_captions.append(cap)
        srt_entries.append((start, end, display.rstrip('，。')))
        scene_rep['lines'].append({'text': display, 'from': start, 'to': end,
                                   'visual_width': round(vis, 1), 'chars_per_sec': cps,
                                   'duration': round(dur, 2),
                                   'too_fast': cps > args.max_cps, 'too_long': vis > args.max_vis,
                                   'too_short': dur < 0.8})
    report['scenes'].append(scene_rep)

for i in range(1, len(srt_entries)):
    ps, pe, pt = srt_entries[i - 1]; cs, ce, ct = srt_entries[i]
    if cs < pe:
        mid = round((cs + pe) / 2, 3)
        srt_entries[i - 1] = (ps, mid - 0.02, pt); srt_entries[i] = (mid + 0.02, ce, ct)
        all_captions[i - 1]['to'] = mid - 0.02; all_captions[i]['from'] = mid + 0.02

def srt_ts(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'

os.makedirs('out', exist_ok=True)
with open('out/subtitles.srt', 'w', encoding='utf-8') as f:
    for i, (s, e, txt) in enumerate(srt_entries, 1):
        f.write(f'{i}\n{srt_ts(s)} --> {srt_ts(e)}\n{txt}\n\n')

json.dump({'version': 1, 'source': 'forced-alignment', 'captions': all_captions},
          open('src/captions.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

report['total_entries'] = len(srt_entries)
report['max_chars_per_sec'] = max(l['chars_per_sec'] for s in report['scenes'] for l in s['lines'])
report['max_visual_width'] = max(l['visual_width'] for s in report['scenes'] for l in s['lines'])
report['violations'] = [f"{s['id']}: {l['text']}" for s in report['scenes'] for l in s['lines']
                        if l['too_fast'] or l['too_long'] or l['too_short']]
json.dump(report, open('out/qa/alignment-report.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

n = len(tl['scenes'])
print('entries:', len(srt_entries))
print('exact matches:', sum(1 for s in report['scenes'] if s['exact_match']), f'/ {n}')
print('max cps:', report['max_chars_per_sec'], '| max vis width:', report['max_visual_width'])
print('violations:', report['violations'] or 'none')
for s in report['scenes']:
    if not s['exact_match']:
        print('DIFF', s['id'], 'asr=', s['asr_chars'], 'script=', s['script_chars'])