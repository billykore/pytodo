import { useEffect, useRef, useState } from 'react';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { emailError, nameError, passwordError } from '../validation.js';

/**
 * One labelled input with its own error message underneath (contracts/ui-contract.md).
 * @param {{id: string, label: string, error?: string, hint?: string,
 *          inputRef?: import('react').RefObject<HTMLInputElement>} & object} props
 *   Remaining props go to the `Input`.
 */
function Field({ id, label, error, hint, inputRef, ...inputProps }) {
  const describedBy = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(' ');
  return (
    <div className="grid gap-1.5">
      <Label htmlFor={id}>{label}</Label>
      <Input
        id={id}
        ref={inputRef}
        className="h-10"
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy || undefined}
        {...inputProps}
      />
      {hint && (
        <p id={`${id}-hint`} className="text-xs text-muted-foreground">
          {hint}
        </p>
      )}
      {error && <Alert id={`${id}-error`}>{error}</Alert>}
    </div>
  );
}

/**
 * The Log in form. Checks for empty fields locally; server errors arrive as rejected
 * `onLogIn` promises whose `message` is shown. The password is cleared after any error.
 * @param {{onLogIn: (email: string, password: string) => Promise<void>,
 *          email: string, setEmail: (email: string) => void,
 *          emailRef: import('react').RefObject<HTMLInputElement>}} props
 */
function LogInForm({ onLogIn, email, setEmail, emailRef }) {
  const [password, setPassword] = useState('');
  const [message, setMessage] = useState('');
  const [invalidField, setInvalidField] = useState(null); // 'email' | 'password' | null
  const [pending, setPending] = useState(false);
  const passwordRef = useRef(null);

  async function submit(event) {
    event.preventDefault();
    if (pending) return;
    const trimmed = email.trim();
    if (!trimmed) {
      setMessage('Please enter your email.');
      setInvalidField('email');
      emailRef.current?.focus();
      return;
    }
    if (!password) {
      setMessage('Please enter your password.');
      setInvalidField('password');
      passwordRef.current?.focus();
      return;
    }
    setMessage('');
    setInvalidField(null);
    setPending(true);
    try {
      await onLogIn(trimmed, password);
    } catch (e) {
      setMessage(e.message);
      setPassword('');
      setPending(false);
      passwordRef.current?.focus();
    }
  }

  return (
    <form onSubmit={submit} noValidate className="grid gap-4">
      <Field
        id="login-email"
        label="Email"
        type="email"
        autoComplete="email"
        inputRef={emailRef}
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        aria-invalid={invalidField === 'email' ? true : undefined}
      />
      <Field
        id="login-password"
        label="Password"
        type="password"
        autoComplete="current-password"
        inputRef={passwordRef}
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        aria-invalid={invalidField === 'password' ? true : undefined}
      />
      {message && (
        <Alert id="login-message">
          {message}
        </Alert>
      )}
      <Button type="submit" className="h-10" disabled={pending}>
        {pending ? 'Logging in…' : 'Log in'}
      </Button>
    </form>
  );
}

/**
 * The Create an account form. Every field is checked locally on submit; server errors that
 * name a field (409, 422) show under that field, others above the button. The password is
 * cleared after any error.
 * @param {{onSignUp: (name: string, email: string, password: string) => Promise<void>,
 *          email: string, setEmail: (email: string) => void,
 *          nameRef: import('react').RefObject<HTMLInputElement>}} props
 */
function SignUpForm({ onSignUp, email, setEmail, nameRef }) {
  const [name, setName] = useState('');
  const [password, setPassword] = useState('');
  const [errors, setErrors] = useState({}); // field → message
  const [message, setMessage] = useState('');
  const [pending, setPending] = useState(false);
  const emailRef = useRef(null);
  const passwordRef = useRef(null);
  const refs = { name: nameRef, email: emailRef, password: passwordRef };

  function focusFirst(found) {
    const first = ['name', 'email', 'password'].find((f) => found[f]);
    refs[first]?.current?.focus();
  }

  async function submit(event) {
    event.preventDefault();
    if (pending) return;
    const trimmedName = name.trim();
    const trimmedEmail = email.trim();
    const found = Object.fromEntries(
      Object.entries({
        name: nameError(trimmedName),
        email: emailError(trimmedEmail),
        password: passwordError(password),
      }).filter(([, m]) => m),
    );
    setErrors(found);
    setMessage('');
    if (Object.keys(found).length) {
      if (found.password) setPassword('');
      focusFirst(found);
      return;
    }
    setPending(true);
    try {
      await onSignUp(trimmedName, trimmedEmail, password);
    } catch (e) {
      setPassword('');
      setPending(false);
      if (e.field) {
        setErrors({ [e.field]: e.message });
        focusFirst({ [e.field]: true });
      } else {
        setMessage(e.message);
        passwordRef.current?.focus();
      }
    }
  }

  return (
    <form onSubmit={submit} noValidate className="grid gap-4">
      <Field
        id="signup-name"
        label="Name"
        autoComplete="name"
        inputRef={nameRef}
        value={name}
        onChange={(e) => setName(e.target.value)}
        error={errors.name}
      />
      <Field
        id="signup-email"
        label="Email"
        type="email"
        autoComplete="email"
        inputRef={emailRef}
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        error={errors.email}
      />
      <Field
        id="signup-password"
        label="Password"
        type="password"
        autoComplete="new-password"
        hint="At least 8 characters"
        inputRef={passwordRef}
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        error={errors.password}
      />
      {message && <Alert id="signup-message">{message}</Alert>}
      <Button type="submit" className="h-10" disabled={pending}>
        {pending ? 'Creating account…' : 'Create account'}
      </Button>
    </form>
  );
}

/**
 * The screen shown when nobody is logged in: one centered card holding either the Log in
 * form (default) or the Create an account form. The typed email carries over between them.
 * @param {{onLogIn: (email: string, password: string) => Promise<void>,
 *          onSignUp: (name: string, email: string, password: string) => Promise<void>,
 *          notice?: string}} props
 *   `notice` (e.g. "Please log in again.") is shown above the form.
 */
export default function AuthScreen({ onLogIn, onSignUp, notice }) {
  const [mode, setMode] = useState('login'); // 'login' | 'signup'
  const [email, setEmail] = useState('');
  const emailRef = useRef(null);
  const nameRef = useRef(null);

  useEffect(() => {
    (mode === 'login' ? emailRef : nameRef).current?.focus();
  }, [mode]);

  const loggingIn = mode === 'login';
  return (
    <Card className="mx-auto w-full max-w-100">
      <CardHeader>
        <h2 className="text-lg font-semibold">{loggingIn ? 'Log in' : 'Create an account'}</h2>
      </CardHeader>
      <CardContent className="grid gap-4">
        {notice && loggingIn && <Alert>{notice}</Alert>}
        {loggingIn ? (
          <LogInForm onLogIn={onLogIn} email={email} setEmail={setEmail} emailRef={emailRef} />
        ) : (
          <SignUpForm onSignUp={onSignUp} email={email} setEmail={setEmail} nameRef={nameRef} />
        )}
        <Button
          type="button"
          variant="link"
          className="justify-self-center"
          onClick={() => setMode(loggingIn ? 'signup' : 'login')}
        >
          {loggingIn ? 'Create an account' : 'I already have an account'}
        </Button>
      </CardContent>
    </Card>
  );
}
