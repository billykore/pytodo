import { describe, expect, it } from 'vitest';
import {
  ApiError,
  createTodo,
  deleteTodo,
  getCurrentUser,
  listTodos,
  logIn,
  logOut,
  signUp,
  updateTodo,
} from '../api.js';
import { stubFetch, todo } from './setup.js';

const invalid = (field, type) => ({
  status: 422,
  body: { detail: [{ loc: ['body', field], msg: 'raw server text', type }] },
});

async function errorOf(promise) {
  try {
    await promise;
  } catch (e) {
    return e;
  }
  throw new Error('expected a rejection');
}

describe('requests', () => {
  it('lists todos', async () => {
    const fetch = stubFetch({ status: 200, body: [todo(1, 'A')] });
    expect(await listTodos()).toEqual([todo(1, 'A')]);
    expect(fetch).toHaveBeenCalledWith('/todos', expect.objectContaining({ method: 'GET' }));
  });

  it('creates a todo', async () => {
    const fetch = stubFetch({ status: 201, body: todo(1, 'Buy milk') });
    expect(await createTodo('Buy milk')).toEqual(todo(1, 'Buy milk'));
    const [url, init] = fetch.mock.calls[0];
    expect(url).toBe('/todos');
    expect(init.method).toBe('POST');
    expect(init.headers['Content-Type']).toBe('application/json');
    expect(JSON.parse(init.body)).toEqual({ title: 'Buy milk' });
  });

  it('updates a todo', async () => {
    const fetch = stubFetch({ status: 200, body: todo(3, 'A', { completed: true }) });
    await updateTodo(3, { completed: true });
    const [url, init] = fetch.mock.calls[0];
    expect(url).toBe('/todos/3');
    expect(init.method).toBe('PATCH');
    expect(JSON.parse(init.body)).toEqual({ completed: true });
  });

  it('deletes a todo, handling 204 with no body', async () => {
    const fetch = stubFetch({ status: 204 });
    expect(await deleteTodo(3)).toBeUndefined();
    expect(fetch).toHaveBeenCalledWith('/todos/3', expect.objectContaining({ method: 'DELETE' }));
  });
});

describe('error messages', () => {
  it.each([
    [invalid('title', 'string_too_short'), 'Please enter a title.'],
    [invalid('title', 'string_too_long'), 'Title can be at most 200 characters.'],
    [invalid('description', 'string_too_long'), 'Description can be at most 2000 characters.'],
    [invalid('title', 'value_error'), 'Please check the title.'],
    [invalid('description', 'value_error'), 'Please check the description.'],
    [{ status: 404, body: { detail: 'Todo 9 not found' } }, 'This todo no longer exists.'],
    [{ status: 500, body: {} }, "Couldn't save — please try again."],
    ['network', "Couldn't save — please try again."],
  ])('%j → %s', async (response, message) => {
    stubFetch(response);
    const error = await errorOf(updateTodo(9, { title: 'x' }));
    expect(error).toBeInstanceOf(ApiError);
    expect(error.message).toBe(message);
  });

  it('uses status 0 for network failures and keeps the HTTP status otherwise', async () => {
    stubFetch('network', { status: 404, body: {} });
    expect((await errorOf(listTodos())).status).toBe(0);
    expect((await errorOf(deleteTodo(1))).status).toBe(404);
  });

  it('never exposes raw server text', async () => {
    stubFetch(invalid('other', 'weird'));
    expect((await errorOf(createTodo('x'))).message).not.toContain('raw server text');
  });
});

describe('sessions (feature 004)', () => {
  const ana = { id: 1, name: 'Ana', email: 'ana@example.com', created_at: '2026-12-08T09:00:00+07:00' };

  it('maps a 401 on a todo call to "Please log in again."', async () => {
    stubFetch({ status: 401, body: { detail: 'Not authenticated' } });
    const error = await errorOf(listTodos());
    expect(error.status).toBe(401);
    expect(error.message).toBe('Please log in again.');
  });

  it('logs in with a JSON body', async () => {
    const fetch = stubFetch({ status: 200, body: ana });
    expect(await logIn('ana@example.com', 'correct horse')).toEqual(ana);
    const [url, init] = fetch.mock.calls[0];
    expect(url).toBe('/auth/login');
    expect(init.method).toBe('POST');
    expect(init.headers['Content-Type']).toBe('application/json');
    expect(JSON.parse(init.body)).toEqual({ email: 'ana@example.com', password: 'correct horse' });
  });

  it.each([
    [{ status: 401, body: { detail: 'Email or password is incorrect' } }, 401, 'Email or password is incorrect.'],
    [{ status: 422, body: { detail: [] } }, 401, 'Email or password is incorrect.'],
    [{ status: 500, body: {} }, 500, "Couldn't log in — please try again."],
    ['network', 0, "Couldn't log in — please try again."],
  ])('log in %j → %s %s', async (response, status, message) => {
    stubFetch(response);
    const error = await errorOf(logIn('ana@example.com', 'x'));
    expect(error).toBeInstanceOf(ApiError);
    expect([error.status, error.message]).toEqual([status, message]);
  });

  it('gets the current user, or throws 401', async () => {
    const fetch = stubFetch({ status: 200, body: ana }, { status: 401, body: {} });
    expect(await getCurrentUser()).toEqual(ana);
    expect(fetch).toHaveBeenCalledWith('/auth/me', expect.objectContaining({ method: 'GET' }));
    expect((await errorOf(getCurrentUser())).status).toBe(401);
  });
});

describe('sign up (feature 004)', () => {
  const ana = { id: 1, name: 'Ana', email: 'ana@example.com', created_at: '2026-12-08T09:00:00+07:00' };
  const invalid = (field, type) => ({
    status: 422,
    body: { detail: [{ loc: ['body', field], msg: 'raw server text', type }] },
  });

  it('posts name, email and password', async () => {
    const fetch = stubFetch({ status: 201, body: ana });
    expect(await signUp('Ana', 'ana@example.com', 'correct horse')).toEqual(ana);
    const [url, init] = fetch.mock.calls[0];
    expect(url).toBe('/auth/signup');
    expect(JSON.parse(init.body)).toEqual({
      name: 'Ana',
      email: 'ana@example.com',
      password: 'correct horse',
    });
  });

  it.each([
    [{ status: 409, body: {} }, 'email', 'An account with this email already exists.'],
    [invalid('name', 'name_required'), 'name', 'Name is required.'],
    [invalid('name', 'string_too_long'), 'name', 'Name can be at most 100 characters.'],
    [invalid('email', 'email_invalid'), 'email', 'Enter a valid email address.'],
    [invalid('email', 'string_too_long'), 'email', 'Email can be at most 254 characters.'],
    [invalid('password', 'string_too_short'), 'password', 'Password must be at least 8 characters.'],
    [invalid('password', 'string_too_long'), 'password', 'Password can be at most 128 characters.'],
    [{ status: 500, body: {} }, undefined, "Couldn't create your account — please try again."],
    ['network', undefined, "Couldn't create your account — please try again."],
  ])('%j → %s: %s', async (response, field, message) => {
    stubFetch(response);
    const error = await errorOf(signUp('Ana', 'ana@example.com', 'correct horse'));
    expect(error).toBeInstanceOf(ApiError);
    expect([error.field, error.message]).toEqual([field, message]);
    expect(error.message).not.toContain('raw server text');
  });
});

describe('log out (feature 004)', () => {
  it('posts to /auth/logout', async () => {
    const fetch = stubFetch({ status: 204 });
    await logOut();
    expect(fetch).toHaveBeenCalledWith('/auth/logout', expect.objectContaining({ method: 'POST' }));
  });

  it('resolves even when the request fails', async () => {
    stubFetch('network');
    await expect(logOut()).resolves.toBeUndefined();
  });
});
