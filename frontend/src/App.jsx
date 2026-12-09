import { useCallback, useEffect, useState } from 'react';
import { Button } from '@/components/ui/button';
import { Empty, EmptyContent, EmptyDescription } from '@/components/ui/empty';
import { getCurrentUser, logIn, logOut, signUp } from './api.js';
import AccountBar from './components/AccountBar.jsx';
import AuthScreen from './components/AuthScreen.jsx';
import TodoScreen from './components/TodoScreen.jsx';

const SESSION_ENDED = 'Please log in again.';

/**
 * The PyTodo page. Asks the server who is logged in, then shows either the auth screen or
 * the todo screen (contracts/ui-contract.md "Which screen is shown"). There is no routing:
 * everything lives at "/".
 */
export default function App() {
  // status: 'checking' | 'anonymous' | 'signed-in' | 'unreachable'
  const [auth, setAuth] = useState({ status: 'checking', user: null, notice: '' });
  const [checkKey, setCheckKey] = useState(0); // bump to ask the server again

  useEffect(() => {
    let ignore = false;
    getCurrentUser().then(
      (user) => {
        if (!ignore) setAuth({ status: 'signed-in', user, notice: '' });
      },
      (e) => {
        if (ignore) return;
        const status = e.status === 401 ? 'anonymous' : 'unreachable';
        setAuth({ status, user: null, notice: '' });
      },
    );
    return () => {
      ignore = true;
    };
  }, [checkKey]);

  const onSessionEnded = useCallback(
    () => setAuth({ status: 'anonymous', user: null, notice: SESSION_ENDED }),
    [],
  );

  async function onLogIn(email, password) {
    const user = await logIn(email, password);
    setAuth({ status: 'signed-in', user, notice: '' });
  }

  async function onSignUp(name, email, password) {
    const user = await signUp(name, email, password);
    setAuth({ status: 'signed-in', user, notice: '' });
  }

  async function onLogOut() {
    await logOut();
    setAuth({ status: 'anonymous', user: null, notice: '' });
  }

  function retry() {
    setAuth({ status: 'checking', user: null, notice: '' });
    setCheckKey((k) => k + 1);
  }

  const panel = (children) => (
    <Empty className="border border-border bg-card py-10">{children}</Empty>
  );

  let content;
  if (auth.status === 'checking') {
    content = panel(<EmptyDescription>Loading…</EmptyDescription>);
  } else if (auth.status === 'unreachable') {
    content = panel(
      <>
        <EmptyDescription>Couldn&apos;t reach PyTodo.</EmptyDescription>
        <EmptyContent>
          <Button variant="outline" className="h-10 px-4" onClick={retry}>
            Try again
          </Button>
        </EmptyContent>
      </>,
    );
  } else if (auth.status === 'anonymous') {
    content = <AuthScreen onLogIn={onLogIn} onSignUp={onSignUp} notice={auth.notice} />;
  } else {
    content = (
      <>
        <AccountBar user={auth.user} onLogOut={onLogOut} />
        <TodoScreen onSessionEnded={onSessionEnded} />
      </>
    );
  }

  return (
    <main className="mx-auto max-w-160 px-4 pt-12 pb-16 max-[480px]:pt-6">
      <h1 className="mb-6 text-[1.75rem] font-bold tracking-tight">PyTodo</h1>
      {content}
    </main>
  );
}
