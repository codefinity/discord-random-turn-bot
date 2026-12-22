-- Database schema for the random turn bot (SQLite).
--
-- Running this script again is harmless: every statement uses IF NOT EXISTS,
-- so the bot runs it each time it starts (schema.py).
--
-- Two adapters use these tables. The write side (adapters/driven/sqlalchemy/)
-- maps them with SQLAlchemy's ORM, in records.py; keep the two in step. The
-- read side (round_reader.py, next to this file) queries them in plain SQL.
--
-- Discord IDs (snowflakes) are stored as BIGINT. They fit in a signed 64-bit
-- integer, which is what both SQLite and Postgres use for BIGINT. The
-- statements are written so that Postgres also accepts them.
--
-- Discord owns members' names, and who is in which voice channel, so neither
-- is stored here (see docs/Architecture.md).

-- One row for each panel posted with /turns. Rows are kept, like the panels.
CREATE TABLE IF NOT EXISTS rounds (
    -- The ID of the /turns interaction that posted the panel. It is also in
    -- the custom IDs of the panel's buttons. NOT NULL is required: SQLite
    -- otherwise accepts NULL in a primary key not declared as INTEGER PRIMARY KEY.
    round_id          BIGINT    NOT NULL PRIMARY KEY,
    guild_id          BIGINT    NOT NULL,                     -- Discord server ID
    voice_channel_id  BIGINT    NOT NULL,                     -- the voice channel the round picks from
    started_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP  -- UTC
);

-- One row for each person picked in a round: the current turn (done is FALSE)
-- and the turns that are over (done is TRUE). "Start over" deletes them.
CREATE TABLE IF NOT EXISTS turns (
    round_id   BIGINT    NOT NULL REFERENCES rounds (round_id),
    member_id  BIGINT    NOT NULL,                            -- Discord user ID
    position   INTEGER   NOT NULL CHECK (position >= 1),      -- 1 for the first person picked, and so on
    done       BOOLEAN   NOT NULL DEFAULT FALSE,
    picked_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,  -- UTC
    -- Nobody is picked twice in a round.
    PRIMARY KEY (round_id, member_id),
    UNIQUE (round_id, position)
);

-- At most one person's turn is current in each round.
CREATE UNIQUE INDEX IF NOT EXISTS ix_turns_current
    ON turns (round_id)
    WHERE NOT done;
