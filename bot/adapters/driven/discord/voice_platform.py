"""Reads who is in voice from discord.py's cache (driven adapter for the VoicePlatform port).

With the voice_states intent, discord.py keeps every member who is in a
voice channel in its cache, so these reads make no requests to Discord.
"""

import discord

from bot.core.ports.driven.voice_platform import VoiceMember, VoicePlatform


class DiscordVoicePlatform(VoicePlatform):
    def __init__(self, client: discord.Client) -> None:
        self._client = client

    async def voice_members(self, channel_id: int) -> tuple[VoiceMember, ...] | None:
        channel = self._client.get_channel(channel_id)
        if not isinstance(channel, discord.VoiceChannel | discord.StageChannel):
            return None
        return tuple(VoiceMember(member_id=member.id, is_bot=member.bot) for member in channel.members)

    async def voice_channel_of(self, *, guild_id: int, member_id: int) -> int | None:
        guild = self._client.get_guild(guild_id)
        member = guild.get_member(member_id) if guild is not None else None
        if member is None or member.voice is None or member.voice.channel is None:
            return None
        return member.voice.channel.id
