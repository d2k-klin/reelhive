import {useScene} from '@revideo/core';
import {readable} from './contrast';

const defaults = {
  background: '#0f1115',
  surface: '#1a1d24',
  text: '#f5f5f4',
  muted: '#a8a29e',
  accent: '#f5a524',
  // Bundled with the renderer (@fontsource-variable/inter, loaded in project.ts), so every machine draws the same type.
  font: '"Inter Variable", Inter, Helvetica Neue, Helvetica, Arial, sans-serif',
};

export function resolveTheme(overrides: Partial<typeof defaults> & {logo?: string | null}) {
  const base = {...defaults, ...overrides};
  const backgrounds = [base.background, base.surface];
  return {
    ...base,
    text: readable(base.text, ...backgrounds),
    muted: readable(base.muted, ...backgrounds),
    accentInk: readable(base.accent, ...backgrounds),
    onAccent: readable(base.background, base.accent),
  };
}

export const theme = resolveTheme({});
export type Theme = typeof theme;

export function currentTheme(): Theme {
  const spec = useScene().variables.get('spec', {theme: {}})() as {theme?: Partial<Theme>};
  return resolveTheme(spec.theme ?? {});
}
