import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiError, createTodo, deleteTodo, listTodos, updateTodo } from './api.js';
import FilterBar from './components/FilterBar.jsx';
import NewTodoForm from './components/NewTodoForm.jsx';
import TodoItem from './components/TodoItem.jsx';

/**
 * The single PyTodo screen. Holds the list and applies a change only after the server
 * confirms it, so the screen never shows unsaved data.
 */
export default function App() {
  const [todos, setTodos] = useState([]);
  const [status, setStatus] = useState('loading'); // 'loading' | 'ready' | 'error'
  const [pendingIds, setPendingIds] = useState(() => new Set());
  const [rowErrors, setRowErrors] = useState(() => new Map());
  const [notice, setNotice] = useState(null);
  const [filter, setFilter] = useState('all'); // not remembered between visits
  const pendingRef = useRef(new Set()); // read synchronously to drop double clicks
  const newTodoRef = useRef(null);

  const load = useCallback(async () => {
    setStatus('loading');
    try {
      setTodos(await listTodos());
      setStatus('ready');
    } catch {
      setStatus('error');
    }
  }, []);

  useEffect(() => {
    load().then(r => r);
  }, [load]);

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
      if (e.status === 404) {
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
    const created = await createTodo(title);
    setTodos((ts) => [created, ...ts]);
  }

  const visible = todos.filter((t) => filter === 'all' || (filter === 'active') !== t.completed);
  const emptyText = {
    all: 'Nothing to do yet — add your first todo.',
    active: 'No active todos.',
    completed: 'No completed todos yet.',
  }[filter];

  let content;
  if (status === 'loading') {
    content = <p className="status">Loading…</p>;
  } else if (status === 'error') {
    content = (
      <div className="status">
        <p>Couldn&apos;t load your todos.</p>
        <button type="button" className="btn btn-outline" onClick={load}>
          Try again
        </button>
      </div>
    );
  } else if (visible.length === 0) {
    content = <p className="empty">{emptyText}</p>;
  } else {
    content = (
      <ul className="todo-list">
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
    );
  }

  return (
    <main className="app">
      <h1>PyTodo</h1>
      <NewTodoForm onAdd={onAdd} disabled={status !== 'ready'} inputRef={newTodoRef} />
      {status === 'ready' && (
        <FilterBar
          remaining={todos.filter((t) => !t.completed).length}
          filter={filter}
          onFilter={setFilter}
        />
      )}
      {notice && (
        <p role="alert" className="notice">
          {notice}
        </p>
      )}
      {content}
    </main>
  );
}
