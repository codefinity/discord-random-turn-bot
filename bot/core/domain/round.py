"""A round of turns: the people in a voice channel are picked one at a time, at random.

Nobody is picked twice in a round. When "Pick a Person" is pressed again, the
person picked last moves to Done, and someone who has not had a turn is picked.
"""

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field

# Picks one of the members waiting for a turn. Given their IDs in ascending
# order, so a test can choose predictably; the bot chooses at random.
type Chooser = Callable[[Sequence[int]], int]


@dataclass
class Round:
    """The turns handed out by one panel, to the people in one voice channel."""

    round_id: int
    guild_id: int
    voice_channel_id: int
    # The member whose turn it is, or None before the first pick and once
    # everyone present has had a turn.
    current_id: int | None = None
    # The members who have had their turn, in the order they were picked.
    done_ids: list[int] = field(default_factory=list)

    def next_turn(self, present: Iterable[int], choose: Chooser) -> int | None:
        """End the current turn, and give the next one to someone present who has not had one.

        Returns the member picked, or None if everyone present has had a turn;
        nobody's turn is current then.
        """
        if self.current_id is not None:
            self.done_ids.append(self.current_id)
            self.current_id = None

        waiting = sorted(set(present).difference(self.done_ids))
        if not waiting:
            return None
        picked = choose(waiting)
        if picked not in waiting:
            raise ValueError(f"member {picked} is not waiting for a turn")
        self.current_id = picked
        return picked

    def start_over(self) -> None:
        """Forget every turn, so that everyone can be picked again."""
        self.current_id = None
        self.done_ids.clear()
