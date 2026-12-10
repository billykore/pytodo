import { useState } from 'react';
import { Button } from '@/components/ui/button';

/**
 * "Signed in as …" with a Log out button, shown above the todo list (FR-014).
 * @param {{user: {name: string}, onLogOut: () => Promise<void>}} props
 */
export default function AccountBar({ user, onLogOut }) {
  const [pending, setPending] = useState(false);

  async function logOut() {
    setPending(true);
    try {
      await onLogOut();
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="mb-4 flex items-center justify-between gap-3">
      <p className="min-w-0 truncate text-sm text-muted-foreground" title={user.name}>
        Signed in as <strong className="font-semibold text-foreground">{user.name}</strong>
      </p>
      <Button variant="outline" className="h-10 shrink-0 px-4" onClick={logOut} disabled={pending}>
        Log out
      </Button>
    </div>
  );
}
