import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useVideoConfig, interpolate, useCurrentFrame} from 'remotion';
import {SCENES, sceneWindow, TOTAL_FRAMES, COLORS} from './timeline';
import {CaptionTrack} from './CaptionTrack';
// 每个场景一个组件，放 src/scenes/ 下，按 SCENES 顺序排列：
// import {S01Hook} from './scenes/S01Hook'; ...
const SCENE_COMPONENTS: React.FC[] = [
  // S01Hook, S02..., 按项目补齐
];

// BGM 口播闪避：0.25s 平滑斜坡（勿用硬切换，会有可闻的音量跳变）
// 口播时 0.16、间隙 0.3；首尾淡入淡出
const bgmVolume = (f: number) => {
  const t = f / 30;
  const RAMP = 0.25;
  let duck = 0;
  for (const s of SCENES) {
    const a = s.start - 0.05;
    const b = s.end + 0.05;
    if (t >= a - RAMP && t <= b + RAMP) {
      const up = interpolate(t, [a - RAMP, a], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
      const down = interpolate(t, [b, b + RAMP], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
      duck = Math.max(duck, Math.min(up, down));
    }
  }
  const base = 0.3 - duck * 0.14;
  const fadeIn = interpolate(t, [0, 1.2], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const fadeOut = interpolate(t, [TOTAL_FRAMES / 30 - 2, TOTAL_FRAMES / 30], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  return base * fadeIn * fadeOut;
};

export const Main: React.FC = () => {
  const {durationInFrames} = useVideoConfig();
  const frame = useCurrentFrame();
  const endFade = interpolate(frame, [durationInFrames - 15, durationInFrames], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill style={{backgroundColor: COLORS.bg}}>
      {SCENE_COMPONENTS.map((Comp, i) => {
        const w = sceneWindow(i);
        return (
          <Sequence key={SCENES[i].id} from={w.from} durationInFrames={w.durationInFrames} name={SCENES[i].id}>
            <Comp />
          </Sequence>
        );
      })}
      {SCENES.map((s) => {
        const w = sceneWindow(SCENES.indexOf(s));
        return (
          <Sequence key={`v-${s.id}`} from={w.from + w.voiceDelay} durationInFrames={Math.round(s.duration * 30) + 2} name={`voice-${s.id}`}>
            <Audio src={staticFile(s.audio)} />
          </Sequence>
        );
      })}
      <Audio src={staticFile('audio/bgm.wav')} volume={bgmVolume} />
      <CaptionTrack />
      <AbsoluteFill style={{backgroundColor: COLORS.bg, opacity: endFade, pointerEvents: 'none'}} />
    </AbsoluteFill>
  );
};