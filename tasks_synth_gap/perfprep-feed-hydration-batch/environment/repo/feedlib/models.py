"""Core record types for the feed."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    user_id: str
    handle: str
    display_name: str


@dataclass(frozen=True)
class Post:
    id: str
    author_id: str
    body: str
    created_at: int
