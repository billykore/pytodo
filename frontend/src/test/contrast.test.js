import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

// Guards FR-013 / SC-005: editing a color token must not break WCAG 2.1 AA.
const css = readFileSync(join(import.meta.dirname, '../styles.css'), 'utf8');
const root = css.match(/:root\s*{([^}]*)}/)[1];
const token = Object.fromEntries(
  [...root.matchAll(/--([\w-]+):\s*(#[0-9a-fA-F]{6})/g)].map((m) => [m[1], m[2]]),
);
token.white = '#FFFFFF';

function luminance(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function ratio(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

describe('color tokens meet WCAG 2.1 AA', () => {
  it.each([
    ['text', 'surface', 4.5],
    ['muted', 'surface', 4.5],
    ['accent', 'surface', 4.5],
    ['danger', 'surface', 4.5],
    ['text', 'bg', 4.5],
    ['muted', 'bg', 4.5],
    ['accent', 'bg', 4.5],
    ['white', 'accent', 4.5],
    ['white', 'danger', 4.5],
    ['control-border', 'surface', 3],
  ])('%s on %s ≥ %s', (fg, bg, min) => {
    expect(token[fg], fg).toBeDefined();
    expect(token[bg], bg).toBeDefined();
    expect(ratio(token[fg], token[bg])).toBeGreaterThanOrEqual(min);
  });
});
