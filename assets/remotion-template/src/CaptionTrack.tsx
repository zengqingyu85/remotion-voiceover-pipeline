import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {COLORS} from './timeline';
import {FONT} from './fonts';
import captionsData from './captions.json';

type Token = {text: string; color: string};
type Cap = {scene: string; text: string; from: number; to: number; tokens: Token[]};
const CAPTIONS = (captionsData as {captions: Cap[]}).captions;

// 关键词着色：按token在文本中拆分渲染（价格绿/涨价红/型号青/金句金）
const renderTokens = (text: string, tokens: Token[]) => {
  if (!tokens.length) return text;
  const parts: React.ReactNode[] = [];
  let rest = text;
  let key = 0;
  // 依次查找每个token（按出现顺序切割，避免重复命中）
  while (rest.length > 0) {
    let bestIdx = -1;
    let bestTok: Token | null = null;
    for (const tk of tokens) {
      const idx = rest.indexOf(tk.text);
      if (idx >= 0 && (bestIdx < 0 || idx < bestIdx)) {
        bestIdx = idx;
        bestTok = tk;
      }
    }
    if (bestIdx < 0 || !bestTok) {
      parts.push(rest);
      break;
    }
    if (bestIdx > 0) parts.push(rest.slice(0, bestIdx));
    parts.push(
      <span key={key++} style={{color: bestTok.color}}>
        {bestTok.text}
      </span>
    );
    rest = rest.slice(bestIdx + bestTok.text.length);
  }
  return parts;
};

// 强制对齐字幕轨：captions.json 全局时间驱动，深底亮白字+黑描边，无背景色块
export const CaptionTrack: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;

  const active = CAPTIONS.find((c) => t >= c.from && t < c.to);
  if (!active) return null;

  return (
    <div
      style={{
        position: 'absolute',
        left: 80,
        right: 80,
        bottom: 245,
        textAlign: 'center',
        fontFamily: FONT,
        fontSize: 42,
        fontWeight: 700,
        color: COLORS.ink,
        textShadow: '0 2px 8px rgba(0,0,0,0.9), 1px 1px 0 rgba(0,0,0,0.8), -1px -1px 0 rgba(0,0,0,0.8)',
        lineHeight: 1.3,
      }}
    >
      {renderTokens(active.text, active.tokens)}
    </div>
  );
};