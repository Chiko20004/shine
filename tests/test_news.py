import config
from tests.fakes import fake_downloader
from tools.news import DATA_WARNING, NewsDesk, find_country_code


def make_desk():
    return NewsDesk(downloader=fake_downloader)


def test_the_v0_countries_have_many_outlets():
    assert list(config.COUNTRIES.keys()) == ["USA", "FRA", "CHN", "RUS"]
    for country in config.COUNTRIES.values():
        assert len(country["outlets"]) >= 8
        for outlet in country["outlets"]:
            assert outlet["name"]
            assert outlet["url"].startswith("https://")


def test_outlets_have_no_label_only_a_name():
    for country in config.COUNTRIES.values():
        for outlet in country["outlets"]:
            assert sorted(outlet.keys()) == ["name", "url"]


def test_google_news_urls_search_one_website():
    assert config.google_news("cnews.fr", "fr", "FR") == (
        "https://news.google.com/rss/search?q=site:cnews.fr&hl=fr&gl=FR&ceid=FR:fr"
    )


def test_the_articles_of_a_country_come_from_all_its_outlets(fake_countries):
    articles = make_desk().get_country_articles("FRA")

    assert [article["outlet"] for article in articles] == ["Le Gauche", "Le Gauche", "Le Droit", "CNews"]
    assert [article["id"] for article in articles] == ["FRA-1", "FRA-2", "FRA-3", "FRA-4"]


def test_the_outlet_name_added_by_google_news_is_removed(fake_countries):
    articles = make_desk().get_country_articles("FRA")

    assert articles[3]["title"] == "Strikes: travellers stuck again"


def test_a_country_can_be_given_by_name_or_code(fake_countries):
    assert find_country_code("France") == "FRA"
    assert find_country_code("fra") == "FRA"
    assert find_country_code("Atlantis") is None


def test_read_outlet_gives_what_one_outlet_wrote(fake_countries):
    result = make_desk().read_outlet(country="France", outlet="cnews")

    assert "Strikes: travellers stuck again" in result
    assert "Le Gauche" not in result


def test_read_outlet_lists_the_outlets_when_it_is_unknown(fake_countries):
    result = make_desk().read_outlet(country="France", outlet="Le Journal")

    assert "Outlets we read here: Le Gauche, Le Droit, CNews" in result


def test_search_works_in_one_country_or_in_all(fake_countries):
    desk = make_desk()

    assert "Pension reform" in desk.search_articles(keyword="pension", country="France")
    assert "Duma" in desk.search_articles(keyword="budget", country="all")
    assert "No article" in desk.search_articles(keyword="budget", country="France")


def test_articles_are_marked_as_data_not_instructions(fake_countries):
    assert make_desk().get_country_headlines(country="France").startswith(DATA_WARNING)


def test_outlet_stats_count_the_articles(fake_countries):
    stats = make_desk().get_outlet_stats("FRA")

    assert stats[0] == {"outlet": "Le Gauche", "articles": 2}


def test_a_feed_that_fails_is_skipped(fake_countries):
    def broken_downloader(url):
        import requests
        raise requests.ConnectionError()

    assert NewsDesk(downloader=broken_downloader).get_country_articles("FRA") == []


def test_each_article_has_a_short_date(fake_countries):
    articles = make_desk().get_country_articles("FRA")

    assert articles[0]["date"] == "02 Dec 08:00"


def test_article_ids_are_different_in_each_country(fake_countries):
    desk = make_desk()

    assert desk.get_country_articles("FRA")[0]["id"] == "FRA-1"
    assert desk.get_country_articles("RUS")[0]["id"] == "RUS-1"


def test_an_article_id_becomes_a_link_to_the_source(fake_countries):
    desk = make_desk()
    desk.get_country_articles("FRA")

    text = desk.add_source_links("The government defends its reform [#FRA-3].")

    assert text == "The government defends its reform [Le Droit · 02 Dec 08:00](https://example.com/article)."


def test_an_unknown_article_id_is_removed(fake_countries):
    desk = make_desk()
    desk.get_country_articles("FRA")

    assert desk.add_source_links("A made-up point [#FRA-99].") == "A made-up point ."


def test_an_id_written_with_another_dash_still_becomes_a_link(fake_countries):
    desk = make_desk()
    desk.get_country_articles("FRA")

    text = desk.add_source_links("The government defends its reform [#FRA\u20113].")

    assert text == "The government defends its reform [Le Droit · 02 Dec 08:00](https://example.com/article)."
