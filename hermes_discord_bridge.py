"""
Hermes <-> Discord Bridge

Listens for messages in a Discord channel, forwards them to the
Hermes agent's HTTP API, and posts the reply back into Discord.

Setup:
    pip install discord.py requests python-dotenv

Environment variables (set these in Coolify or a local .env file):
    DISCORD_BOT_TOKEN   - the bot token from the Discord Developer Portal
    HERMES_API_URL      - full URL to Hermes's chat/completion endpoint
    HERMES_API_KEY      - (optional) API key/auth token for Hermes, if required
    ALLOWED_CHANNEL_ID  - (optional) restrict the bot to one channel ID
"""

import os
import logging

import discord
import requests
from dotenv import load_dotenv

load_dotenv()

DISCORD_BOT_TOKEN = os.environ["DISCORD_BOT_TOKEN"]
HERMES_API_URL = os.environ["HERMES_API_URL"]
HERMES_API_KEY = os.environ.get("HERMES_API_KEY")  # optional
ALLOWED_CHANNEL_ID = os.environ.get("ALLOWED_CHANNEL_ID")  # optional, as string

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("hermes-bridge")

intents = discord.Intents.default()
intents.message_content = True  # requires "Message Content Intent" enabled in the Dev Portal

client = discord.Client(intents=intents)


def ask_hermes(prompt: str) -> str:
    """
    Send the user's message to Hermes and return its reply as plain text.
    Adjust the payload/response parsing below to match Hermes's actual API shape.
    """
    headers = {"Content-Type": "application/json"}
    if HERMES_API_KEY:
        headers["Authorization"] = f"Bearer {HERMES_API_KEY}"

    payload = {
        "messages": [
            {"role": "user", "content": prompt}
        ]
    }

    try:
        response = requests.post(HERMES_API_URL, json=payload, headers=headers, timeout=60)
        response.raise_for_status()
        data = response.json()

        # NOTE: adjust this line to match Hermes's actual response format.
        # Common shapes: data["reply"], data["content"], data["choices"][0]["message"]["content"]
        return data.get("reply") or data.get("content") or str(data)

    except requests.exceptions.RequestException as e:
        log.error(f"Hermes API call failed: {e}")
        return "⚠️ Sorry, I couldn't reach Hermes right now."


@client.event
async def on_ready():
    log.info(f"Logged in as {client.user} (id: {client.user.id})")


@client.event
async def on_message(message: discord.Message):
    # Ignore the bot's own messages
    if message.author == client.user:
        return

    # Optionally restrict to a single channel
    if ALLOWED_CHANNEL_ID and str(message.channel.id) != ALLOWED_CHANNEL_ID:
        return

    async with message.channel.typing():
        reply = ask_hermes(message.content)

    # Discord has a 2000-character limit per message; split if needed
    for chunk in [reply[i:i + 1900] for i in range(0, len(reply), 1900)]:
        await message.channel.send(chunk)


if __name__ == "__main__":
    client.run(DISCORD_BOT_TOKEN)
