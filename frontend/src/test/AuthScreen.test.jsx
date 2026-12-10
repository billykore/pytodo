import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { ApiError } from '../api.js';
import AuthScreen from '../components/AuthScreen.jsx';
import { deferred } from './setup.js';

function renderScreen(props = {}) {
  const onLogIn = props.onLogIn ?? vi.fn(async () => {});
  const user = userEvent.setup();
  render(<AuthScreen onLogIn={onLogIn} {...props} />);
  return { onLogIn, user };
}

const email = () => screen.getByLabelText('Email');
const password = () => screen.getByLabelText('Password');

describe('Log in form', () => {
  it('shows the heading and focuses Email', async () => {
    renderScreen();
    expect(screen.getByRole('heading', { level: 2, name: 'Log in' })).toBeInTheDocument();
    expect(password()).toHaveAttribute('type', 'password');
    await waitFor(() => expect(email()).toHaveFocus());
  });

  it('requires an email, then a password, without calling onLogIn', async () => {
    const { onLogIn, user } = renderScreen();
    await user.click(screen.getByRole('button', { name: 'Log in' }));
    expect(screen.getByRole('alert')).toHaveTextContent('Please enter your email.');
    expect(email()).toHaveAttribute('aria-invalid', 'true');

    await user.type(email(), 'ana@example.com');
    await user.click(screen.getByRole('button', { name: 'Log in' }));
    expect(screen.getByRole('alert')).toHaveTextContent('Please enter your password.');
    expect(password()).toHaveFocus();
    expect(onLogIn).not.toHaveBeenCalled();
  });

  it('submits trimmed email with Enter', async () => {
    const { onLogIn, user } = renderScreen();
    await user.type(email(), '  ana@example.com ');
    await user.type(password(), 'correct horse{Enter}');
    expect(onLogIn).toHaveBeenCalledWith('ana@example.com', 'correct horse');
  });

  it('shows a rejection, keeps the email and clears the password', async () => {
    const onLogIn = vi.fn(async () => {
      throw new ApiError(401, 'Email or password is incorrect.');
    });
    const { user } = renderScreen({ onLogIn });
    await user.type(email(), 'ana@example.com');
    await user.type(password(), 'wrong horse{Enter}');
    expect(await screen.findByRole('alert')).toHaveTextContent('Email or password is incorrect.');
    expect(email()).toHaveValue('ana@example.com');
    expect(password()).toHaveValue('');
  });

  it('is disabled and says "Logging in…" while pending', async () => {
    const pending = deferred();
    const { user } = renderScreen({ onLogIn: () => pending.promise });
    await user.type(email(), 'ana@example.com');
    await user.type(password(), 'correct horse{Enter}');
    const button = screen.getByRole('button', { name: 'Logging in…' });
    expect(button).toBeDisabled();
    pending.resolve();
  });

  it('shows a notice above the form', () => {
    renderScreen({ notice: 'Please log in again.' });
    expect(screen.getByRole('alert')).toHaveTextContent('Please log in again.');
  });
});

describe('Create an account form', () => {
  async function openSignUp(props = {}) {
    const onSignUp = props.onSignUp ?? vi.fn(async () => {});
    const ctx = renderScreen({ onSignUp, ...props });
    await ctx.user.click(screen.getByRole('button', { name: 'Create an account' }));
    return { ...ctx, onSignUp };
  }
  const name = () => screen.getByLabelText('Name');
  const submit = () => screen.getByRole('button', { name: 'Create account' });

  it('switches forms, focuses Name and carries the email over', async () => {
    const { user } = renderScreen({ onSignUp: vi.fn() });
    await user.type(email(), 'ana@example.com');
    await user.click(screen.getByRole('button', { name: 'Create an account' }));
    expect(screen.getByRole('heading', { level: 2, name: 'Create an account' })).toBeInTheDocument();
    await waitFor(() => expect(name()).toHaveFocus());
    expect(email()).toHaveValue('ana@example.com');

    await user.click(screen.getByRole('button', { name: 'I already have an account' }));
    expect(screen.getByRole('heading', { level: 2, name: 'Log in' })).toBeInTheDocument();
    expect(email()).toHaveValue('ana@example.com');
  });

  it('links the password hint', async () => {
    await openSignUp();
    expect(password()).toHaveAccessibleDescription('At least 8 characters');
  });

  it('shows each local error under its field and focuses the first', async () => {
    const { onSignUp, user } = await openSignUp();
    await user.type(email(), 'ana@example');
    await user.type(password(), 'short');
    await user.click(submit());
    expect(onSignUp).not.toHaveBeenCalled();
    expect(name()).toHaveAttribute('aria-invalid', 'true');
    expect(name()).toHaveAccessibleDescription('Name is required.');
    expect(email()).toHaveAccessibleDescription('Enter a valid email address.');
    expect(password()).toHaveAccessibleDescription(
      'At least 8 characters Password must be at least 8 characters.',
    );
    expect(name()).toHaveFocus();
    expect(password()).toHaveValue('');
  });

  it('sends trimmed name and email', async () => {
    const { onSignUp, user } = await openSignUp();
    await user.type(name(), '  Ana ');
    await user.type(email(), ' ana@example.com ');
    await user.type(password(), 'correct horse');
    await user.click(submit());
    expect(onSignUp).toHaveBeenCalledWith('Ana', 'ana@example.com', 'correct horse');
  });

  it('shows a 409 under Email and clears the password', async () => {
    const onSignUp = vi.fn(async () => {
      throw new ApiError(409, 'An account with this email already exists.', 'email');
    });
    const { user } = await openSignUp({ onSignUp });
    await user.type(name(), 'Ana');
    await user.type(email(), 'ana@example.com');
    await user.type(password(), 'correct horse');
    await user.click(submit());
    expect(await screen.findByText('An account with this email already exists.')).toBeInTheDocument();
    expect(email()).toHaveAttribute('aria-invalid', 'true');
    expect(email()).toHaveFocus();
    expect(password()).toHaveValue('');
  });

  it('says "Creating account…" while pending', async () => {
    const pending = deferred();
    const { user } = await openSignUp({ onSignUp: () => pending.promise });
    await user.type(name(), 'Ana');
    await user.type(email(), 'ana@example.com');
    await user.type(password(), 'correct horse');
    await user.click(submit());
    expect(screen.getByRole('button', { name: 'Creating account…' })).toBeDisabled();
    pending.resolve();
  });
});
