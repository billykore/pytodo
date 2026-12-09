import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import App from '../App.jsx';
import { stubFetch, todo } from './setup.js';

const ok = (body, status = 200) => ({ status, body });
const ANA = { id: 1, name: 'Ana', email: 'ana@example.com', created_at: '2026-12-08T09:00:00+07:00' };

/** Render logged in: `/auth/me` answers first, then `responses` serve the todo requests. */
async function renderApp(...responses) {
  const fetch = stubFetch(ok(ANA), ...responses);
  const user = userEvent.setup();
  render(<App />);
  await screen.findByRole('list');
  return { fetch, user };
}

/** Fetch calls after the initial `/auth/me` check, i.e. the todo requests. */
const calls = (fetch) => fetch.mock.calls.slice(1);
const bodyOf = (fetch, n) => JSON.parse(calls(fetch)[n][1].body);
const titleBox = () => screen.getByRole('textbox', { name: 'Title' });
const descBox = () => screen.getByRole('textbox', { name: 'Description' });
const button = (name) => screen.getByRole('button', { name });

describe('US3 — edit a todo', () => {
  it('opens from the Edit button with the title focused and saves with Enter', async () => {
    const { fetch, user } = await renderApp(
      ok([todo(1, 'Buy milk')]),
      ok(todo(1, 'Buy oat milk', { description: '2 litres' })),
    );
    expect(button('Edit “Buy milk”')).toHaveAccessibleDescription('7 Dec 2026, 16:30 WIB');
    await user.click(button('Edit “Buy milk”'));
    expect(titleBox()).toHaveFocus();
    expect(titleBox()).toHaveValue('Buy milk');
    expect(descBox()).toHaveValue('');

    await user.type(descBox(), '2 litres');
    await user.clear(titleBox());
    await user.type(titleBox(), 'Buy oat milk{Enter}');

    expect(await screen.findByText('Buy oat milk')).toBeInTheDocument();
    expect(screen.getByText('2 litres')).toBeInTheDocument();
    expect(bodyOf(fetch, 1)).toEqual({ title: 'Buy oat milk', description: '2 litres' });
    expect(screen.queryByRole('textbox', { name: 'Title' })).not.toBeInTheDocument();
    expect(button('Edit “Buy oat milk”')).toHaveFocus();
  });

  it('opens by clicking the title and saves with the Save button, sending null for an empty description', async () => {
    const { fetch, user } = await renderApp(
      ok([todo(1, 'Buy milk', { description: 'old' })]),
      ok(todo(1, 'Buy milk')),
    );
    await user.click(screen.getByText('Buy milk'));
    await user.clear(descBox());
    await user.click(button('Save'));
    await waitFor(() => expect(screen.queryByText('old')).not.toBeInTheDocument());
    expect(bodyOf(fetch, 1)).toEqual({ title: 'Buy milk', description: null });
  });

  it('saves from the description with Ctrl/Cmd+Enter', async () => {
    const { fetch, user } = await renderApp(
      ok([todo(1, 'Buy milk')]),
      ok(todo(1, 'Buy milk', { description: 'Semi-skimmed' })),
    );
    await user.click(button('Edit “Buy milk”'));
    await user.type(descBox(), 'Semi-skimmed{Control>}{Enter}{/Control}');
    expect(await screen.findByText('Semi-skimmed')).toBeInTheDocument();
    expect(calls(fetch)).toHaveLength(2);
  });

  it.each([
    ['Escape', async (user) => user.keyboard('{Escape}')],
    ['Cancel', async (user) => user.click(button('Cancel'))],
  ])('%s restores the previous values without a request', async (_, cancel) => {
    const { fetch, user } = await renderApp(ok([todo(1, 'Buy milk', { description: 'keep' })]));
    await user.click(button('Edit “Buy milk”'));
    await user.clear(titleBox());
    await user.type(titleBox(), 'Changed');
    await cancel(user);
    expect(screen.getByText('Buy milk')).toBeInTheDocument();
    expect(screen.getByText('keep')).toBeInTheDocument();
    expect(calls(fetch)).toHaveLength(1);

    await user.click(button('Edit “Buy milk”'));
    expect(titleBox()).toHaveValue('Buy milk');
  });

  it.each([
    ['blank title', '   ', '', 'Please enter a title.'],
    ['long title', 'x'.repeat(201), '', 'Title can be at most 200 characters.'],
    ['long description', 'Buy milk', 'y'.repeat(2001), 'Description can be at most 2000 characters.'],
  ])('refuses a %s', async (_, title, description, message) => {
    const { fetch, user } = await renderApp(ok([todo(1, 'Buy milk')]));
    await user.click(button('Edit “Buy milk”'));
    await user.clear(titleBox());
    await user.click(titleBox());
    await user.paste(title);
    await user.click(descBox());
    await user.paste(description);
    await user.click(button('Save'));
    expect(screen.getByRole('alert')).toHaveTextContent(message);
    expect(titleBox()).toHaveValue(title);
    expect(calls(fetch)).toHaveLength(1);
  });

  it('stays in edit mode with the text kept when saving fails', async () => {
    const { user } = await renderApp(ok([todo(1, 'Buy milk')]), 'network');
    await user.click(button('Edit “Buy milk”'));
    await user.type(titleBox(), ' now{Enter}');
    expect(await screen.findByRole('alert')).toHaveTextContent("Couldn't save — please try again.");
    expect(titleBox()).toHaveValue('Buy milk now');
    expect(within(screen.getByRole('listitem')).getByRole('button', { name: 'Save' })).toBeEnabled();
  });
});

describe('US4 — delete a todo', () => {
  const listed = () => screen.queryAllByRole('listitem').map((li) => li.textContent);

  it('asks for confirmation with focus on No', async () => {
    const { user } = await renderApp(ok([todo(1, 'Buy milk')]));
    expect(button('Delete “Buy milk”')).toHaveAccessibleDescription('7 Dec 2026, 16:30 WIB');
    await user.click(button('Delete “Buy milk”'));
    expect(screen.getByText('Delete?')).toBeInTheDocument();
    expect(button('Yes, delete')).toBeInTheDocument();
    expect(button('No')).toHaveFocus();
  });

  it('disables Edit while the confirmation is open', async () => {
    const { user } = await renderApp(ok([todo(1, 'Buy milk')]));
    await user.click(button('Delete “Buy milk”'));
    expect(button('Edit “Buy milk”')).toBeDisabled();
    await user.click(button('No'));
    expect(button('Edit “Buy milk”')).toBeEnabled();
  });

  it.each([
    ['No', async (user) => user.click(button('No'))],
    ['Escape', async (user) => user.keyboard('{Escape}')],
  ])('%s keeps the todo without a request', async (_, cancel) => {
    const { fetch, user } = await renderApp(ok([todo(1, 'Buy milk')]));
    await user.click(button('Delete “Buy milk”'));
    await cancel(user);
    expect(screen.queryByText('Delete?')).not.toBeInTheDocument();
    expect(button('Delete “Buy milk”')).toHaveFocus();
    expect(calls(fetch)).toHaveLength(1);
  });

  it('deletes on Yes and moves focus to the new todo input', async () => {
    const { fetch, user } = await renderApp(
      ok([todo(2, 'Call mom'), todo(1, 'Buy milk')]),
      { status: 204 },
    );
    await user.click(button('Delete “Buy milk”'));
    await user.click(button('Yes, delete'));
    await waitFor(() => expect(screen.queryByText('Buy milk')).not.toBeInTheDocument());
    expect(calls(fetch)[1]).toEqual(['/todos/1', expect.objectContaining({ method: 'DELETE' })]);
    expect(listed()).toEqual([expect.stringContaining('Call mom')]);
    expect(screen.getByRole('textbox', { name: 'New todo' })).toHaveFocus();
  });

  it('removes a todo already deleted elsewhere and says so', async () => {
    const { user } = await renderApp(ok([todo(1, 'Buy milk')]), { status: 404, body: {} });
    await user.click(button('Delete “Buy milk”'));
    await user.click(button('Yes, delete'));
    expect(await screen.findByRole('alert')).toHaveTextContent('This todo no longer exists.');
    expect(screen.queryByText('Buy milk')).not.toBeInTheDocument();
  });

  it('keeps the row with a message when deleting fails', async () => {
    const { user } = await renderApp(ok([todo(1, 'Buy milk')]), { status: 500, body: {} });
    await user.click(button('Delete “Buy milk”'));
    await user.click(button('Yes, delete'));
    expect(await screen.findByRole('alert')).toHaveTextContent("Couldn't save — please try again.");
    expect(screen.getByText('Buy milk')).toBeInTheDocument();
  });
});

describe('Checkbox hit area (FR-007)', () => {
  it('toggles when the 40×40 area around the box is clicked, and by Space', async () => {
    const { fetch, user } = await renderApp(
      ok([todo(1, 'Buy milk')]),
      ok(todo(1, 'Buy milk', { completed: true })),
      ok(todo(1, 'Buy milk', { completed: false })),
    );
    const box = () => screen.getByRole('checkbox', { name: 'Buy milk' });

    await user.click(box().closest('label'));
    await waitFor(() => expect(box()).toBeChecked());
    expect(bodyOf(fetch, 1)).toEqual({ completed: true });

    box().focus();
    await user.keyboard(' ');
    await waitFor(() => expect(box()).not.toBeChecked());
    expect(bodyOf(fetch, 2)).toEqual({ completed: false });
    expect(calls(fetch)).toHaveLength(3);
  });
});
