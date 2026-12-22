"""Port for what the bot reads from Discord: who is in which voice channel."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class VoiceMember:
    """A member connected to a voice channel."""

    member_id: int
    is_bot: bool


class VoicePlatform(ABC):
    @abstractmethod
    async def voice_members(self, channel_id: int) -> tuple[VoiceMember, ...] | None:
        """Return the members connected to the voice channel, bots included.

        Returns None if the channel is not a voice channel the bot can see: it
        is a text channel, or it no longer exists.
        """

    @abstractmethod
    async def voice_channel_of(self, *, guild_id: int, member_id: int) -> int | None:
        """Return the voice channel the member is connected to in the server, or None."""
