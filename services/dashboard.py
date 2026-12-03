import json
import time

import config
from services.errors import ServiceError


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
    def build_topic(topic, articles_by_id):
        articles = []
        for raw_id in topic.get("article_ids", []):
            try:
                article_id = int(str(raw_id).strip("#"))
            except ValueError:
                continue
            if article_id in articles_by_id:
                articles.append(articles_by_id[article_id])
        articles_per_outlet = {}
        for article in articles:
            articles_per_outlet[article["outlet"]] = articles_per_outlet.get(article["outlet"], 0) + 1
        return {
            "title": topic.get("title", ""),
            "summary": topic.get("summary", ""),
            "points_of_view": topic.get("points_of_view", []),
            "articles": articles,
            "article_count": len(articles),
            "outlets": sorted({article["outlet"] for article in articles}),
            "articles_per_outlet": articles_per_outlet,
        }

    def build(self, country_code, language_name):
        country = config.COUNTRIES[country_code]
        articles = self.news_desk.get_country_articles(country_code)
        dashboard = {
            "country_code": country_code,
            "name": country["name"],
            "flag": country["flag"],
            "outlets": self.news_desk.get_outlet_stats(country_code),
            "article_count": len(articles),
            "topics": [],
            "built_at": time.strftime("%H:%M"),
        }
        if not articles:
            return dashboard
        instructions = self.instructions.replace("{language}", language_name)
        instructions = instructions.replace("{max_topics}", str(config.DASHBOARD_MAX_TOPICS))
        task = f"{instructions}\n\nCountry: {country['name']}\n{self.news_desk.format_articles(articles, with_links=False)}"
        answer = self.analyst.run(task=task)
        articles_by_id = {article["id"]: article for article in articles}
        topics = [self.build_topic(topic, articles_by_id) for topic in self.read_topics(answer)]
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
                lines.append(f"- {point_of_view.get('outlet', '')}: {point_of_view.get('view', '')}")
        outlets = [outlet["outlet"] for outlet in dashboard["outlets"]]
        lines.append(f"\nOutlets read: {', '.join(outlets)}")
        return "\n".join(lines)
