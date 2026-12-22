# Features of the BOT

## 1. Post a panel
A member types `/turns`. The bot posts a panel that picks from the people in a voice channel:

- used in a voice channel's text chat, it picks from that voice channel;
- used in a text channel, it picks from the voice channel the member is in.

The member must be in that voice channel. Otherwise the bot refuses, in a reply only they can see.

The panel has a **Picked** section (whose turn it is) and a **Done** section (who has had a turn), and two buttons: **Pick a Person** and **Start over**. A new panel has nobody picked and nobody done.

Each panel is its own round: two panels for the same voice channel keep separate turns.

## 2. Pick a Person
When someone clicks **Pick a Person**:

a. The person in **Picked**, if any, moves to **Done**.
b. The bot picks, at random, one of the people in the voice channel who is not in **Done**, and shows them in **Picked**.
c. Someone in **Done** is never picked again in this round, even if they leave and rejoin.
d. Bots in the voice channel are never picked.
e. Someone who joins the voice channel during the round can be picked.
f. When everyone in the voice channel has had a turn, nobody is picked. The panel says so, and points to **Start over**.

**Done** lists people in the order they were picked. Members appear as mentions, which Discord shows as their names without notifying them.

## 3. Start over
**Start over** clears **Picked** and **Done**, so that everyone can be picked again.

## Who can use the panel
Only the people in the panel's voice channel can click its buttons. Anyone else gets a refusal only they can see.

## Restarts
The rounds are stored in the database, so a panel keeps working after the bot restarts.

## Defaults chosen when building, not yet confirmed by the user
- How the panel is posted (the `/turns` command, and which voice channel it picks from).
- Who may click the buttons (only the people in the voice channel).
- That bots are never picked.
- That **Start over** exists, and what the panel shows when nobody is left.

## Open questions
- Should the bot notify (ping) the person it picks? It doesn't: Discord sends no notification when a message is edited, so a ping would mean posting a new message for each pick.
- Should someone who leaves the voice channel while it is their turn be skipped, or stay in **Picked** until the next click? Today they stay, and move to **Done** on the next click.
