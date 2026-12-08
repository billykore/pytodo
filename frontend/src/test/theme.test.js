import { readdirSync, readFileSync } from 'node:fs';
import { join, relative } from 'node:path';
import { describe, expect, it } from 'vitest';

// Guards Constitution V and spec FR-002–FR-005 / SC-002–SC-004 at the source level.
const src = join(import.meta.dirname, '..');
const jsx = (dir) =>
  readdirSync(join(src, dir))
    .filter((f) => f.endsWith('.jsx'))
    .map((f) => join(src, dir, f));
const read = (file) => [relative(src, file), readFileSync(file, 'utf8')];

const featureFiles = [...jsx('.'), ...jsx('components')].map(read);
const uiFiles = jsx('components/ui').map(read);

const PALETTE =
  'black|white|slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose';
const HARD_CODED = [
  [/#[0-9a-fA-F]{3,8}\b/, 'hex color'],
  [/\b(?:rgba?|hsla?|oklch|oklab|lab|lch)\(/, 'color function'],
  [
    new RegExp(
      `\\b(?:bg|text|border|ring|outline|fill|stroke|shadow|decoration|accent|caret|divide|from|via|to)-(?:${PALETTE})(?:-\\d{2,3})?\\b`,
    ),
    'Tailwind palette color',
  ],
  [/-\[(?:#|rgb|hsl|oklch)/, 'arbitrary color value'],
];

describe('one theme, no hard-coded colors (FR-003, SC-003, SC-004)', () => {
  it.each([...featureFiles, ...uiFiles])('%s uses theme variables only', (_name, code) => {
    for (const [pattern, what] of HARD_CODED) {
      expect(code.match(pattern)?.[0], what).toBeUndefined();
    }
  });
});

describe('red only for delete confirmation (FR-004)', () => {
  it('only TodoItem uses destructive styling', () => {
    const users = featureFiles.filter(([, code]) => /destructive/.test(code)).map(([n]) => n);
    expect(users).toEqual(['components/TodoItem.jsx']);
  });

  it('no Alert uses the destructive variant', () => {
    for (const [name, code] of featureFiles) {
      expect(code, name).not.toMatch(/<Alert\b[^>]*destructive/);
    }
  });

  it('validation errors do not turn fields red', () => {
    for (const name of ['components/ui/input.jsx', 'components/ui/textarea.jsx']) {
      const code = uiFiles.find(([n]) => n === name)[1];
      expect(code, name).not.toMatch(/aria-invalid:[\w:/-]*destructive/);
    }
  });
});

describe('focus ring is drawn at full opacity (FR-005, FR-006)', () => {
  it.each(uiFiles)('%s has no translucent ring', (_name, code) => {
    expect(code).not.toMatch(/\bring-ring\/\d+/);
  });

  it('the base outline is full opacity', () => {
    expect(readFileSync(join(src, 'index.css'), 'utf8')).not.toMatch(/outline-ring\/\d+/);
  });
});

describe('no hand-rolled controls in feature components (FR-002, SC-002)', () => {
  it.each(featureFiles)('%s uses design-system controls', (_name, code) => {
    expect(code).not.toMatch(/<(?:button|input|textarea|select)\b/);
  });
});
