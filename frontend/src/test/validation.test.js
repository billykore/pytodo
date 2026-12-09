import { describe, expect, it } from 'vitest';
import { emailError, nameError, passwordError } from '../validation.js';

describe('nameError', () => {
  it.each([
    ['', 'Name is required.'],
    ['x'.repeat(100), ''],
    ['x'.repeat(101), 'Name can be at most 100 characters.'],
  ])('%j → %j', (name, message) => expect(nameError(name)).toBe(message));
});

describe('emailError', () => {
  it.each(['ana@example.com', 'a.b@sub.example.co', 'a'.repeat(242) + '@example.com'])(
    'accepts %s',
    (email) => expect(emailError(email)).toBe(''),
  );

  it.each([
    '',
    'ana@',
    '@example.com',
    'ana.example.com',
    'ana@@example.com',
    'ana@example',
    'ana@.example.com',
    'ana@example.com.',
    'an a@example.com',
  ])('rejects %j', (email) => expect(emailError(email)).toBe('Enter a valid email address.'));

  it('limits the length to 254', () => {
    expect(emailError('a'.repeat(243) + '@example.com')).toBe(
      'Email can be at most 254 characters.',
    );
  });
});

describe('passwordError', () => {
  it.each([
    ['1234567', 'Password must be at least 8 characters.'],
    ['12345678', ''],
    ['        ', ''],
    ['😀'.repeat(8), ''],
    ['x'.repeat(128), ''],
    ['x'.repeat(129), 'Password can be at most 128 characters.'],
  ])('%j → %j', (password, message) => expect(passwordError(password)).toBe(message));
});
