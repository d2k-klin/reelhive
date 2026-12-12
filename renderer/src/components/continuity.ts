import {blur, Img} from '@revideo/2d';
import {all} from '@revideo/core';
import type {SceneSpec, Visual} from '../spec';
import type {Stage} from '../stage';
import type {Shot} from '../templates/kit';
import {glide} from '../motion';

export function contextFile(scene: SceneSpec, previous?: Visual | null, preview?: string | null) {
  if (scene.visual || scene.continuity === 'clean' || previous?.media === 'video') return null;
  const explanation = ['hook', 'problem', 'stat', 'bullets', 'feature-card'].includes(scene.template);
  return scene.continuity === 'overlay' || explanation ? previous?.file ?? preview : null;
}

export function* carryImage(stage: Stage, shot: Shot, file: string, duration: number) {
  const bg = new Img({src: file, y: -stage.content.cy, opacity: 0, filters: [blur(stage.s * 0.006)]});
  yield bg.toPromise();
  const natural = bg.naturalSize();
  const cover = Math.max(stage.w / natural.x, stage.h / natural.y) * 1.04;
  // Crop very tall screenshots to the opening viewport instead of showing the middle of the page.
  bg.size(natural.scale(cover));
  if (bg.height() > stage.h * 1.6) bg.y((bg.height() - stage.h) / 2 - stage.content.cy - stage.s * 0.01);
  shot.root.add(bg);
  bg.moveToBottom();
  shot.context = true;
  const enter = shot.enter, hold = shot.hold;
  shot.enter = (seconds, except) => all(enter(seconds, except), bg.opacity(stage.theme.direction.overlay, seconds, glide));
  shot.hold = seconds => all(hold(seconds), bg.scale(1 + Math.min(stage.theme.direction.drift - 1, duration * 0.01), seconds, glide));
}
