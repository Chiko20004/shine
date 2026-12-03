import pytest

import config
from services.errors import ServiceError
from tests.fakes import FakeDiscordSender
from tools.discord import DiscordPublisher, split_message


def test_post_sends_the_text_to_the_webhook_without_pings():
    fake_sender = FakeDiscordSender()
    publisher = DiscordPublisher(webhook_url="https://discord.example/webhook", sender=fake_sender)

    publisher.post(text="Today's edition")

    assert fake_sender.calls[0]["url"] == "https://discord.example/webhook"
    assert fake_sender.calls[0]["json"]["content"] == "Today's edition"
    assert fake_sender.calls[0]["json"]["allowed_mentions"] == {"parse": []}


def test_a_long_edition_is_split_into_several_messages():
    fake_sender = FakeDiscordSender()
    publisher = DiscordPublisher(webhook_url="https://discord.example/webhook", sender=fake_sender)
    long_text = "\n".join(["A line of the newspaper." * 4] * 60)

    publisher.post(text=long_text)

    assert len(fake_sender.calls) > 1
    for call in fake_sender.calls:
        assert len(call["json"]["content"]) <= config.DISCORD_MAX_CHARS


def test_split_message_cuts_a_very_long_line():
    pieces = split_message("x" * 4000, max_chars=1900)

    assert [len(piece) for piece in pieces] == [1900, 1900, 200]


def test_missing_webhook_gives_a_clear_message():
    publisher = DiscordPublisher(webhook_url="", sender=FakeDiscordSender())

    with pytest.raises(ServiceError, match="DISCORD_WEBHOOK_URL is missing"):
        publisher.post(text="Hello")


def test_a_refused_post_gives_a_clear_message():
    publisher = DiscordPublisher(webhook_url="https://discord.example/webhook", sender=FakeDiscordSender(404))

    with pytest.raises(ServiceError, match="Discord refused"):
        publisher.post(text="Hello")
