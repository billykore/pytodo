/** Display helpers. Times are always shown in Asia/Jakarta (FR-011). */

const jakarta = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'Asia/Jakarta',
  dateStyle: 'medium',
  timeStyle: 'short',
});

/**
 * Format an ISO-8601 time as e.g. "7 Dec 2026, 16:30 WIB".
 * @param {string} iso
 * @returns {string}
 */
export function formatTime(iso) {
  return `${jakarta.format(new Date(iso))} WIB`;
}

/**
 * "1 item left" / "N items left".
 * @param {number} n
 * @returns {string}
 */
export function itemsLeft(n) {
  return `${n} ${n === 1 ? 'item' : 'items'} left`;
}
