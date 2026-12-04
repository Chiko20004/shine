from agents.orchestrator import WAITING_MESSAGE, Newsroom
from tests.fakes import (
    FAKE_DASHBOARD_JSON,
    FakeDiscordSender,
    ScriptedGroqClient,
    fake_downloader,
    text_reply,
    tool_reply,
)
from tools.discord import DiscordPublisher
from tools.news import NewsDesk

BRIEF = "**🇫🇷 France: today's brief**\n**Pension reform and strikes**: unions strike."


def make_newsroom(replies):
    client = ScriptedGroqClient(replies=replies)
    sender = FakeDiscordSender()
    newsroom = Newsroom(
        client=client,
        news_desk=NewsDesk(downloader=fake_downloader),
        publisher=DiscordPublisher(webhook_url="https://discord.example/webhook", sender=sender),
    )
    return newsroom, client, sender


def test_the_orchestrator_delegates_to_the_specialists(fake_countries):
    newsroom, client, sender = make_newsroom(replies=[])

    assert list(newsroom.orchestrator.tools) == ["reporter", "analyst", "prepare_discord_brief"]
    assert list(newsroom.reporter.tools) == ["read_outlet", "search_articles"]
    assert list(newsroom.analyst.tools) == ["get_country_headlines"]
    assert list(newsroom.editor.tools) == []


def test_each_agent_has_its_own_prompt(fake_countries):
    newsroom, client, sender = make_newsroom(replies=[])
    agents = [newsroom.orchestrator, newsroom.reporter, newsroom.analyst, newsroom.editor]

    assert len({agent.system_prompt for agent in agents}) == 4


def test_what_did_cnews_write_today(fake_countries):
    newsroom, client, sender = make_newsroom(replies=[
        tool_reply("reporter", task="What did CNews write today in France?"),
        tool_reply("read_outlet", country="France", outlet="CNews"),
        text_reply("CNews: Strikes: travellers stuck again."),
        text_reply("Today CNews wrote about travellers stuck by the strikes."),
    ])

    answer = newsroom.ask(request="What did CNews write today?", history=[], country_code="FRA", language_name="English")

    assert "CNews" in answer
    used_tools = [(event["agent"], event["tool"]) for event in newsroom.activity.tool_calls]
    assert used_tools == [("Orchestrator", "reporter"), ("Reporter", "read_outlet")]
    read_outlet_result = client.calls[2]["messages"][-1]["content"]
    assert "Strikes: travellers stuck again" in read_outlet_result


def test_the_chat_answer_links_each_point_to_its_article(fake_countries):
    newsroom, client, sender = make_newsroom(replies=[
        tool_reply("reporter", task="What did Le Droit write today in France?"),
        tool_reply("read_outlet", country="France", outlet="Le Droit"),
        text_reply("Le Droit (02 Dec 08:00): the government defends its reform [#FRA-3]."),
        text_reply("Le Droit says the reform is necessary [#FRA-3]."),
    ])

    answer = newsroom.ask(request="What did Le Droit write?", history=[], country_code="FRA", language_name="English")

    assert answer == "Le Droit says the reform is necessary [Le Droit · 02 Dec 08:00](https://example.com/article)."
    read_outlet_result = client.calls[2]["messages"][-1]["content"]
    assert "[#FRA-3] [Le Droit] (02 Dec 08:00)" in read_outlet_result


def test_the_selected_country_and_language_are_given_to_the_orchestrator(fake_countries):
    newsroom, client, sender = make_newsroom(replies=[text_reply("Hello!")])

    newsroom.ask(request="Hello", history=[], country_code="RUS", language_name="French")

    task = client.calls[0]["messages"][-1]["content"]
    assert task.startswith("[Country selected on the globe: Russia. Language: French. Today is ")


def test_the_dashboard_is_kept_until_refresh(fake_countries):
    newsroom, client, sender = make_newsroom(replies=[text_reply(FAKE_DASHBOARD_JSON), text_reply(FAKE_DASHBOARD_JSON)])

    first = newsroom.get_dashboard(country_code="FRA", language_name="English")
    second = newsroom.get_dashboard(country_code="FRA", language_name="English")
    newsroom.get_dashboard(country_code="FRA", language_name="English", refresh=True)

    assert first is second
    assert len(client.calls) == 2
    assert first["tokens"] == 100


def test_the_brief_waits_for_the_users_confirmation(fake_countries):
    newsroom, client, sender = make_newsroom(replies=[text_reply(FAKE_DASHBOARD_JSON), text_reply(BRIEF)])

    text = newsroom.prepare_country_brief(country_code="FRA", language_name="English")

    assert text == BRIEF
    assert newsroom.pending_post == {"country_code": "FRA", "text": BRIEF}
    assert sender.calls == []
    editor_task = client.calls[1]["messages"][-1]["content"]
    assert "Topic: Pension reform and strikes" in editor_task


def test_discord_is_posted_only_after_confirm(fake_countries):
    newsroom, client, sender = make_newsroom(replies=[text_reply(FAKE_DASHBOARD_JSON), text_reply(BRIEF)])
    newsroom.prepare_country_brief(country_code="FRA", language_name="English")

    newsroom.confirm_post()

    assert sender.calls[0]["json"]["content"] == BRIEF
    assert newsroom.pending_post is None


def test_cancel_posts_nothing(fake_countries):
    newsroom, client, sender = make_newsroom(replies=[text_reply(FAKE_DASHBOARD_JSON), text_reply(BRIEF)])
    newsroom.prepare_country_brief(country_code="FRA", language_name="English")

    newsroom.cancel_post()
    newsroom.confirm_post()

    assert sender.calls == []


def test_asking_in_the_chat_only_prepares_the_brief(fake_countries):
    newsroom, client, sender = make_newsroom(replies=[
        tool_reply("prepare_discord_brief", country="France"),
        text_reply(FAKE_DASHBOARD_JSON),
        text_reply(BRIEF),
        text_reply("The France brief is waiting for your confirmation."),
    ])

    newsroom.ask(request="Send the France brief to Discord", history=[], country_code="FRA", language_name="English")

    assert sender.calls == []
    assert newsroom.pending_post["text"] == BRIEF
    assert client.calls[-1]["messages"][-1]["content"] == WAITING_MESSAGE


def test_no_agent_has_a_tool_that_posts_directly(fake_countries):
    newsroom, client, sender = make_newsroom(replies=[])
    agents = [newsroom.orchestrator, newsroom.reporter, newsroom.analyst, newsroom.editor]

    for agent in agents:
        for tool_name in agent.tools:
            assert not tool_name.startswith("post")
