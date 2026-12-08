import { useEffect, useRef, useState } from 'react';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Checkbox } from '@/components/ui/checkbox';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { cn } from '@/lib/utils';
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
  // Rows are separated by a divider; a saving row fades (spec edge case: looks busy).
  const rowClass = cn(
    'flex flex-wrap items-start gap-x-3 gap-y-1 border-t border-border px-4 py-3 first:border-t-0',
    pending && 'opacity-60',
  );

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

  const rowMessage = (editError || error) && <Alert>{editError || error}</Alert>;

  if (editing) {
    const errorId = `todo-${todo.id}-error`;
    return (
      <li className={rowClass} aria-busy={pending || undefined}>
        <form
          className="flex basis-full flex-col gap-2"
          onSubmit={save}
          onKeyDown={onEditKeyDown}
          noValidate
        >
          <Label className="sr-only" htmlFor={`todo-${todo.id}-title`}>
            Title
          </Label>
          <Input
            id={`todo-${todo.id}-title`}
            ref={titleRef}
            type="text"
            className="h-10"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            aria-invalid={editError ? true : undefined}
            aria-describedby={editError || error ? errorId : undefined}
          />
          <Label className="sr-only" htmlFor={`todo-${todo.id}-description`}>
            Description
          </Label>
          <Textarea
            id={`todo-${todo.id}-description`}
            placeholder="Description (optional)"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
          {rowMessage && <div id={errorId}>{rowMessage}</div>}
          <div className="flex justify-end gap-2">
            <Button variant="ghost" className="h-10 px-4" onClick={stopEdit}>
              Cancel
            </Button>
            <Button type="submit" className="h-10 px-4" disabled={pending}>
              Save
            </Button>
          </div>
        </form>
      </li>
    );
  }

  return (
    <li
      className={rowClass}
      aria-busy={pending || undefined}
      data-completed={todo.completed || undefined}
    >
      {/* 40×40 hit area around the 16 px box (FR-007); at ≤480 px the title stays beside it. */}
      <label className="flex size-10 flex-none cursor-pointer items-center justify-center">
        <Checkbox
          checked={todo.completed}
          onCheckedChange={() => onUpdate(todo.id, { completed: !todo.completed })}
          disabled={pending}
          aria-label={todo.title}
          aria-describedby={timeId}
        />
      </label>
      <div className="min-w-0 flex-[1_1_200px] pt-2 max-[480px]:basis-0">
        {/* Mouse shortcut only; keyboard users have the Edit button. */}
        <span
          className={cn(
            'block cursor-text wrap-anywhere',
            todo.completed && 'text-muted-foreground line-through',
          )}
          onClick={startEdit}
        >
          {todo.title}
        </span>
        {todo.description && (
          <p className="mt-0.5 text-sm whitespace-pre-wrap text-muted-foreground wrap-anywhere">
            {todo.description}
          </p>
        )}
        <time
          id={timeId}
          className="mt-0.5 block text-xs text-muted-foreground"
          dateTime={todo.created_at}
        >
          {formatTime(todo.created_at)}
        </time>
      </div>
      <div className="ml-auto flex flex-wrap items-center gap-1 max-[480px]:ml-0 max-[480px]:basis-full max-[480px]:pl-11">
        <Button
          ref={editButtonRef}
          variant="ghost"
          className="h-10 px-3 text-muted-foreground"
          onClick={startEdit}
          disabled={pending || confirming}
          aria-label={`Edit “${todo.title}”`}
          aria-describedby={timeId}
        >
          Edit
        </Button>
        {confirming ? (
          <span
            className="inline-flex flex-wrap items-center gap-1"
            onKeyDown={(e) => e.key === 'Escape' && setConfirming(false)}
          >
            <span className="px-1 font-medium text-destructive">Delete?</span>
            <Button
              variant="destructive"
              className="h-10 px-3"
              onClick={confirmDelete}
              disabled={pending}
            >
              Yes, delete
            </Button>
            <Button ref={noRef} variant="outline" className="h-10 px-3" onClick={() => setConfirming(false)}>
              No
            </Button>
          </span>
        ) : (
          <Button
            ref={deleteButtonRef}
            variant="ghost"
            className="h-10 px-3 text-muted-foreground"
            onClick={() => setConfirming(true)}
            disabled={pending}
            aria-label={`Delete “${todo.title}”`}
            aria-describedby={timeId}
          >
            Delete
          </Button>
        )}
      </div>
      {rowMessage && <div className="ml-13 basis-full max-[480px]:ml-0">{rowMessage}</div>}
    </li>
  );
}
