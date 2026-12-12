import {describe, expect, it} from 'vitest';
import {contrast} from '../src/themes/contrast';
import {resolveTheme} from '../src/themes/default';

describe('theme contrast', () => {
  it.each([
    {background: '#ffffff', surface: '#eeeeee', text: '#ffffff', muted: '#ededed', accent: '#faed47'},
    {background: '#111111', surface: '#222222', text: '#141414', muted: '#313131', accent: '#12035f'},
  ])('keeps brand fills and adjusts illegible text against $background', palette => {
    const theme = resolveTheme(palette);
    expect(theme.accent).toBe(palette.accent);
    expect(contrast(theme.onAccent, theme.accent)).toBeGreaterThanOrEqual(4.5);
    for (const ink of [theme.text, theme.muted, theme.accentInk]) {
      for (const bg of [theme.background, theme.surface]) expect(contrast(ink, bg)).toBeGreaterThanOrEqual(4.5);
    }
  });

  it('leaves readable colors alone', () => {
    const original = {accent: '#3dd6f5', background: '#0d191f', text: '#f8fafc', muted: '#bbc0c3'};
    expect(resolveTheme(original)).toMatchObject({...original, accentInk: original.accent, onAccent: original.background});
  });
});
