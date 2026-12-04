import requests

import config
from services.errors import ServiceError


def split_message(text, max_chars):
    pieces = []
    current_piece = ""
    for line in text.splitlines():
        while len(line) > max_chars:
            if current_piece:
                pieces.append(current_piece)
                current_piece = ""
            pieces.append(line[:max_chars])
            line = line[max_chars:]
        if current_piece and len(current_piece) + len(line) + 1 > max_chars:
            pieces.append(current_piece)
            current_piece = line
        else:
            current_piece = f"{current_piece}\n{line}" if current_piece else line
    if current_piece:
        pieces.append(current_piece)
    return pieces


class DiscordPublisher:
    def __init__(self, webhook_url=None, sender=requests.post):
        self.webhook_url = webhook_url if webhook_url is not None else config.DISCORD_WEBHOOK_URL
        self.sender = sender

    def post(self, text):
        if not self.webhook_url:
            raise ServiceError("DISCORD_WEBHOOK_URL is missing. Add your Discord webhook URL to .env.")
        for piece in split_message(text, max_chars=config.DISCORD_MAX_CHARS):
            try:
                response = self.sender(
                    self.webhook_url,
                    json={"content": piece, "allowed_mentions": {"parse": []}},
                    timeout=config.REQUEST_TIMEOUT,
                )
            except requests.RequestException:
                raise ServiceError("Cannot reach Discord. Check your internet connection.")
            if response.status_code >= 400:
                raise ServiceError(f"Discord refused the post (error {response.status_code}). Check the webhook URL.")
