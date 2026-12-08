import { describe, expect, it } from 'vitest';
import { ApiError, createTodo, deleteTodo, listTodos, updateTodo } from '../api.js';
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
