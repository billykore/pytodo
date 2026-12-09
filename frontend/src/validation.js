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

export const NAME_MAX = 100;
export const EMAIL_MAX = 254;
export const PASSWORD_MIN = 8;
export const PASSWORD_MAX = 128;

/**
 * Validate a sign-up name as the API would; returns an error message or ''.
 * @param {string} name already trimmed
 */
export function nameError(name) {
  if (!name) return 'Name is required.';
  if (name.length > NAME_MAX) return `Name can be at most ${NAME_MAX} characters.`;
  return '';
}

/**
 * Validate an email as the API would (feature 004 FR-004); returns an error message or ''.
 * @param {string} email already trimmed
 */
export function emailError(email) {
  if (email.length > EMAIL_MAX) return `Email can be at most ${EMAIL_MAX} characters.`;
  const at = email.indexOf('@');
  const local = email.slice(0, at);
  const domain = email.slice(at + 1);
  const valid =
    at > 0 &&
    local.length > 0 &&
    !domain.includes('@') &&
    !/\s/.test(email) &&
    domain.includes('.') &&
    !domain.startsWith('.') &&
    !domain.endsWith('.');
  return valid ? '' : 'Enter a valid email address.';
}

/**
 * Validate a password as typed (not trimmed); returns an error message or ''.
 * Length counts code points, like the server.
 * @param {string} password
 */
export function passwordError(password) {
  const length = [...password].length;
  if (length < PASSWORD_MIN) return `Password must be at least ${PASSWORD_MIN} characters.`;
  if (length > PASSWORD_MAX) return `Password can be at most ${PASSWORD_MAX} characters.`;
  return '';
}
