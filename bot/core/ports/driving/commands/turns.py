"""Command ports for handing out turns: posting a panel, picking a person, starting over."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class StartRoundRequest:
    # Any ID nothing else uses. The Discord adapter passes the ID of the /turns
    # interaction, which Discord makes unique.
    round_id: int
    guild_id: int
    # Where /turns was used: a voice channel's text chat, or a text channel.
    channel_id: int
    actor_id: int


@dataclass(frozen=True)
class RoundActionRequest:
    round_id: int
    actor_id: int


class StartRoundUseCase(ABC):
    @abstractmethod
    async def execute(self, request: StartRoundRequest) -> None:
        """Start a round with nobody picked yet.

        The round picks from the voice channel whose text chat /turns was used
        in. Used anywhere else, it picks from the voice channel the actor is in.
        Raises NoVoiceChannel if there is none, or NotInVoiceChannel if the
        actor is not in that voice channel.
        """


class PickPersonUseCase(ABC):
    @abstractmethod
    async def execute(self, request: RoundActionRequest) -> None:
        """Move the person whose turn it is to Done, and pick someone else at random.

        Only people in the round's voice channel who have not had a turn, and
        are not bots, can be picked. If there is nobody left, nobody's turn is
        current. Raises UnknownRound, VoiceChannelGone, or NotInVoiceChannel if
        the actor is not in the round's voice channel.
        """


class StartOverUseCase(ABC):
    @abstractmethod
    async def execute(self, request: RoundActionRequest) -> None:
        """Clear the round's turns, so that everyone can be picked again.

        Raises UnknownRound, VoiceChannelGone or NotInVoiceChannel, like PickPerson.
        """
