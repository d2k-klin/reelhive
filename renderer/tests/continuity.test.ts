import {expect, it} from 'vitest';
import {contextFile} from '../src/components/continuity';
import type {SceneSpec, Visual} from '../src/spec';

it('carries only the adjacent still into an explanation and respects overrides', () => {
  const scene = {template: 'bullets'} as SceneSpec;
  const visual = {file: 'page.png'} as Visual;
  expect(contextFile(scene, visual)).toBe('page.png');
  expect(contextFile(scene, null, 'preview.png')).toBe('preview.png');
  expect(contextFile(scene, {...visual, media: 'video'})).toBeNull();
  expect(contextFile({...scene, visual}, visual)).toBeNull();
  expect(contextFile({...scene, continuity: 'clean'}, visual)).toBeNull();
  expect(contextFile({...scene, template: 'cta'}, visual)).toBeNull();
  expect(contextFile({...scene, template: 'cta', continuity: 'overlay'}, visual)).toBe('page.png');
});
