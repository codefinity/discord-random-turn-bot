"""SQLAlchemy ORM classes for the tables in adapters/driven/sqlite/dbscript.sql.

dbscript.sql creates the tables, not SQLAlchemy, so these classes must match
it. They belong to this adapter: the core's Round entity knows nothing of
them, and unit_of_work.py copies between the two.
"""

from sqlalchemy import BigInteger, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class TurnRecord(Base):
    __tablename__ = "turns"

    round_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("rounds.round_id"), primary_key=True
    )
    member_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    position: Mapped[int]
    done: Mapped[bool]
    # picked_at is filled in by the database's default, so it is not mapped.


class RoundRecord(Base):
    __tablename__ = "rounds"

    round_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    guild_id: Mapped[int] = mapped_column(BigInteger)
    voice_channel_id: Mapped[int] = mapped_column(BigInteger)
    # started_at is filled in by the database's default, so it is not mapped.

    turns: Mapped[list[TurnRecord]] = relationship(
        order_by=TurnRecord.position,
        # A turn taken off the list is deleted (Start over).
        cascade="all, delete-orphan",
        # Load the turns with the round: an async session cannot load them later.
        lazy="selectin",
    )
