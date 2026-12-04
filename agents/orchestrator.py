from datetime import date

import config
from agents.analyst import create_analyst
from agents.base_agent import Activity, Agent, Tool, load_prompt
from agents.editor import create_editor
from agents.reporter import create_reporter
from services.dashboard import DashboardBuilder
from tools.discord import DiscordPublisher
from tools.news import NewsDesk, find_country_code

WAITING_MESSAGE = (
    "The brief is ready. It is NOT published yet: the user sees the exact text "
    "and must click Confirm in the interface."
)


class Newsroom:
    def __init__(self, client, news_desk=None, publisher=None):
        self.activity = Activity()
        self.pending_post = None
        self.language_name = "English"
        self.dashboards = {}
        self.news_desk = news_desk or NewsDesk()
        self.publisher = publisher or DiscordPublisher()
        self.reporter = create_reporter(client=client, activity=self.activity, news_desk=self.news_desk)
        self.analyst = create_analyst(client=client, activity=self.activity, news_desk=self.news_desk)
        self.editor = create_editor(client=client, activity=self.activity)
        self.dashboard_builder = DashboardBuilder(analyst=self.analyst, news_desk=self.news_desk)
        self.orchestrator = Agent(
            name="Orchestrator",
            system_prompt=load_prompt("orchestrator"),
            tools=[
                self.reporter.as_tool(description="Finds what an outlet wrote today, or searches articles by keyword."),
                self.analyst.as_tool(description="Finds the main topics of a country and compares the points of view of its outlets."),
                self.create_discord_tool(),
            ],
            client=client,
            activity=self.activity,
        )

    def create_discord_tool(self):
        return Tool(
            name="prepare_discord_brief",
            description=(
                "Prepares the newspaper brief of a country for the Discord channel. Nothing is posted: "
                "the user must confirm it in the interface."
            ),
            parameters={"country": {"type": "string", "description": "The country, for example 'France'."}},
            function=self.prepare_discord_brief,
        )

    def get_dashboard(self, country_code, language_name, refresh=False):
        key = (country_code, language_name)
        if refresh:
            self.news_desk.forget(country_code)
        if refresh or key not in self.dashboards:
            self.activity.clear()
            dashboard = self.dashboard_builder.build(country_code=country_code, language_name=language_name)
            dashboard["tokens"] = self.activity.total_tokens
            self.dashboards[key] = dashboard
        return self.dashboards[key]

    def prepare_country_brief(self, country_code, language_name):
        dashboard = self.get_dashboard(country_code=country_code, language_name=language_name)
        task = (
            f"Write the brief in {language_name}. Today is {date.today():%d %B %Y}.\n\n"
            f"{DashboardBuilder.to_text(dashboard)}"
        )
        text = self.editor.run(task=task)
        self.pending_post = {"country_code": country_code, "text": text}
        return text

    def prepare_discord_brief(self, country):
        country_code = find_country_code(country)
        if country_code is None:
            return f"Unknown country '{country}'."
        self.prepare_country_brief(country_code=country_code, language_name=self.language_name)
        return WAITING_MESSAGE

    def confirm_post(self):
        if self.pending_post is None:
            return
        self.publisher.post(text=self.pending_post["text"])
        self.pending_post = None

    def cancel_post(self):
        self.pending_post = None

    def ask(self, request, history, country_code, language_name):
        self.activity.clear()
        self.language_name = language_name
        country_name = config.COUNTRIES[country_code]["name"]
        task = (
            f"[Country selected on the globe: {country_name}. Language: {language_name}. "
            f"Today is {date.today():%d %B %Y}.]\n{request}"
        )
        answer = self.orchestrator.run(task=task, history=history)
        return self.news_desk.add_source_links(answer)
