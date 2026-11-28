import tl from './timeline.json';

export const FPS = tl.canvas.fps;
export const WIDTH = tl.canvas.width;
export const HEIGHT = tl.canvas.height;
export const TOTAL_FRAMES = tl.durationFrames;

// 主题色按项目风格改（下例为深色科技风；浅色编辑风换成纸底+墨字+品牌色）
export const COLORS = {
  bg: '#0D0F14',
  panel: '#1A1E26',
  panelEdge: '#2A303C',
  ink: '#F2F4F8',
  inkSoft: '#8B93A3',
  cyan: '#28E0C8',
  drop: '#2BD97C',
  rise: '#FF4D5E',
  gold: '#F5C542',
};

export type Scene = {
  id: string;
  audio: string;
  start: number;
  end: number;
  duration: number;
  gapBefore: number;
};

export const SCENES: Scene[] = tl.scenes as Scene[];

// 场景窗口：画面从前间隙就开始（转场提前入场），音频在 start 才响。
// voiceDelay 供 Composition 中 Audio Sequence 使用。
export const sceneWindow = (i: number) => {
  const s = SCENES[i];
  const from = Math.round((s.start - s.gapBefore) * FPS);
  const to =
    i < SCENES.length - 1
      ? Math.round(SCENES[i + 1].start * FPS) - Math.round(SCENES[i + 1].gapBefore * FPS)
      : TOTAL_FRAMES;
  return {from, durationInFrames: to - from, voiceDelay: Math.round(s.gapBefore * FPS)};
};