/**
 * Client for the PyTodo REST API: `/todos` (feature 001) and `/auth` (feature 004).
 *
 * Every failure is thrown as an {@link ApiError} whose `message` is plain text safe to show
 * to the user; raw server text and status codes never reach the UI.
 */

const SAVE_FAILED = "Couldn't save — please try again.";
const NOT_FOUND = 'This todo no longer exists.';
const SESSION_ENDED = 'Please log in again.';
const BAD_CREDENTIALS = 'Email or password is incorrect.';
const LOGIN_FAILED = "Couldn't log in — please try again.";
const SIGN_UP_FAILED = "Couldn't create your account — please try again.";

// Sign-up 422 messages by field, then by error type (Pydantic's or the domain's code).
const SIGN_UP_INVALID = {
  name: {
    string_too_long: 'Name can be at most 100 characters.',
    name_too_long: 'Name can be at most 100 characters.',
    fallback: 'Name is required.',
  },
  email: {
    string_too_long: 'Email can be at most 254 characters.',
    email_too_long: 'Email can be at most 254 characters.',
    fallback: 'Enter a valid email address.',
  },
  password: {
    string_too_long: 'Password can be at most 128 characters.',
    password_too_long: 'Password can be at most 128 characters.',
    fallback: 'Password must be at least 8 characters.',
  },
};

const INVALID = {
  title: {
    string_too_short: 'Please enter a title.',
    string_too_long: 'Title can be at most 200 characters.',
    fallback: 'Please check the title.',
  },
  description: {
    string_too_long: 'Description can be at most 2000 characters.',
    fallback: 'Please check the description.',
  },
};

/**
 * A failed API call. `status` is the HTTP status, or 0 when the server was unreachable.
 * `field` names the form field the message belongs to, when there is one.
 */
export class ApiError extends Error {
  /**
   * @param {number} status
   * @param {string} message user-facing text
   * @param {string} [field] e.g. 'email'
   */
  constructor(status, message, field) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.field = field;
  }
}

/**
 * Turn a 422 body into a user-facing message.
 * @param {any} body
 * @returns {string}
 */
function validationMessage(body) {
  const item = Array.isArray(body?.detail) ? body.detail[0] : undefined;
  const messages = INVALID[item?.loc?.at(-1)];
  if (!messages) return SAVE_FAILED;
  return messages[item.type] ?? messages.fallback;
}

/**
 * Send one request; the session cookie goes along automatically (same origin).
 * @param {string} method
 * @param {string} url
 * @param {object} [body]
 * @param {string} networkMessage message for an unreachable server
 * @returns {Promise<{status: number, ok: boolean, data: any}>} data is undefined for 204
 * @throws {ApiError} status 0 when the server was unreachable
 */
async function send(method, url, body, networkMessage) {
  const init = { method, headers: {} };
  if (body !== undefined) {
    init.headers['Content-Type'] = 'application/json';
    init.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(url, init);
  } catch {
    throw new ApiError(0, networkMessage);
  }
  const data =
    response.status === 204 ? undefined : await response.json().catch(() => undefined);
  return { status: response.status, ok: response.ok, data };
}

/**
 * Send one todo request and return the parsed JSON body (undefined for 204).
 * A 401 means the session ended: it is thrown as "Please log in again."
 * @param {string} method
 * @param {string} url
 * @param {object} [body]
 * @returns {Promise<any>}
 * @throws {ApiError}
 */
async function request(method, url, body) {
  const { status, ok, data } = await send(method, url, body, SAVE_FAILED);
  if (ok) return data;
  if (status === 401) throw new ApiError(401, SESSION_ENDED);
  if (status === 404) throw new ApiError(404, NOT_FOUND);
  if (status === 422) throw new ApiError(422, validationMessage(data));
  throw new ApiError(status, SAVE_FAILED);
}

/**
 * Fetch every todo, newest first.
 * @returns {Promise<object[]>}
 */
export const listTodos = () => request('GET', '/todos');

/**
 * Create a todo.
 * @param {string} title
 * @returns {Promise<object>} the created todo
 */
export const createTodo = (title) => request('POST', '/todos', { title });

/**
 * Change any of `title`, `description` (null clears it) and `completed`.
 * @param {number} id
 * @param {{title?: string, description?: string|null, completed?: boolean}} patch
 * @returns {Promise<object>} the updated todo
 */
export const updateTodo = (id, patch) => request('PATCH', `/todos/${id}`, patch);

/**
 * Permanently delete a todo.
 * @param {number} id
 * @returns {Promise<void>}
 */
export const deleteTodo = (id) => request('DELETE', `/todos/${id}`);

/**
 * Log in. On success the server sets the session cookie.
 * @param {string} email
 * @param {string} password
 * @returns {Promise<{id: number, name: string, email: string}>} the user
 * @throws {ApiError} 401 "Email or password is incorrect." (also for a 422), or a
 *   "Couldn't log in" error for network failures and server errors
 */
export async function logIn(email, password) {
  const { status, ok, data } = await send('POST', '/auth/login', { email, password }, LOGIN_FAILED);
  if (ok) return data;
  if (status === 401 || status === 422) throw new ApiError(401, BAD_CREDENTIALS);
  throw new ApiError(status, LOGIN_FAILED);
}

/**
 * Ask who is logged in (and renew the session).
 * @returns {Promise<{id: number, name: string, email: string}>} the user
 * @throws {ApiError} status 401 when nobody is logged in, 0 or 5xx when unreachable
 */
export async function getCurrentUser() {
  const { status, ok, data } = await send('GET', '/auth/me', undefined, SAVE_FAILED);
  if (ok) return data;
  throw new ApiError(status, status === 401 ? SESSION_ENDED : SAVE_FAILED);
}

/**
 * Create an account. On success the server logs it in and sets the session cookie.
 * @param {string} name
 * @param {string} email
 * @param {string} password
 * @returns {Promise<{id: number, name: string, email: string}>} the new user
 * @throws {ApiError} with `field` set for 409 (email taken) and 422 (invalid field)
 */
export async function signUp(name, email, password) {
  const { status, ok, data } = await send(
    'POST',
    '/auth/signup',
    { name, email, password },
    SIGN_UP_FAILED,
  );
  if (ok) return data;
  if (status === 409) {
    throw new ApiError(409, 'An account with this email already exists.', 'email');
  }
  if (status === 422) {
    const item = Array.isArray(data?.detail) ? data.detail[0] : undefined;
    const field = item?.loc?.at(-1);
    const messages = SIGN_UP_INVALID[field];
    if (messages) throw new ApiError(422, messages[item.type] ?? messages.fallback, field);
  }
  throw new ApiError(status, SIGN_UP_FAILED);
}

/**
 * Log out this device. Never rejects: the screen logs out either way, and a session left
 * behind by a failed request ends on its next use or after 7 days idle.
 * @returns {Promise<void>}
 */
export async function logOut() {
  try {
    await send('POST', '/auth/logout', undefined, SAVE_FAILED);
  } catch {
    // Unreachable server: nothing more to do.
  }
}
