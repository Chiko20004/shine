from agents.base_agent import Agent, Tool, load_prompt


def create_analyst(client, activity, news_desk):
    get_country_headlines = Tool(
        name="get_country_headlines",
        description="Gives today's headlines of every outlet we read in a country, with each outlet's point of view.",
        parameters={"country": {"type": "string", "description": "The country, for example 'France'."}},
        function=news_desk.get_country_headlines,
    )
    return Agent(
        name="Analyst",
        system_prompt=load_prompt("analyst"),
        tools=[get_country_headlines],
        client=client,
        activity=activity,
    )
