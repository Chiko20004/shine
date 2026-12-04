import pytest

from agents.analyst import create_analyst
from agents.base_agent import Activity
from services.dashboard import DashboardBuilder
from services.errors import ServiceError
from tests.fakes import FAKE_DASHBOARD_JSON, ScriptedGroqClient, fake_downloader, text_reply
from tools.news import NewsDesk


def make_builder(answer):
    client = ScriptedGroqClient(replies=[text_reply(answer)])
    news_desk = NewsDesk(downloader=fake_downloader)
    analyst = create_analyst(client=client, activity=Activity(), news_desk=news_desk)
    return DashboardBuilder(analyst=analyst, news_desk=news_desk), client


def test_the_dashboard_groups_the_articles_into_topics(fake_countries):
    builder, client = make_builder(answer=FAKE_DASHBOARD_JSON)

    dashboard = builder.build(country_code="FRA", language_name="English")

    assert dashboard["name"] == "France"
    assert dashboard["article_count"] == 4
    assert [topic["title"] for topic in dashboard["topics"]] == ["Pension reform and strikes", "Elections"]


def test_coverage_is_counted_by_our_code_not_by_the_model(fake_countries):
    builder, client = make_builder(answer=FAKE_DASHBOARD_JSON)

    topic = builder.build(country_code="FRA", language_name="English")["topics"][0]

    assert topic["article_count"] == 3
    assert topic["outlets"] == ["CNews", "Le Droit", "Le Gauche"]
    assert topic["articles_per_outlet"] == {"Le Gauche": 1, "Le Droit": 1, "CNews": 1}


def test_every_point_of_view_is_kept(fake_countries):
    builder, client = make_builder(answer=FAKE_DASHBOARD_JSON)

    topic = builder.build(country_code="FRA", language_name="English")["topics"][0]

    assert [view["outlet"] for view in topic["points_of_view"]] == ["Le Gauche", "Le Droit", "CNews"]


def test_the_language_and_the_articles_are_sent_to_the_analyst(fake_countries):
    builder, client = make_builder(answer=FAKE_DASHBOARD_JSON)

    builder.build(country_code="FRA", language_name="French")

    task = client.calls[0]["messages"][-1]["content"]
    assert "Write the titles, summaries and views in French." in task
    assert "[#FRA-3] [Le Droit] (02 Dec 08:00) Pension reform is necessary" in task


def test_an_answer_that_is_not_json_gives_a_clear_message(fake_countries):
    builder, client = make_builder(answer="Sorry, here are the topics: elections, strikes.")

    with pytest.raises(ServiceError, match="could not be read"):
        builder.build(country_code="FRA", language_name="English")


def test_the_json_can_be_surrounded_by_text(fake_countries):
    builder, client = make_builder(answer=f"Here is the JSON:\n```json\n{FAKE_DASHBOARD_JSON}\n```")

    assert len(builder.build(country_code="FRA", language_name="English")["topics"]) == 2


def test_a_country_without_articles_gives_an_empty_dashboard(fake_countries):
    def broken_downloader(url):
        import requests
        raise requests.ConnectionError()

    news_desk = NewsDesk(downloader=broken_downloader)
    client = ScriptedGroqClient(replies=[])
    analyst = create_analyst(client=client, activity=Activity(), news_desk=news_desk)

    dashboard = DashboardBuilder(analyst=analyst, news_desk=news_desk).build(country_code="FRA", language_name="English")

    assert dashboard["topics"] == []
    assert client.calls == []


def test_the_dashboard_text_for_the_editor_lists_topics_and_views(fake_countries):
    builder, client = make_builder(answer=FAKE_DASHBOARD_JSON)
    dashboard = builder.build(country_code="FRA", language_name="English")

    text = DashboardBuilder.to_text(dashboard)

    assert "Topic: Pension reform and strikes (3 articles, 3 outlets)" in text
    assert "- Le Droit: A necessary reform." in text


def test_every_point_of_view_links_to_the_articles_of_its_outlet(fake_countries):
    builder, client = make_builder(answer=FAKE_DASHBOARD_JSON)

    topic = builder.build(country_code="FRA", language_name="English")["topics"][0]

    le_droit = topic["points_of_view"][1]
    assert le_droit["outlet"] == "Le Droit"
    assert [article["title"] for article in le_droit["articles"]] == ["Pension reform is necessary, says the minister"]
    assert le_droit["articles"][0]["link"] == "https://example.com/article"


def test_the_outlets_that_skipped_a_topic_are_listed(fake_countries):
    builder, client = make_builder(answer=FAKE_DASHBOARD_JSON)

    topics = builder.build(country_code="FRA", language_name="English")["topics"]

    assert topics[0]["missing_outlets"] == []
    assert topics[1]["title"] == "Elections"
    assert topics[1]["missing_outlets"] == ["Le Droit", "CNews"]


def test_the_stats_are_counted_by_our_code(fake_countries):
    builder, client = make_builder(answer=FAKE_DASHBOARD_JSON)

    dashboard = builder.build(country_code="FRA", language_name="English")

    assert dashboard["article_count"] == 4
    assert dashboard["outlets_reached"] == 3
    assert len(dashboard["built_at"]) == 5


def test_the_dashboard_text_says_who_did_not_cover_a_topic(fake_countries):
    builder, client = make_builder(answer=FAKE_DASHBOARD_JSON)

    text = DashboardBuilder.to_text(builder.build(country_code="FRA", language_name="English"))

    assert "Not covered by: Le Droit, CNews" in text
