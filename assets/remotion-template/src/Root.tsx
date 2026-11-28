import React from 'react';
import {Composition} from 'remotion';
import {Main} from './Composition';
import {Cover, Cover2x} from './Cover';
import {WIDTH, HEIGHT, FPS, TOTAL_FRAMES} from './timeline';
import './fonts';

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Main" component={Main} durationInFrames={TOTAL_FRAMES} fps={FPS} width={WIDTH} height={HEIGHT} />
    <Composition id="Cover" component={Cover} durationInFrames={1} fps={FPS} width={WIDTH} height={HEIGHT} />
    <Composition id="Cover2x" component={Cover2x} durationInFrames={1} fps={FPS} width={WIDTH * 2} height={HEIGHT * 2} />
  </>
);
