import { useEffect, useRef, useState } from 'react';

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

/**
 * The always-visible "add a todo" input. While `disabled` (list not loaded) typing still
 * works but nothing is submitted.
 * @param {{onAdd: (title: string) => Promise<void>, disabled: boolean,
 *          inputRef?: import('react').RefObject<HTMLInputElement>}} props
 *   `onAdd` rejects with an Error whose message is shown; the draft is kept on failure.
 */
export default function NewTodoForm({ onAdd, disabled, inputRef: externalRef }) {
  const [draft, setDraft] = useState('');
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const savingRef = useRef(false); // state lags a render behind; this blocks instant resubmits
  const ownRef = useRef(null);
  const inputRef = externalRef ?? ownRef;

  useEffect(() => {
    if (!disabled) inputRef.current?.focus();
  }, [disabled, inputRef]);

  async function submit(event) {
    event.preventDefault();
    if (disabled || savingRef.current) return;
    const title = draft.trim();
    const invalid = titleError(title);
    setError(invalid);
    if (invalid) return;

    // Clear at once so the next todo can be typed while this one saves.
    const submitted = draft;
    savingRef.current = true;
    setSaving(true);
    setDraft('');
    try {
      await onAdd(title);
    } catch (e) {
      setError(e.message);
      setDraft((current) => current || submitted); // restore unless something new was typed
    } finally {
      savingRef.current = false;
      setSaving(false);
      inputRef.current?.focus();
    }
  }

  return (
    <form className="new-todo-form" onSubmit={submit} noValidate>
      <div className="new-todo">
        <label htmlFor="new-todo" className="visually-hidden">
          New todo
        </label>
        <input
          id="new-todo"
          ref={inputRef}
          type="text"
          placeholder="What needs to be done?"
          autoComplete="off"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? 'new-todo-error' : undefined}
        />
        <button type="submit" className="btn btn-primary" disabled={disabled || saving}>
          Add
        </button>
      </div>
      {error && (
        <p id="new-todo-error" role="alert" className="message">
          {error}
        </p>
      )}
    </form>
  );
}
