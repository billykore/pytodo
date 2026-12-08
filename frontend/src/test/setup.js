import '@testing-library/jest-dom/vitest';
import { cleanup } from '@testing-library/react';
import { afterEach, vi } from 'vitest';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

/**
 * Replace global `fetch` with a stub that answers from a queue.
 *
 * Each queued item is `{status, body}`, the string `'network'` (fetch rejects),
 * or a Promise resolving to either (lets a test hold a request in flight).
 * @param {...any} responses
 * @returns {import('vitest').Mock} the stub; `stub.mock.calls` records every call
 */
export function stubFetch(...responses) {
  const queue = [...responses];
  const stub = vi.fn(async () => {
    if (!queue.length) throw new Error('stubFetch: unexpected extra fetch call');
    const item = await queue.shift();
    if (item === 'network') throw new TypeError('Failed to fetch');
    const { status, body } = item;
    return {
      ok: status >= 200 && status < 300,
      status,
      json: async () => body,
    };
  });
  stub.queue = (...more) => queue.push(...more);
  vi.stubGlobal('fetch', stub);
  return stub;
}

/** A promise plus its resolve function, for holding a stubbed request in flight. */
export function deferred() {
  let resolve;
  const promise = new Promise((r) => (resolve = r));
  return { promise, resolve };
}

/** Build a todo as the API returns it. */
export function todo(id, title, extra = {}) {
  return {
    id,
    title,
    description: null,
    completed: false,
    created_at: '2026-12-07T16:30:00+07:00',
    updated_at: '2026-12-07T16:30:00+07:00',
    ...extra,
  };
}
