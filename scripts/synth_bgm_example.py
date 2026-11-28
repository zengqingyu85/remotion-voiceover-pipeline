# BGM：66.255s 暗黑电子脉冲，110BPM，A小调
# 叙事：S01钩子低频心跳→S02/S03讲解稳鼓→S04转折升能量→S05报价段鼓点最强+cash音效
# →S06延续→S07收鼓换暖pad→S08轻快收尾淡出。高频克制低通11kHz，峰值-14dBFS。
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 24000
TOTAL = 66.255
N = int(SR * TOTAL)
rng = np.random.default_rng(11)
BPM = 110
BEAT = 60 / BPM
mix = np.zeros(N)

def add(sig, at, gain=1.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    j = min(N, i + len(sig))
    mix[i:j] += sig[: j - i] * gain

def lowpass(x, fc):
    return sosfilt(butter(4, fc / (SR / 2), btype='low', output='sos'), x)

def kick():
    n = int(0.22 * SR); tt = np.arange(n) / SR
    f = 120 * np.exp(-tt * 24) + 40
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 15)

def hat():
    n = int(0.045 * SR)
    return lowpass(rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 95), 7500)

def snare():
    n = int(0.12 * SR); tt = np.arange(n) / SR
    return lowpass(rng.standard_normal(n) * np.exp(-tt * 26), 4200) * 0.7 + np.sin(2*np.pi*200*tt)*np.exp(-tt*30)*0.35

def pluck(freq, dur=0.5, bright=1.0):
    n = int(dur * SR); tt = np.arange(n) / SR
    x = np.sin(2*np.pi*freq*tt) + 0.4*bright*np.sin(2*np.pi*freq*2*tt) + 0.16*bright*np.sin(2*np.pi*freq*3*tt)
    e = np.exp(-tt * 5.5)
    na = int(0.003*SR); e[:na] *= np.linspace(0,1,na)
    return x * e

def pad(freqs, dur):
    n = int(dur * SR); tt = np.arange(n) / SR
    x = sum(np.sin(2*np.pi*f*tt + rng.uniform(0,6)) for f in freqs) / len(freqs)
    e = np.ones(n); na=int(0.4*SR); nd=int(0.6*SR)
    e[:na]=np.linspace(0,1,na); e[-nd:]=np.linspace(1,0,nd)
    return lowpass(x*e, 2200)

def cash():
    # 价格落定：双音金属感
    n = int(0.3*SR); tt = np.arange(n)/SR
    x = np.sin(2*np.pi*1568*tt)*0.5 + np.sin(2*np.pi*2093*tt)*0.4
    return x * np.exp(-tt*14)

def boom():
    n = int(0.3*SR); tt = np.arange(n)/SR
    return lowpass(np.sin(2*np.pi*(75*np.exp(-tt*15)+36)*tt)*np.exp(-tt*10), 320)

A3, C4, D4, E4, G4 = 220.0, 261.63, 293.66, 329.63, 392.0
A4, C5, E5, G5 = 440.0, 523.25, 659.25, 784.0

# 鼓组分区
bt = 0.0; bi = 0
while bt < TOTAL - 0.3:
    hook = bt < 8.0            # S01 心跳稀疏
    turn = 26.5 <= bt < 34.9   # S04 升能量
    price = 34.9 <= bt < 47.4  # S05 最强
    calm = bt >= 52.6          # S07/S08 收鼓
    if not calm:
        if hook:
            if bi % 2 == 0: add(kick(), bt, 0.42)
        else:
            g = 0.55 if price else (0.5 if turn else 0.42)
            if bi % 2 == 0: add(kick(), bt, g)
            if bi % 4 == 2: add(snare(), bt, 0.34 if price else 0.26)
            add(hat(), bt + BEAT/2, 0.11 if price else 0.07)
            if price: add(hat(), bt + BEAT/4, 0.05)
    bt += BEAT; bi += 1

# 和声 pad Am - F - C - G
chords = [[A3, C4, E4], [174.61, 220.0, C4], [C4, E4, G4], [196.0, 246.94, D4]]
ct = 0.0; ci = 0
while ct < TOTAL - 1:
    add(pad(chords[ci % 4], BEAT*4), ct, 0.15)
    ct += BEAT*4; ci += 1

# S01 钩子动机
for k, f in enumerate([A4, C5, E5]):
    add(pluck(f, 0.4), 0.4 + k*0.35, 0.2)
add(boom(), 0.9, 0.45)

# S04 转折 riser + 打勾
n = int(1.2*SR); tt = np.arange(n)/SR
riser = lowpass(rng.standard_normal(n), 3000) * np.linspace(0, 0.18, n)
add(riser, 33.4)
add(pluck(E5, 0.5, 1.4), 34.2, 0.3)

# S05 三卡砸入+价格落定（34.945 / 38.945 / 42.945 卡起点；滚价落定约+1.9s）
for card_at in [34.945, 38.945, 42.945]:
    add(boom(), card_at + 0.1, 0.5)
    add(cash(), card_at + 1.9, 0.28)
# 第三卡加冕
add(pluck(A4*2, 0.8, 1.5), 45.2, 0.26)

# S07 收鼓暖pad + 聚焦
add(pad([A3, C4, E4, A4], 5.0), 52.7, 0.22)
# S08 点亮
add(pluck(C5, 0.4), 63.4, 0.22)
add(pluck(E5, 0.5), 63.9, 0.22)

mix = lowpass(mix, 11000)
mix = mix / np.max(np.abs(mix)) * (10 ** (-14/20))
wavfile.write('public/audio/bgm.wav', SR, (mix*32767).astype(np.int16))
print('bgm.wav', TOTAL, 's peak -14dBFS')
