import {Circle, Line, type Rect} from '@revideo/2d';
import {all, chain, easeOutCubic, type ThreadGenerator} from '@revideo/core';
import type {SceneSpec, Visual} from '../spec';
import {glide} from '../motion';
import type {Stage} from '../stage';

/** Screen coordinates are fractions of the uncropped image. A recording already has its own pointer. */
export function actionFor(scene: SceneSpec, visual: Visual) {
  if (visual.media === 'video' || scene.walkthrough === 'off') return null;
  const f = visual.focus;
  const point = scene.pointer ?? (f && {x: f.x + f.width / 2, y: f.y + f.height / 2});
  if (!point || scene.walkthrough === 'scroll') return null;
  return {...point, click: scene.walkthrough === 'click'};
}

/** Animate inside the clipped device, after the camera lands. No interaction with the original website. */
export function pointer(stage: Stage, screen: Rect, x: number, y: number, click: boolean) {
  const size = stage.s * 0.036;
  const pulse = new Circle({x, y, size, opacity: 0, stroke: stage.theme.accent, lineWidth: size * 0.12});
  const cursor = new Line({
    points: [[0, 0], [0.09, 0.91], [0.31, 0.7], [0.53, 1.1], [0.73, 1], [0.5, 0.6], [0.84, 0.56]]
      .map(([a, b]) => [a * size, b * size] as [number, number]),
    closed: true, fill: '#ffffff', stroke: '#111820', lineWidth: size * 0.07, lineJoin: 'round',
    x: x + (x > 0 ? -1 : 1) * screen.width() * 0.22, y: y * 0.4, opacity: 0,
    shadowColor: '#00000066', shadowBlur: size * 0.16, shadowOffsetY: size * 0.07,
  });
  screen.add(pulse);
  screen.add(cursor);
  return function* (seconds: number): ThreadGenerator {
    if (seconds < 0.22) return;
    const move = seconds * (click ? 0.55 : 0.8);
    yield* all(cursor.opacity(1, move * 0.4), cursor.position([x, y], move, glide));
    if (click) {
      const beat = seconds - move;
      yield* all(
        chain(cursor.scale(0.78, beat * 0.25), cursor.scale(1, beat * 0.35)),
        pulse.scale(2.4, beat, easeOutCubic),
        chain(pulse.opacity(1, beat * 0.15), pulse.opacity(0, beat * 0.85)),
      );
    }
  };
}
