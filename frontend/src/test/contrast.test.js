import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

// Guards FR-005 / SC-003: editing a theme variable must not break WCAG 2.1 AA.
// Reads the light theme (first :root block) of index.css; values may be hex or var(--other).
const css = readFileSync(join(import.meta.dirname, '../index.css'), 'utf8');
const root = css.match(/:root\s*{([^}]*)}/)[1];
const raw = Object.fromEntries(
  [...root.matchAll(/--([\w-]+):\s*([^;]+);/g)].map((m) => [m[1], m[2].trim()]),
);
const color = (name) => {
  const value = raw[name];
  const ref = value?.match(/^var\(--([\w-]+)\)$/);
  return ref ? color(ref[1]) : value;
};

const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const toHex = (c) => `#${c.map((v) => Math.round(v).toString(16).padStart(2, '0')).join('')}`;
/** `fg` at `alpha` over `bg`, like Tailwind's `bg-x/10`. */
const tint = (fg, bg, alpha) => toHex(rgb(fg).map((v, i) => v * alpha + rgb(bg)[i] * (1 - alpha)));

function luminance(hex) {
  const [r, g, b] = rgb(hex).map((v) => {
    const c = v / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function ratio(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

// "Yes, delete" is shadcn's destructive Button: red text on a 10% red tint of the card.
const deleteTint = () => tint(color('destructive'), color('card'), 0.1);

describe('theme colors meet WCAG 2.1 AA', () => {
  it.each([
    // text ≥ 4.5:1
    ['foreground', 'background', 4.5],
    ['foreground', 'card', 4.5],
    ['foreground', 'muted', 4.5],
    ['foreground', 'secondary', 4.5],
    ['foreground', 'accent', 4.5],
    ['card-foreground', 'card', 4.5],
    ['muted-foreground', 'card', 4.5],
    ['muted-foreground', 'background', 4.5],
    ['muted-foreground', 'muted', 4.5],
    ['primary', 'card', 4.5],
    ['primary', 'background', 4.5],
    ['primary-foreground', 'primary', 4.5],
    ['secondary-foreground', 'secondary', 4.5],
    ['accent-foreground', 'accent', 4.5],
    ['destructive', 'card', 4.5],
    ['destructive', deleteTint, 4.5],
    // control borders and focus ring ≥ 3:1
    ['input', 'card', 3],
    ['input', 'background', 3],
    ['ring', 'card', 3],
    ['ring', 'background', 3],
    ['ring', deleteTint, 3],
  ])('%s on %s ≥ %s', (fg, bg, min) => {
    const [a, b] = [fg, bg].map((c) => (typeof c === 'function' ? c() : color(c)));
    expect(a, String(fg)).toMatch(/^#[0-9a-fA-F]{6}$/);
    expect(b, String(bg)).toMatch(/^#[0-9a-fA-F]{6}$/);
    expect(ratio(a, b)).toBeGreaterThanOrEqual(min);
  });

  it('defines the blue once: the focus ring follows --primary (SC-004)', () => {
    expect(raw.ring).toBe('var(--primary)');
  });
});
