"""Errors for requests the bot refuses because they break a business rule.

The Discord adapter turns each of these into a message for the member.
"""


class DomainError(Exception):
    """Base class for requests the bot refuses."""


class NoVoiceChannel(DomainError):
    """/turns was used outside a voice channel by a member who is not in voice,
    so there is no voice channel to pick from."""


class NotInVoiceChannel(DomainError):
    """The member is not in the voice channel the round picks from."""

    def __init__(self, voice_channel_id: int) -> None:
        super().__init__(voice_channel_id)
        self.voice_channel_id = voice_channel_id


class VoiceChannelGone(DomainError):
    """The voice channel the round picks from no longer exists, or the bot cannot see it."""


class UnknownRound(DomainError):
    """The panel's round is not in the database, for example because the database was deleted."""
