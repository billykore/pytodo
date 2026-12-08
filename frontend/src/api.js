/**
 * Client for the PyTodo `/todos` REST API (feature 001 contract).
 *
 * Every failure is thrown as an {@link ApiError} whose `message` is plain text safe to show
 * to the user; raw server text and status codes never reach the UI.
 */

const SAVE_FAILED = "Couldn't save — please try again.";
const NOT_FOUND = 'This todo no longer exists.';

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

/** A failed API call. `status` is the HTTP status, or 0 when the server was unreachable. */
export class ApiError extends Error {
  /**
   * @param {number} status
   * @param {string} message user-facing text
   */
  constructor(status, message) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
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
 * Send one request and return the parsed JSON body (undefined for 204).
 * @param {string} method
 * @param {string} url
 * @param {object} [body]
 * @returns {Promise<any>}
 * @throws {ApiError}
 */
async function request(method, url, body) {
  const init = { method, headers: {} };
  if (body !== undefined) {
    init.headers['Content-Type'] = 'application/json';
    init.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(url, init);
  } catch {
    throw new ApiError(0, SAVE_FAILED);
  }
  if (response.status === 204) return undefined;
  const data = await response.json().catch(() => undefined);
  if (response.ok) return data;
  if (response.status === 404) throw new ApiError(404, NOT_FOUND);
  if (response.status === 422) throw new ApiError(422, validationMessage(data));
  throw new ApiError(response.status, SAVE_FAILED);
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
