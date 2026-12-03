from agents.base_agent import Agent, Tool, load_prompt


def create_reporter(client, activity, news_desk):
    read_outlet = Tool(
        name="read_outlet",
        description="Gives today's articles of one outlet of a country.",
        parameters={
            "country": {"type": "string", "description": "The country, for example 'France'."},
            "outlet": {"type": "string", "description": "The outlet, for example 'CNews' or 'Le Monde'."},
        },
        function=news_desk.read_outlet,
    )
    search_articles = Tool(
        name="search_articles",
        description="Finds today's articles that mention a keyword.",
        parameters={
            "keyword": {"type": "string", "description": "One short keyword, for example 'retraites' or 'Trump'."},
            "country": {"type": "string", "description": "A country, for example 'Russia', or 'all' for every country."},
        },
        function=news_desk.search_articles,
    )
    return Agent(
        name="Reporter",
        system_prompt=load_prompt("reporter"),
        tools=[read_outlet, search_articles],
        client=client,
        activity=activity,
    )
