"""Pydantic request/response models for the HTTP API (shown in the OpenAPI docs)."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from pytodo.domain.todo import DESCRIPTION_MAX_LENGTH, TITLE_MAX_LENGTH, Todo
from pytodo.domain.user import (
    EMAIL_MAX_LENGTH,
    NAME_MAX_LENGTH,
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    User,
)

# Whitespace is stripped before the length check, so the limits apply to the trimmed title.
Title = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=TITLE_MAX_LENGTH),
]
Description = Annotated[str, StringConstraints(max_length=DESCRIPTION_MAX_LENGTH)]


class TodoCreate(BaseModel):
    """Body for creating a todo."""

    model_config = ConfigDict(extra="forbid")

    title: Title = Field(
        description="Required; surrounding whitespace is trimmed.", examples=["Buy milk"]
    )
    description: Description | None = Field(
        default=None, description="Optional details.", examples=["2 litres, semi-skimmed"]
    )


class TodoUpdate(BaseModel):
    """Body for a partial update; omitted fields are unchanged."""

    model_config = ConfigDict(extra="forbid")

    # Defaults are None only to mark "omitted"; an explicit null is rejected by the types.
    title: Title = Field(
        default=None,
        description="New title; surrounding whitespace is trimmed.",
        examples=["Buy oat milk"],  # type: ignore[assignment]
    )
    description: Description | None = Field(
        default=None,
        description="New description, or null to clear it.",
        examples=["Semi-skimmed, 2 litres"],
    )
    completed: bool = Field(
        default=None,
        description="New completion status.",
        examples=[True],  # type: ignore[assignment]
    )


class TodoResponse(BaseModel):
    """A todo as returned by the API."""

    id: int = Field(description="Unique identifier.", examples=[1])
    title: str = Field(description="Short summary of the todo.", examples=["Buy milk"])
    description: str | None = Field(
        description="Optional details.", examples=["2 litres, semi-skimmed"]
    )
    completed: bool = Field(description="Whether the todo is done.", examples=[False])
    created_at: datetime = Field(
        description="Creation time in Asia/Jakarta time (UTC+07:00).",
        examples=["2026-12-06T16:30:00+07:00"],
    )
    updated_at: datetime = Field(
        description="Last update time in Asia/Jakarta time (UTC+07:00).",
        examples=["2026-12-06T16:30:00+07:00"],
    )

    @classmethod
    def from_domain(cls, todo: Todo) -> TodoResponse:
        """Build the response model from a domain ``Todo``."""
        return cls.model_validate(todo, from_attributes=True)


class SignUpRequest(BaseModel):
    """Body for creating an account."""

    model_config = ConfigDict(extra="forbid")

    # Not stripped here: the domain trims and reports a blank name as name_required.
    name: str = Field(
        min_length=1,
        max_length=NAME_MAX_LENGTH,
        description="Display name; surrounding whitespace is trimmed.",
        examples=["Ana"],
    )
    email: str = Field(
        max_length=EMAIL_MAX_LENGTH,
        description=(
            'Trimmed and lowercased. Must contain exactly one "@", a non-empty part before it, '
            'and a domain with a "." not at either end; no spaces.'
        ),
        examples=["ana@example.com"],
    )
    password: str = Field(
        min_length=PASSWORD_MIN_LENGTH,
        max_length=PASSWORD_MAX_LENGTH,
        description="Used exactly as typed (not trimmed).",
        examples=["correct horse"],
    )


class LoginRequest(BaseModel):
    """Body for logging in."""

    model_config = ConfigDict(extra="forbid")

    email: str = Field(
        min_length=1,
        max_length=EMAIL_MAX_LENGTH,
        description="Trimmed and compared case-insensitively.",
        examples=["ana@example.com"],
    )
    password: str = Field(
        min_length=1,
        max_length=PASSWORD_MAX_LENGTH,
        description="Used exactly as typed.",
        examples=["correct horse"],
    )


class UserResponse(BaseModel):
    """An account as returned by the API. Never includes the password or its hash."""

    id: int = Field(description="Unique identifier.", examples=[1])
    name: str = Field(description="Display name.", examples=["Ana"])
    email: str = Field(description="Email address, lowercased.", examples=["ana@example.com"])
    created_at: datetime = Field(
        description="Account creation time in Asia/Jakarta time (UTC+07:00).",
        examples=["2026-12-08T16:30:00+07:00"],
    )

    @classmethod
    def from_domain(cls, user: User) -> UserResponse:
        """Build the response model from a domain ``User``."""
        return cls(id=user.id, name=user.name, email=user.email, created_at=user.created_at)


class ErrorResponse(BaseModel):
    """Error body for 401, 404 and 409 responses."""

    detail: str = Field(description="Human-readable error message.", examples=["Todo 42 not found"])


class ValidationErrorItem(BaseModel):
    """One invalid field in a 422 response."""

    loc: list[str | int] = Field(
        description='Path to the invalid field, e.g. ["body", "title"].',
        examples=[["body", "title"]],
    )
    msg: str = Field(
        description="What is wrong.", examples=["String should have at least 1 character"]
    )
    type: str = Field(description="Machine-readable error type.", examples=["string_too_short"])


class ValidationErrorResponse(BaseModel):
    """Error body for 422 responses."""

    detail: list[ValidationErrorItem] = Field(
        description="One item per invalid field.",
        examples=[
            [
                {
                    "loc": ["body", "title"],
                    "msg": "String should have at least 1 character",
                    "type": "string_too_short",
                }
            ]
        ],
    )
