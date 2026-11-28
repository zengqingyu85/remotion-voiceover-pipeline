import {staticFile, delayRender, continueRender} from 'remotion';

const handle = delayRender('fonts');

const load = async () => {
  const regular = new FontFace('YaHei', `url(${staticFile('fonts/msyh.woff2')})`, {weight: '400'});
  const bold = new FontFace('YaHei', `url(${staticFile('fonts/msyhbd.woff2')})`, {weight: '700'});
  await Promise.all([regular.load(), bold.load()]);
  (document.fonts as unknown as {add: (f: FontFace) => void}).add(regular);
  (document.fonts as unknown as {add: (f: FontFace) => void}).add(bold);
  continueRender(handle);
};

load().catch((e) => {
  console.error(e);
  continueRender(handle);
});

export const FONT = "'YaHei', 'Microsoft YaHei', sans-serif";
