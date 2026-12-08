import { useEffect, useRef, useState } from 'react';
import { formatTime } from '../format.js';
import { titleError } from './NewTodoForm.jsx';

export const DESCRIPTION_MAX = 2000;

/**
 * One row of the list: completion toggle, inline edit and inline delete confirmation.
 * @param {{todo: object, pending: boolean, error?: string,
 *          onUpdate: (id: number, patch: object) => Promise<boolean>,
 *          onDelete: (id: number) => Promise<boolean>}} props
 *   Both callbacks resolve `true` once the server saved the change.
 */
export default function TodoItem({ todo, pending, error, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const noRef = useRef(null);
  const deleteButtonRef = useRef(null);
  const confirmOpened = useRef(false);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [editError, setEditError] = useState('');
  const titleRef = useRef(null);
  const editButtonRef = useRef(null);
  const returnFocus = useRef(false);

  const timeId = `todo-${todo.id}-time`;
  const classes = ['todo', todo.completed && 'completed', pending && 'pending'];

  useEffect(() => {
    if (editing) {
      titleRef.current?.focus();
    } else if (returnFocus.current) {
      returnFocus.current = false;
      editButtonRef.current?.focus();
    }
  }, [editing]);

  useEffect(() => {
    if (confirming) {
      confirmOpened.current = true;
      noRef.current?.focus();
    } else if (confirmOpened.current) {
      confirmOpened.current = false;
      deleteButtonRef.current?.focus();
    }
  }, [confirming]);

  async function confirmDelete() {
    // On success the row unmounts and App moves focus; only a failure lands back here.
    if (!(await onDelete(todo.id))) setConfirming(false);
  }

  function startEdit() {
    setTitle(todo.title);
    setDescription(todo.description ?? '');
    setEditError('');
    setEditing(true);
  }

  function stopEdit() {
    returnFocus.current = true;
    setEditing(false);
  }

  async function save(event) {
    event?.preventDefault();
    const trimmed = title.trim();
    const invalid =
      titleError(trimmed) ||
      (description.length > DESCRIPTION_MAX
        ? `Description can be at most ${DESCRIPTION_MAX} characters.`
        : '');
    setEditError(invalid);
    if (invalid) return;
    const patch = { title: trimmed, description: description.trim() ? description : null };
    if (await onUpdate(todo.id, patch)) stopEdit();
  }

  function onEditKeyDown(event) {
    if (event.key === 'Escape') {
      event.preventDefault();
      stopEdit();
    } else if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
      save(event);
    }
  }

  const rowMessage = (editError || error) && (
    <p role="alert" className="message">
      {editError || error}
    </p>
  );

  if (editing) {
    const errorId = `todo-${todo.id}-error`;
    return (
      <li className={classes.filter(Boolean).join(' ')} aria-busy={pending || undefined}>
        <form className="todo-edit" onSubmit={save} onKeyDown={onEditKeyDown} noValidate>
          <label className="visually-hidden" htmlFor={`todo-${todo.id}-title`}>
            Title
          </label>
          <input
            id={`todo-${todo.id}-title`}
            ref={titleRef}
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            aria-invalid={editError ? true : undefined}
            aria-describedby={editError || error ? errorId : undefined}
          />
          <label className="visually-hidden" htmlFor={`todo-${todo.id}-description`}>
            Description
          </label>
          <textarea
            id={`todo-${todo.id}-description`}
            placeholder="Description (optional)"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
          {rowMessage && <div id={errorId}>{rowMessage}</div>}
          <div className="todo-edit-buttons">
            <button type="button" className="btn btn-quiet" onClick={stopEdit}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={pending}>
              Save
            </button>
          </div>
        </form>
      </li>
    );
  }

  return (
    <li className={classes.filter(Boolean).join(' ')} aria-busy={pending || undefined}>
      <label className="todo-check-area">
        <input
          type="checkbox"
          className="todo-check"
          checked={todo.completed}
          onChange={() => onUpdate(todo.id, { completed: !todo.completed })}
          disabled={pending}
          aria-label={todo.title}
          aria-describedby={timeId}
        />
      </label>
      <div className="todo-body">
        {/* Mouse shortcut only; keyboard users have the Edit button. */}
        <span className="todo-title" onClick={startEdit}>
          {todo.title}
        </span>
        {todo.description && <p className="todo-desc">{todo.description}</p>}
        <time id={timeId} className="todo-time" dateTime={todo.created_at}>
          {formatTime(todo.created_at)}
        </time>
      </div>
      <div className="todo-actions">
        <button
          ref={editButtonRef}
          type="button"
          className="btn btn-quiet"
          onClick={startEdit}
          disabled={pending || confirming}
          aria-label={`Edit “${todo.title}”`}
          aria-describedby={timeId}
        >
          Edit
        </button>
        {confirming ? (
          <span
            className="confirm"
            onKeyDown={(e) => e.key === 'Escape' && setConfirming(false)}
          >
            <span className="confirm-label">Delete?</span>
            <button
              type="button"
              className="btn btn-danger"
              onClick={confirmDelete}
              disabled={pending}
            >
              Yes, delete
            </button>
            <button
              ref={noRef}
              type="button"
              className="btn btn-outline"
              onClick={() => setConfirming(false)}
            >
              No
            </button>
          </span>
        ) : (
          <button
            ref={deleteButtonRef}
            type="button"
            className="btn btn-quiet"
            onClick={() => setConfirming(true)}
            disabled={pending}
            aria-label={`Delete “${todo.title}”`}
            aria-describedby={timeId}
          >
            Delete
          </button>
        )}
      </div>
      {rowMessage}
    </li>
  );
}
