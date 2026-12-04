from agents.base_agent import Agent, load_prompt


def create_editor(client, activity):
    return Agent(
        name="Editor",
        system_prompt=load_prompt("editor"),
        tools=[],
        client=client,
        activity=activity,
    )
