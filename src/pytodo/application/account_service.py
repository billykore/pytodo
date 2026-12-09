"""Account use cases (sign-up). Depends only on the domain and ports."""

from pytodo.application.ports import PasswordHasher, TodoRepository, UserRepository
from pytodo.domain.user import User, validate_password


class AccountService:
    """Creates accounts."""

    def __init__(
        self, users: UserRepository, hasher: PasswordHasher, todos: TodoRepository
    ) -> None:
        """Create the service.

        Args:
            users: Where accounts are stored.
            hasher: Password protection.
            todos: Where todos are stored (for claiming todos from before accounts).
        """
        self._users = users
        self._hasher = hasher
        self._todos = todos

    def sign_up(self, name: str, email: str, password: str) -> User:
        """Create an account.

        The password is checked before it is hashed. Email uniqueness relies on
        ``UserRepository.add`` raising ``EmailTakenError``, so two simultaneous sign-ups with
        the same email end with exactly one winner.

        After the account is stored, every todo without an owner (from before accounts
        existed) is claimed for it (FR-017). After the first sign-up there are none left,
        so later sign-ups claim nothing. Storing the user and claiming are two transactions:
        if the process stops between them, the next sign-up claims the todos instead
        (research §7).

        Args:
            name: Name as typed; trimmed.
            email: Email as typed; trimmed and lowercased.
            password: Password as typed; not trimmed.

        Returns:
            The stored user.

        Raises:
            UserValidationError: If the name, email or password breaks a rule.
            EmailTakenError: If an account with this email already exists.
        """
        validate_password(password)
        user = self._users.add(User.register(name, email, self._hasher.hash(password)))
        if user.id is not None:
            self._todos.claim_unowned(user.id)
        return user
