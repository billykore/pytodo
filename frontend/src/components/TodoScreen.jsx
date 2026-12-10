import { useEffect, useRef, useState } from 'react';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Empty, EmptyContent, EmptyDescription } from '@/components/ui/empty';
import { ApiError, createTodo, deleteTodo, listTodos, updateTodo } from '../api.js';
import FilterBar from './FilterBar.jsx';
import NewTodoForm from './NewTodoForm.jsx';
import TodoItem from './TodoItem.jsx';

/**
 * The todo list screen for a logged-in user. Holds the list and applies a change only after
 * the server confirms it, so the screen never shows unsaved data.
 *
 * A 401 from any request means the session ended: `onSessionEnded` is called and the
 * parent replaces this screen (which discards all of its state).
 * @param {{onSessionEnded: () => void}} props
 */
export default function TodoScreen({ onSessionEnded }) {
  const [todos, setTodos] = useState([]);
  const [status, setStatus] = useState('loading'); // 'loading' | 'ready' | 'error'
  const [pendingIds, setPendingIds] = useState(() => new Set());
  const [rowErrors, setRowErrors] = useState(() => new Map());
  const [notice, setNotice] = useState(null);
  const [filter, setFilter] = useState('all'); // not remembered between visits
  const pendingRef = useRef(new Set()); // read synchronously to drop double clicks
  const newTodoRef = useRef(null);

  const [loadKey, setLoadKey] = useState(0); // bump to fetch the list again

  useEffect(() => {
    let ignore = false; // drop a response that arrives after a newer load started
    listTodos().then(
      (items) => {
        if (ignore) return;
        setTodos(items);
        setStatus('ready');
      },
      (e) => {
        if (ignore) return;
        if (e instanceof ApiError && e.status === 401) onSessionEnded();
        else setStatus('error');
      },
    );
    return () => {
      ignore = true;
    };
  }, [loadKey, onSessionEnded]);

  function reload() {
    setStatus('loading');
    setLoadKey((k) => k + 1);
  }

  function setPending(id, on) {
    if (on) pendingRef.current.add(id);
    else pendingRef.current.delete(id);
    setPendingIds(new Set(pendingRef.current));
  }

  function setRowError(id, message) {
    setRowErrors((prev) => {
      const next = new Map(prev);
      if (message) next.set(id, message);
      else next.delete(id);
      return next;
    });
  }

  /**
   * Run a request for one row. Returns true on success. A 404 removes the row and shows a
   * list notice; other failures show a message in the row.
   */
  async function runRowAction(id, request, onSuccess) {
    if (pendingRef.current.has(id)) return false;
    setNotice(null);
    setRowError(id, null);
    setPending(id, true);
    try {
      onSuccess(await request());
      return true;
    } catch (e) {
      if (!(e instanceof ApiError)) throw e;
      if (e.status === 401) {
        onSessionEnded();
      } else if (e.status === 404) {
        setTodos((ts) => ts.filter((t) => t.id !== id));
        setNotice(e.message);
      } else {
        setRowError(id, e.message);
      }
      return false;
    } finally {
      setPending(id, false);
    }
  }

  const onUpdate = (id, patch) =>
    runRowAction(
      id,
      () => updateTodo(id, patch),
      (saved) => setTodos((ts) => ts.map((t) => (t.id === id ? saved : t))),
    );

  const onDelete = (id) =>
    runRowAction(
      id,
      () => deleteTodo(id),
      () => {
        setTodos((ts) => ts.filter((t) => t.id !== id));
        newTodoRef.current?.focus(); // the focused row is gone; go back to the main input
      },
    );

  async function onAdd(title) {
    setNotice(null);
    let created;
    try {
      created = await createTodo(title);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) onSessionEnded();
      throw e;
    }
    setTodos((ts) => [created, ...ts]);
  }

  const visible = todos.filter((t) => filter === 'all' || (filter === 'active') !== t.completed);
  const emptyText = {
    all: 'Nothing to do yet — add your first todo.',
    active: 'No active todos.',
    completed: 'No completed todos yet.',
  }[filter];

  // Loading, load-failed and empty states share one Empty panel on the card surface.
  const panel = (children) => (
    <Empty className="border border-border bg-card py-10">{children}</Empty>
  );

  let content;
  if (status === 'loading') {
    content = panel(<EmptyDescription>Loading…</EmptyDescription>);
  } else if (status === 'error') {
    content = panel(
      <>
        <EmptyDescription>Couldn&apos;t load your todos.</EmptyDescription>
        <EmptyContent>
          <Button variant="outline" className="h-10 px-4" onClick={reload}>
            Try again
          </Button>
        </EmptyContent>
      </>,
    );
  } else if (visible.length === 0) {
    content = panel(<EmptyDescription>{emptyText}</EmptyDescription>);
  } else {
    content = (
      <Card className="gap-0 py-0">
        <ul>
          {visible.map((t) => (
            <TodoItem
              key={t.id}
              todo={t}
              pending={pendingIds.has(t.id)}
              error={rowErrors.get(t.id)}
              onUpdate={onUpdate}
              onDelete={onDelete}
            />
          ))}
        </ul>
      </Card>
    );
  }

  return (
    <>
      <NewTodoForm onAdd={onAdd} disabled={status !== 'ready'} inputRef={newTodoRef} />
      {status === 'ready' && (
        <FilterBar
          remaining={todos.filter((t) => !t.completed).length}
          filter={filter}
          onFilter={setFilter}
        />
      )}
      {notice && <Alert className="mb-2">{notice}</Alert>}
      {content}
    </>
  );
}
