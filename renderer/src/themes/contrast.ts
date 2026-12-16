// Keep the original swatch on solid shapes. For type, shade it only as far as legibility requires.
function rgb(color: string) {
  return [1, 3, 5].map(i => parseInt(color.slice(i, i + 2), 16));
}

function luminance(color: string) {
  const [r, g, b] = rgb(color).map(channel => {
    const v = channel / 255;
    return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrast(a: string, b: string) {
  const x = luminance(a), y = luminance(b);
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
}

export function readable(color: string, ...backgrounds: string[]): string {
  const score = (ink: string) => Math.min(...backgrounds.map(bg => contrast(ink, bg)));
  if (score(color) >= 4.5) return color;
  const target = score('#ffffff') > score('#000000') ? 255 : 0;
  const channels = rgb(color);
  for (let step = 1; step < 20; step++) {
    const ink = '#' + channels.map(c => Math.round(c + (target - c) * step / 20).toString(16).padStart(2, '0')).join('');
    if (score(ink) >= 4.5) return ink;
  }
  return target ? '#ffffff' : '#000000';
}
