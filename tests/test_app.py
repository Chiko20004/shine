from streamlit.testing.v1 import AppTest

import config
import services.llm
import services.stt
import services.tts
from tests.fakes import FakeElevenLabsSession, FakeGroqClient, FakeWhisperClient


def start_app(monkeypatch):
    monkeypatch.setattr(config, "GROQ_API_KEY", "fake-groq-key")
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "fake-elevenlabs-key")
    monkeypatch.setattr(services.llm, "Groq", lambda **kwargs: FakeGroqClient(answer="OK"))
    monkeypatch.setattr(services.stt, "Groq", lambda **kwargs: FakeWhisperClient())
    monkeypatch.setattr(services.tts, "Session", FakeElevenLabsSession)
    app = AppTest.from_file("../app.py")
    app.run(timeout=10)
    return app


def test_three_messages_stay_displayed(monkeypatch):
    app = start_app(monkeypatch)

    for text in ["Message 1", "Message 2", "Message 3"]:
        app.chat_input[0].set_value(text).run(timeout=10)

    assert len(app.chat_message) == 6
    assert not app.exception


def test_new_conversation_button_clears_the_chat(monkeypatch):
    app = start_app(monkeypatch)
    app.chat_input[0].set_value("Hello").run(timeout=10)

    app.button[0].click().run(timeout=10)

    assert len(app.chat_message) == 0


def test_previous_answer_stays_displayed_in_full(monkeypatch):
    app = start_app(monkeypatch)

    app.chat_input[0].set_value("First question").run(timeout=10)
    app.chat_input[0].set_value("Second question").run(timeout=10)

    first_answer = app.chat_message[1].markdown[0].value
    assert first_answer.strip() == "OK"


def test_voice_answer_toggle_plays_the_answer(monkeypatch):
    app = start_app(monkeypatch)

    app.toggle[0].set_value(True).run(timeout=10)
    app.chat_input[0].set_value("Hello").run(timeout=10)

    assert not app.exception
    assert len(app.get("audio")) == 1


def test_the_durations_are_shown_after_each_exchange(monkeypatch):
    app = start_app(monkeypatch)

    app.toggle[0].set_value(True).run(timeout=10)
    app.chat_input[0].set_value("Hello").run(timeout=10)

    timings_text = app.caption[-1].value
    assert "LLM" in timings_text
    assert "TTS" in timings_text
    assert "total" in timings_text


def test_the_tokens_used_are_shown_after_each_answer(monkeypatch):
    app = start_app(monkeypatch)

    app.chat_input[0].set_value("Hello").run(timeout=10)

    stats = [caption.value for caption in app.caption if "tokens" in caption.value]
    assert stats == [stats[0]]
    assert "30 tokens" in stats[0]
