from streamlit.testing.v1 import AppTest

import config
import services.llm
import services.stt
import services.tts
import tools.news
from tests.fakes import (
    FAKE_COUNTRIES,
    FAKE_DASHBOARD_JSON,
    FakeApiError,
    FakeDiscordSender,
    FakeElevenLabsSession,
    FakeGroqClient,
    FakeWhisperClient,
    fake_downloader,
)


def start_app(monkeypatch):
    monkeypatch.setattr(config, "GROQ_API_KEY", "fake-groq-key")
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "fake-elevenlabs-key")
    monkeypatch.setattr(config, "COUNTRIES", FAKE_COUNTRIES)
    monkeypatch.setattr(config, "COUNTRY_POSITIONS", {"FRA": {"lat": 46, "lon": 2}, "RUS": {"lat": 60, "lon": 90}})
    monkeypatch.setattr(tools.news, "download_feed", fake_downloader)
    monkeypatch.setattr(
        services.llm, "Groq", lambda **kwargs: FakeGroqClient(answer="OK", dashboard_answer=FAKE_DASHBOARD_JSON)
    )
    monkeypatch.setattr(services.stt, "Groq", lambda **kwargs: FakeWhisperClient())
    monkeypatch.setattr(services.tts, "Session", FakeElevenLabsSession)
    app = AppTest.from_file("../app.py")
    app.run(timeout=10)
    return app


def find_button(app, label):
    return [button for button in app.button if label in button.label][0]


def use_part_1_chat(app):
    app.toggle[1].set_value(False).run(timeout=10)


# --- Part 1: the chat -------------------------------------------------------

def test_three_messages_stay_displayed(monkeypatch):
    app = start_app(monkeypatch)
    use_part_1_chat(app)

    for text in ["Message 1", "Message 2", "Message 3"]:
        app.chat_input[0].set_value(text).run(timeout=10)

    assert len(app.chat_message) == 6
    assert not app.exception


def test_new_conversation_button_clears_the_chat(monkeypatch):
    app = start_app(monkeypatch)
    app.chat_input[0].set_value("Hello").run(timeout=10)

    find_button(app, "New conversation").click().run(timeout=10)

    assert len(app.chat_message) == 0


def test_previous_answer_stays_displayed_in_full(monkeypatch):
    app = start_app(monkeypatch)
    use_part_1_chat(app)

    app.chat_input[0].set_value("First question").run(timeout=10)
    app.chat_input[0].set_value("Second question").run(timeout=10)

    assert app.chat_message[1].markdown[0].value.strip() == "OK"


def test_part_1_chat_streams_the_answer(monkeypatch):
    app = start_app(monkeypatch)
    use_part_1_chat(app)

    app.chat_input[0].set_value("Hello").run(timeout=10)

    fake_client = app.session_state["conversation_agent"].client
    assert fake_client.calls[-1]["stream"] is True


def test_voice_answer_toggle_plays_the_answer(monkeypatch):
    app = start_app(monkeypatch)

    app.toggle[0].set_value(True).run(timeout=10)
    app.chat_input[0].set_value("Hello").run(timeout=10)

    assert not app.exception
    assert len(app.get("audio")) == 1


def test_the_durations_and_tokens_are_shown_after_each_answer(monkeypatch):
    app = start_app(monkeypatch)

    app.toggle[0].set_value(True).run(timeout=10)
    app.chat_input[0].set_value("Hello").run(timeout=10)

    stats = [caption.value for caption in app.caption if "total" in caption.value][0]
    assert "LLM" in stats
    assert "TTS" in stats
    assert "tokens" in stats


def test_a_missing_key_shows_a_clear_message(monkeypatch):
    monkeypatch.setattr(config, "GROQ_API_KEY", "")
    app = AppTest.from_file("../app.py")
    app.run(timeout=10)

    assert not app.exception
    assert "GROQ_API_KEY is missing" in app.error[0].value


def test_a_provider_error_shows_a_clear_message(monkeypatch):
    app = start_app(monkeypatch)
    use_part_1_chat(app)
    fake_client = app.session_state["conversation_agent"].client
    fake_client.chat.completions.error = FakeApiError(status_code=429)

    app.chat_input[0].set_value("Hello").run(timeout=10)

    assert not app.exception
    assert "quota" in app.error[0].value


def test_app_and_views_never_call_a_provider_directly():
    for file_path in ["app.py", "views/dashboard_view.py", "views/charts.py"]:
        with open(file_path, encoding="utf-8") as code_file:
            code = code_file.read()
        for provider in ["groq", "requests", "feedparser"]:
            assert f"import {provider}" not in code
            assert f"from {provider}" not in code


# --- Part 2: the country dashboard -----------------------------------------

def test_the_dashboard_of_the_default_country_is_shown(monkeypatch):
    app = start_app(monkeypatch)

    assert not app.exception
    assert app.subheader[0].value == "🇫🇷 France"
    markdown_texts = [element.value for element in app.markdown]
    assert "#### Pension reform and strikes" in markdown_texts
    assert any("**Le Droit**: A necessary reform." in text for text in markdown_texts)


def test_the_coverage_is_shown_for_each_topic(monkeypatch):
    app = start_app(monkeypatch)

    captions = [caption.value for caption in app.caption]
    assert "Covered by 3 of 3 outlets · 3 articles" in captions


def test_the_stats_row_shows_articles_outlets_and_last_refresh(monkeypatch):
    app = start_app(monkeypatch)

    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics["Articles read today"] == "4"
    assert metrics["Outlets reached"] == "3 / 3"
    assert "Last refresh" in metrics


def test_each_point_of_view_links_to_its_source(monkeypatch):
    app = start_app(monkeypatch)

    markdown_texts = [element.value for element in app.markdown]
    assert "- **Le Droit**: A necessary reform. [Le Droit · 02 Dec 08:00](https://example.com/article)" in markdown_texts


def test_the_outlets_that_skipped_a_topic_are_shown(monkeypatch):
    app = start_app(monkeypatch)

    captions = [caption.value for caption in app.caption]
    assert "Not covered by: Le Droit, CNews" in captions
    assert "Covered by every outlet we read today." in captions


def test_picking_another_country_shows_its_dashboard(monkeypatch):
    app = start_app(monkeypatch)

    find_button(app, "Russia").click().run(timeout=10)

    assert app.subheader[0].value == "🇷🇺 Russia"


def test_the_dashboard_can_be_shown_in_french(monkeypatch):
    app = start_app(monkeypatch)

    app.selectbox[0].set_value("Français").run(timeout=10)

    assert any("Traité par" in caption.value for caption in app.caption)
    fake_client = app.session_state["conversation_agent"].client
    dashboard_tasks = [call for call in fake_client.calls if "# Dashboard task" in str(call["messages"][-1]["content"])]
    assert "in French" in dashboard_tasks[-1]["messages"][-1]["content"]


def test_the_chat_knows_the_selected_country(monkeypatch):
    app = start_app(monkeypatch)
    find_button(app, "Russia").click().run(timeout=10)

    app.chat_input[0].set_value("What is new?").run(timeout=10)

    fake_client = app.session_state["conversation_agent"].client
    assert fake_client.calls[-1]["messages"][-1]["content"].startswith("[Country selected on the globe: Russia.")


def put_a_brief_in_waiting(app):
    sender = FakeDiscordSender()
    newsroom = app.session_state["conversation_agent"].newsroom
    newsroom.publisher.webhook_url = "https://discord.example/webhook"
    newsroom.publisher.sender = sender
    find_button(app, "Brief to Discord").click().run(timeout=10)
    return sender


def test_the_brief_shows_a_confirmation_card_with_the_exact_text(monkeypatch):
    app = start_app(monkeypatch)

    sender = put_a_brief_in_waiting(app)

    assert any("Confirmation needed" in element.value for element in app.markdown)
    assert app.code[0].value == "OK"
    assert sender.calls == []


def test_confirm_posts_the_brief_on_discord(monkeypatch):
    app = start_app(monkeypatch)
    sender = put_a_brief_in_waiting(app)

    find_button(app, "Confirm and post").click().run(timeout=10)

    assert len(sender.calls) == 1
    assert "Posted on Discord" in app.success[0].value
    assert len(app.code) == 0


def test_cancel_does_not_post(monkeypatch):
    app = start_app(monkeypatch)
    sender = put_a_brief_in_waiting(app)

    find_button(app, "Cancel").click().run(timeout=10)

    assert sender.calls == []
    assert "nothing was posted" in app.success[0].value
