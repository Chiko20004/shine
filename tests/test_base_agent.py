import config
from agents.base_agent import MAX_TURNS_MESSAGE, Activity, Agent, Tool
from tests.fakes import ScriptedGroqClient, text_reply, tool_reply


def make_weather_tool(calls):
    def get_weather(city):
        calls.append(city)
        return f"Sunny in {city}"

    return Tool(
        name="get_weather",
        description="Gives the weather in a city.",
        parameters={"city": {"type": "string", "description": "The city"}},
        function=get_weather,
    )


def make_agent(replies, tool_calls, repeat_last=False):
    client = ScriptedGroqClient(replies=replies, repeat_last=repeat_last)
    activity = Activity()
    agent = Agent(
        name="Tester",
        system_prompt="You are a test agent.",
        tools=[make_weather_tool(tool_calls)],
        client=client,
        activity=activity,
    )
    return agent, client, activity


def test_tool_schema_follows_json_schema():
    schema = make_weather_tool([]).to_schema()

    assert schema["type"] == "function"
    assert schema["function"]["name"] == "get_weather"
    assert schema["function"]["parameters"]["required"] == ["city"]


def test_the_agent_answers_directly_when_no_tool_is_needed():
    agent, client, activity = make_agent(replies=[text_reply("Hello!")], tool_calls=[])

    assert agent.run(task="Say hello") == "Hello!"
    assert activity.tool_calls == []


def test_our_code_runs_the_tool_and_sends_back_the_result():
    tool_calls = []
    agent, client, activity = make_agent(
        replies=[tool_reply("get_weather", city="Paris"), text_reply("It is sunny in Paris.")],
        tool_calls=tool_calls,
    )

    answer = agent.run(task="Weather in Paris?")

    assert answer == "It is sunny in Paris."
    assert tool_calls == ["Paris"]
    assert activity.tool_calls == [{"agent": "Tester", "tool": "get_weather", "arguments": {"city": "Paris"}}]
    tool_message = client.calls[1]["messages"][-1]
    assert tool_message == {"role": "tool", "tool_call_id": "call_get_weather", "content": "Sunny in Paris"}


def test_the_agent_asks_for_short_thinking_and_a_capped_answer():
    agent, client, activity = make_agent(replies=[text_reply("Hello!")], tool_calls=[])

    agent.run(task="Say hello")

    assert client.calls[0]["reasoning_effort"] == config.AGENT_REASONING_EFFORT
    assert client.calls[0]["max_tokens"] == config.AGENT_MAX_TOKENS


def test_the_loop_stops_at_the_maximum_number_of_turns():
    tool_calls = []
    agent, client, activity = make_agent(
        replies=[tool_reply("get_weather", city="Paris")],
        tool_calls=tool_calls,
        repeat_last=True,
    )

    answer = agent.run(task="Never stop calling tools")

    assert answer == MAX_TURNS_MESSAGE
    assert len(client.calls) == config.MAX_AGENT_TURNS


def test_an_unknown_tool_does_not_crash_the_agent():
    agent, client, activity = make_agent(
        replies=[tool_reply("delete_everything"), text_reply("Sorry, I cannot do that.")],
        tool_calls=[],
    )

    answer = agent.run(task="Delete everything")

    assert answer == "Sorry, I cannot do that."
    assert client.calls[1]["messages"][-1]["content"] == "Error: there is no tool called delete_everything."


def test_an_agent_can_be_used_as_a_tool_by_another_agent():
    agent, client, activity = make_agent(replies=[text_reply("Done.")], tool_calls=[])

    tool = agent.as_tool(description="A test agent.")

    assert tool.name == "tester"
    assert tool.function(task="Do it") == "Done."


def test_the_tokens_of_every_call_are_added_up():
    agent, client, activity = make_agent(
        replies=[tool_reply("get_weather", city="Paris"), text_reply("Sunny.")],
        tool_calls=[],
    )

    agent.run(task="Weather in Paris?")

    assert activity.total_tokens == 200
