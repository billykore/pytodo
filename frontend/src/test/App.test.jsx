import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import App from '../App.jsx';
import { deferred, stubFetch, todo } from './setup.js';

// Fixtures use unique titles so role + name queries stay unambiguous (ui-contract.md).

const ok = (body, status = 200) => ({ status, body });
const ANA = { id: 1, name: 'Ana', email: 'ana@example.com', created_at: '2026-12-08T09:00:00+07:00' };

/** Render logged in: `/auth/me` answers first, then `responses` serve the todo requests. */
async function renderApp(...responses) {
  const fetch = stubFetch(ok(ANA), ...responses);
  const user = userEvent.setup();
  render(<App />);
  await screen.findByRole('textbox', { name: 'New todo' });
  return { fetch, user };
}

/** Fetch calls after the initial `/auth/me` check, i.e. the todo requests. */
const calls = (fetch) => fetch.mock.calls.slice(1);

const input = () => screen.getByRole('textbox', { name: 'New todo' });
const rows = () => within(screen.getByRole('list')).getAllByRole('listitem');
const bodyOf = (fetch, n) => JSON.parse(calls(fetch)[n][1].body);

describe('US1 — add and see todos', () => {
  it('shows loading, then a friendly empty state with the input focused', async () => {
    const list = deferred();
    const { fetch, user } = await renderApp(list.promise);
    expect(screen.getByText('Loading…')).toBeInTheDocument();

    await user.type(input(), 'Early');
    expect(input()).toHaveValue('Early');
    await user.keyboard('{Enter}');
    expect(calls(fetch)).toHaveLength(1);

    list.resolve(ok([]));
    expect(await screen.findByText('Nothing to do yet — add your first todo.')).toBeInTheDocument();
    await waitFor(() => expect(input()).toHaveFocus());
  });

  it('lists todos newest first with description and Jakarta time', async () => {
    await renderApp(
      ok([todo(2, 'Call mom', { description: 'Sunday evening' }), todo(1, 'Buy milk')]),
    );
    await screen.findByText('Call mom');
    const [first, second] = rows();
    expect(first).toHaveTextContent('Call mom');
    expect(first).toHaveTextContent('Sunday evening');
    expect(first).toHaveTextContent('7 Dec 2026, 16:30 WIB');
    expect(second).toHaveTextContent('Buy milk');
  });

  it('adds with Enter: prepends, clears and keeps focus', async () => {
    const { fetch, user } = await renderApp(ok([todo(1, 'Buy milk')]), ok(todo(2, 'Call mom'), 201));
    await screen.findByText('Buy milk');

    await user.type(input(), '  Call mom  {Enter}');
    await screen.findByText('Call mom');
    expect(bodyOf(fetch, 1)).toEqual({ title: 'Call mom' });
    expect(rows()[0]).toHaveTextContent('Call mom');
    expect(input()).toHaveValue('');
    expect(input()).toHaveFocus();
  });

  it('adds with the Add button', async () => {
    const { user } = await renderApp(ok([]), ok(todo(1, 'Buy milk'), 201));
    await screen.findByText(/Nothing to do yet/);
    await user.type(input(), 'Buy milk');
    await user.click(screen.getByRole('button', { name: 'Add' }));
    expect(await screen.findByText('Buy milk')).toBeInTheDocument();
    expect(screen.queryByText(/Nothing to do yet/)).not.toBeInTheDocument();
  });

  it('rejects blank and over-long titles without a request', async () => {
    const { fetch, user } = await renderApp(ok([]));
    await screen.findByText(/Nothing to do yet/);

    await user.type(input(), '   {Enter}');
    expect(screen.getByRole('alert')).toHaveTextContent('Please enter a title.');

    await user.clear(input());
    await user.click(input());
    await user.paste('x'.repeat(201));
    await user.keyboard('{Enter}');
    expect(screen.getByRole('alert')).toHaveTextContent('Title can be at most 200 characters.');
    expect(input()).toHaveValue('x'.repeat(201));
    expect(calls(fetch)).toHaveLength(1);
  });

  it('keeps the typed text when saving fails', async () => {
    const { user } = await renderApp(ok([]), 'network');
    await screen.findByText(/Nothing to do yet/);
    await user.type(input(), 'Buy milk{Enter}');
    expect(await screen.findByRole('alert')).toHaveTextContent("Couldn't save — please try again.");
    expect(input()).toHaveValue('Buy milk');
    expect(screen.queryByRole('list')).not.toBeInTheDocument();
  });

  it('sends one request when submitted twice quickly', async () => {
    const post = deferred();
    const { fetch, user } = await renderApp(ok([]), post.promise);
    await screen.findByText(/Nothing to do yet/);

    await user.type(input(), 'Buy milk{Enter}');
    await user.keyboard('{Enter}');
    expect(screen.getByRole('button', { name: 'Add' })).toBeDisabled();
    post.resolve(ok(todo(1, 'Buy milk'), 201));

    await screen.findByText('Buy milk');
    expect(calls(fetch)).toHaveLength(2);
    expect(rows()).toHaveLength(1);
  });

  it('keeps text typed while the previous todo was saving', async () => {
    const post = deferred();
    const { user } = await renderApp(ok([]), post.promise);
    await screen.findByText(/Nothing to do yet/);

    await user.type(input(), 'Buy milk{Enter}');
    expect(input()).toHaveValue('');
    await user.type(input(), 'Call mom');
    post.resolve(ok(todo(1, 'Buy milk'), 201));

    await screen.findByText('Buy milk');
    expect(input()).toHaveValue('Call mom');
  });

  it('recovers from a failed load with Try again', async () => {
    const { user } = await renderApp('network', ok([todo(1, 'Buy milk')]));
    expect(await screen.findByText("Couldn't load your todos.")).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Add' })).toBeDisabled();

    await user.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByText('Buy milk')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Add' })).toBeEnabled();
  });
});

describe('US2 — mark done or not done', () => {
  const box = (name) => screen.getByRole('checkbox', { name });

  it('toggles completion through the API and updates the count', async () => {
    const { fetch, user } = await renderApp(
      ok([todo(2, 'Call mom'), todo(1, 'Buy milk')]),
      ok(todo(1, 'Buy milk', { completed: true })),
      ok(todo(1, 'Buy milk', { completed: false })),
    );
    await screen.findByText('2 items left');
    expect(box('Buy milk')).not.toBeChecked();
    expect(box('Buy milk')).toHaveAccessibleDescription('7 Dec 2026, 16:30 WIB');

    await user.click(box('Buy milk'));
    await waitFor(() => expect(box('Buy milk')).toBeChecked());
    expect(calls(fetch)[1][0]).toBe('/todos/1');
    expect(bodyOf(fetch, 1)).toEqual({ completed: true });
    expect(screen.getByText('1 item left')).toBeInTheDocument();
    expect(rows()[1]).toHaveAttribute('data-completed');

    await user.click(box('Buy milk'));
    await waitFor(() => expect(box('Buy milk')).not.toBeChecked());
    expect(bodyOf(fetch, 2)).toEqual({ completed: false });
    expect(screen.getByText('2 items left')).toBeInTheDocument();
  });

  it('disables the checkbox while saving and does not change it early', async () => {
    const patch = deferred();
    const { fetch, user } = await renderApp(ok([todo(1, 'Buy milk')]), patch.promise);
    await screen.findByText('Buy milk');

    await user.click(box('Buy milk'));
    // Base UI checkbox is a span[role=checkbox]: disabled is exposed as aria-disabled.
    expect(box('Buy milk')).toHaveAttribute('aria-disabled', 'true');
    expect(box('Buy milk')).not.toBeChecked();
    await user.click(box('Buy milk'));
    expect(calls(fetch)).toHaveLength(2);

    patch.resolve(ok(todo(1, 'Buy milk', { completed: true })));
    await waitFor(() => expect(box('Buy milk')).toBeChecked());
    expect(box('Buy milk')).not.toHaveAttribute('aria-disabled');
  });

  it('keeps the saved value and shows a row message when saving fails', async () => {
    const { user } = await renderApp(ok([todo(1, 'Buy milk')]), { status: 500, body: {} });
    await screen.findByText('Buy milk');
    await user.click(box('Buy milk'));
    expect(await within(rows()[0]).findByRole('alert')).toHaveTextContent(
      "Couldn't save — please try again.",
    );
    expect(box('Buy milk')).not.toBeChecked();
  });

  it('removes a todo that no longer exists and says so above the list', async () => {
    const { user } = await renderApp(ok([todo(2, 'Call mom'), todo(1, 'Buy milk')]), {
      status: 404,
      body: { detail: 'Todo 1 not found' },
    });
    await screen.findByText('Buy milk');
    await user.click(box('Buy milk'));
    expect(await screen.findByRole('alert')).toHaveTextContent('This todo no longer exists.');
    expect(screen.queryByText('Buy milk')).not.toBeInTheDocument();
    expect(screen.getByText('1 item left')).toBeInTheDocument();
  });
});

describe('US5 — filter the list', () => {
  const filter = (name) => within(screen.getByRole('group', { name: 'Filter todos' })).getByRole('button', { name });
  const titles = () => screen.queryAllByRole('checkbox').map((c) => c.getAttribute('aria-label'));
  const three = () =>
    ok([todo(3, 'Walk dog'), todo(2, 'Call mom', { completed: true }), todo(1, 'Buy milk')]);

  it('shows All by default and each filter its subset', async () => {
    const { user } = await renderApp(three());
    await screen.findByText('Walk dog');
    expect(filter('All')).toHaveAttribute('aria-pressed', 'true');
    expect(titles()).toEqual(['Walk dog', 'Call mom', 'Buy milk']);

    await user.click(filter('Active'));
    expect(filter('Active')).toHaveAttribute('aria-pressed', 'true');
    expect(filter('All')).toHaveAttribute('aria-pressed', 'false');
    expect(titles()).toEqual(['Walk dog', 'Buy milk']);

    await user.click(filter('Completed'));
    expect(titles()).toEqual(['Call mom']);

    await user.click(filter('All'));
    expect(titles()).toHaveLength(3);
  });

  it('drops a todo from Active once it is completed', async () => {
    const { user } = await renderApp(three(), ok(todo(1, 'Buy milk', { completed: true })));
    await screen.findByText('Walk dog');
    await user.click(filter('Active'));
    await user.click(screen.getByRole('checkbox', { name: 'Buy milk' }));
    await waitFor(() => expect(titles()).toEqual(['Walk dog']));
  });

  it('shows filter-specific empty messages', async () => {
    const { user } = await renderApp(ok([todo(1, 'Buy milk', { completed: true })]));
    await screen.findByText('Buy milk');
    await user.click(filter('Active'));
    expect(screen.getByText('No active todos.')).toBeInTheDocument();
    await user.click(filter('Completed'));
    expect(titles()).toEqual(['Buy milk']);
  });

  it('shows the Completed empty message and still adds while filtered', async () => {
    const { user } = await renderApp(ok([todo(1, 'Buy milk')]), ok(todo(2, 'Call mom'), 201));
    await screen.findByText('Buy milk');
    await user.click(filter('Completed'));
    expect(screen.getByText('No completed todos yet.')).toBeInTheDocument();

    await user.type(input(), 'Call mom{Enter}');
    await screen.findByText('2 items left');
    expect(screen.queryByText('Call mom')).not.toBeInTheDocument();
    await user.click(filter('All'));
    expect(titles()).toEqual(['Call mom', 'Buy milk']);
  });
});

describe('004 — logging in', () => {
  const unauthorized = { status: 401, body: { detail: 'Not authenticated' } };

  it('shows the Log in card, and no list, when nobody is logged in', async () => {
    stubFetch(unauthorized);
    render(<App />);
    expect(await screen.findByRole('heading', { name: 'Log in' })).toBeInTheDocument();
    expect(screen.queryByRole('textbox', { name: 'New todo' })).not.toBeInTheDocument();
  });

  it('logs in, loads the list fresh and focuses the New todo input', async () => {
    const fetch = stubFetch(unauthorized, ok(ANA), ok([todo(1, 'Buy milk')]));
    const user = userEvent.setup();
    render(<App />);
    await user.type(await screen.findByLabelText('Email'), 'ana@example.com');
    await user.type(screen.getByLabelText('Password'), 'correct horse{Enter}');
    expect(await screen.findByText('Buy milk')).toBeInTheDocument();
    expect(fetch.mock.calls[1][0]).toBe('/auth/login');
    expect(fetch.mock.calls[2][0]).toBe('/todos');
    await waitFor(() => expect(input()).toHaveFocus());
  });

  it('goes back to Log in with "Please log in again." when a todo request gets 401', async () => {
    const { user } = await renderApp(ok([todo(1, 'Buy milk')]), unauthorized);
    await screen.findByText('Buy milk');
    await user.click(screen.getByRole('checkbox', { name: 'Buy milk' }));
    expect(await screen.findByRole('heading', { name: 'Log in' })).toBeInTheDocument();
    expect(screen.getByRole('alert')).toHaveTextContent('Please log in again.');
    expect(screen.queryByText('Buy milk')).not.toBeInTheDocument();
  });

  it('goes back to Log in when the list load gets 401', async () => {
    stubFetch(ok(ANA), unauthorized);
    render(<App />);
    expect(await screen.findByText('Please log in again.')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Log in' })).toBeInTheDocument();
  });

  it('offers "Try again" when the server cannot be reached', async () => {
    stubFetch('network', ok(ANA), ok([]));
    const user = userEvent.setup();
    render(<App />);
    expect(await screen.findByText("Couldn't reach PyTodo.")).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByText(/Nothing to do yet/)).toBeInTheDocument();
  });
});

describe('004 — logging out', () => {
  it('shows the user name in the account bar', async () => {
    await renderApp(ok([]));
    expect(screen.getByText('Signed in as', { exact: false })).toHaveTextContent('Signed in as Ana');
    expect(screen.getByRole('button', { name: 'Log out' })).toBeInTheDocument();
  });

  it.each([
    ['succeeds', { status: 204 }],
    ['fails', 'network'],
  ])('logs out when the request %s, with Email focused and no todos left', async (_, answer) => {
    const { fetch, user } = await renderApp(ok([todo(1, 'Buy milk')]), answer);
    await screen.findByText('Buy milk');
    await user.click(screen.getByRole('button', { name: 'Log out' }));
    expect(await screen.findByRole('heading', { name: 'Log in' })).toBeInTheDocument();
    await waitFor(() => expect(screen.getByLabelText('Email')).toHaveFocus());
    expect(screen.queryByText('Buy milk')).not.toBeInTheDocument();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    expect(calls(fetch)[1][0]).toBe('/auth/logout');
  });
});
