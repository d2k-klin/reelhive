import {describe, expect, it} from 'vitest';
import type {Layout} from '@revideo/2d';
import {glide, reveal, spring} from '../src/motion';

describe('motion curves', () => {
  it('start at 0 and land exactly at 1, so every shot keeps its frame-exact length', () => {
    for (const curve of [spring, glide]) {
      expect(curve(0)).toBeCloseTo(0, 6);
      expect(curve(1)).toBeCloseTo(1, 6);
    }
  });

  it('spring overshoots a little and never wildly; glide never overshoots', () => {
    const samples = Array.from({length: 201}, (_, i) => i / 200);
    const peak = Math.max(...samples.map(spring));
    expect(peak).toBeGreaterThan(1.03);
    expect(peak).toBeLessThan(1.12);
    expect(Math.max(...samples.map(glide))).toBeLessThanOrEqual(1);
  });
});

it('hides incoming text before the delayed entrance starts', () => {
  let opacity = 1;
  const part = {
    opacity(value: number, seconds?: number) {
      if (seconds == null) opacity = value;
    },
    y: () => 0,
  } as unknown as Layout;
  reveal([part], 0.6, 12);
  expect(opacity).toBe(0);
});
