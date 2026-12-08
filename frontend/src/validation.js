/** Input validation shared by the add and edit forms. */

export const TITLE_MAX = 200;

/**
 * Validate a title as the API would; returns an error message or ''.
 * @param {string} title already trimmed
 */
export function titleError(title) {
  if (!title) return 'Please enter a title.';
  if (title.length > TITLE_MAX) return `Title can be at most ${TITLE_MAX} characters.`;
  return '';
}
