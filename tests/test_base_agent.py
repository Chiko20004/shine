from agents.base_agent import Tool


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


def test_tool_schema_follows_json_schema():
    schema = make_weather_tool([]).to_schema()

    assert schema["type"] == "function"
    assert schema["function"]["name"] == "get_weather"
    assert schema["function"]["parameters"]["required"] == ["city"]
