import json
import time

import config
from services.errors import ServiceError
from tools.news import clean_article_id


def read_file(file_path):
    with open(file_path, encoding="utf-8") as file:
        return file.read()


class DashboardBuilder:
    def __init__(self, analyst, news_desk):
        self.analyst = analyst
        self.news_desk = news_desk
        self.instructions = read_file(file_path=config.DASHBOARD_PROMPT_PATH)

    @staticmethod
    def read_topics(answer):
        start = answer.find("{")
        end = answer.rfind("}")
        try:
            data = json.loads(answer[start:end + 1])
        except ValueError:
            raise ServiceError("The analyst's answer could not be read. Click Refresh to try again.")
        return data.get("topics", [])

    @staticmethod
    def build_topic(topic, articles_by_id, outlets_with_articles):
        articles = []
        for raw_id in topic.get("article_ids", []):
            article_id = clean_article_id(raw_id)
            if article_id in articles_by_id:
                articles.append(articles_by_id[article_id])
        articles_per_outlet = {}
        for article in articles:
            articles_per_outlet[article["outlet"]] = articles_per_outlet.get(article["outlet"], 0) + 1
        # Each point of view gets the articles of its outlet, so the user can open the source
        points_of_view = []
        for point_of_view in topic.get("points_of_view", []):
            outlet = point_of_view.get("outlet", "")
            points_of_view.append({
                "outlet": outlet,
                "view": point_of_view.get("view", ""),
                "articles": [article for article in articles if article["outlet"] == outlet],
            })
        outlets = sorted(articles_per_outlet.keys())
        return {
            "title": topic.get("title", ""),
            "summary": topic.get("summary", ""),
            "points_of_view": points_of_view,
            "articles": articles,
            "article_count": len(articles),
            "outlets": outlets,
            "articles_per_outlet": articles_per_outlet,
            # Outlets that published today but wrote nothing on this topic: plain counting, no opinion
            "missing_outlets": [outlet for outlet in outlets_with_articles if outlet not in outlets],
        }

    def build(self, country_code, language_name):
        country = config.COUNTRIES[country_code]
        articles = self.news_desk.get_country_articles(country_code)
        outlet_stats = self.news_desk.get_outlet_stats(country_code)
        outlets_with_articles = [outlet["outlet"] for outlet in outlet_stats if outlet["articles"] > 0]
        dashboard = {
            "country_code": country_code,
            "name": country["name"],
            "flag": country["flag"],
            "outlets": outlet_stats,
            "outlets_reached": len(outlets_with_articles),
            "article_count": len(articles),
            "topics": [],
            "built_at": time.strftime("%H:%M"),
        }
        if not articles:
            return dashboard
        instructions = self.instructions.replace("{language}", language_name)
        instructions = instructions.replace("{max_topics}", str(config.DASHBOARD_MAX_TOPICS))
        task = f"{instructions}\n\nCountry: {country['name']}\n{self.news_desk.format_articles(articles)}"
        answer = self.analyst.run(task=task)
        articles_by_id = {article["id"]: article for article in articles}
        topics = [self.build_topic(topic, articles_by_id, outlets_with_articles) for topic in self.read_topics(answer)]
        topics = [topic for topic in topics if topic["article_count"] > 0]
        dashboard["topics"] = sorted(topics, key=lambda topic: topic["article_count"], reverse=True)
        return dashboard

    @staticmethod
    def to_text(dashboard):
        lines = [f"Country: {dashboard['flag']} {dashboard['name']}"]
        for topic in dashboard["topics"]:
            lines.append(f"\nTopic: {topic['title']} ({topic['article_count']} articles, {len(topic['outlets'])} outlets)")
            lines.append(f"Summary: {topic['summary']}")
            for point_of_view in topic["points_of_view"]:
                lines.append(f"- {point_of_view['outlet']}: {point_of_view['view']}")
            if topic["missing_outlets"]:
                lines.append(f"Not covered by: {', '.join(topic['missing_outlets'])}")
        outlets = [outlet["outlet"] for outlet in dashboard["outlets"]]
        lines.append(f"\nOutlets read: {', '.join(outlets)}")
        return "\n".join(lines)
