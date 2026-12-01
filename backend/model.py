"""Adapter boundary for the future local language model."""

from typing import Literal, TypedDict


class Message(TypedDict):
    role: Literal["system", "user"]
    content: str


def generate(messages: list[Message]) -> str | None:
    """Send messages to the local generator here. None selects the demo preview."""
    return None
