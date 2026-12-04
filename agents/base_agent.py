import json

import config
from services.errors import ServiceError, explain_error

MAX_TURNS_MESSAGE = "I had to stop before finishing: the maximum number of steps was reached."


def load_prompt(agent_name):
    with open(f"{config.AGENT_PROMPTS_FOLDER}/{agent_name}.md", encoding="utf-8") as prompt_file:
        return prompt_file.read()


class Activity:
    def __init__(self):
        self.tool_calls = []
        self.total_tokens = 0

    def clear(self):
        self.tool_calls = []
        self.total_tokens = 0


class Tool:
    def __init__(self, name, description, parameters, function):
        self.name = name
        self.description = description
        self.parameters = parameters
        self.function = function

    def to_schema(self):
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": self.parameters,
                    "required": list(self.parameters.keys()),
                },
            },
        }


class Agent:
    def __init__(self, name, system_prompt, tools, client, activity):
        self.name = name
        self.system_prompt = system_prompt
        self.tools = {tool.name: tool for tool in tools}
        self.client = client
        self.activity = activity

    def as_tool(self, description):
        return Tool(
            name=self.name.lower().replace("-", "_"),
            description=description,
            parameters={"task": {"type": "string", "description": "What you want this agent to do, with all the details it needs."}},
            function=lambda task: self.run(task=task),
        )

    def call_model(self, messages):
        request = {
            "model": config.AGENT_MODEL,
            "messages": messages,
            "temperature": config.AGENT_TEMPERATURE,
            "max_tokens": config.AGENT_MAX_TOKENS,
            "reasoning_effort": config.AGENT_REASONING_EFFORT,
        }
        if self.tools:
            request["tools"] = [tool.to_schema() for tool in self.tools.values()]
            request["tool_choice"] = "auto"
        try:
            response = self.client.chat.completions.create(**request)
        except Exception as error:
            raise ServiceError(explain_error(error))
        if response.usage is not None:
            self.activity.total_tokens += response.usage.total_tokens
        return response.choices[0].message

    def run_tool(self, tool_call):
        tool_name = tool_call.function.name
        try:
            arguments = json.loads(tool_call.function.arguments or "{}")
        except json.JSONDecodeError:
            return "Error: the arguments are not valid JSON."
        self.activity.tool_calls.append({"agent": self.name, "tool": tool_name, "arguments": arguments})
        if tool_name not in self.tools:
            return f"Error: there is no tool called {tool_name}."
        try:
            return str(self.tools[tool_name].function(**arguments))
        except TypeError:
            return f"Error: wrong arguments for {tool_name}."

    def run(self, task, history=None):
        messages = [{"role": "system", "content": self.system_prompt}]
        messages.extend(history or [])
        messages.append({"role": "user", "content": task})
        for turn in range(config.MAX_AGENT_TURNS):
            message = self.call_model(messages)
            if not message.tool_calls:
                return message.content or ""
            messages.append({
                "role": "assistant",
                "content": message.content or "",
                "tool_calls": [
                    {
                        "id": tool_call.id,
                        "type": "function",
                        "function": {"name": tool_call.function.name, "arguments": tool_call.function.arguments},
                    }
                    for tool_call in message.tool_calls
                ],
            })
            for tool_call in message.tool_calls:
                result = self.run_tool(tool_call)
                messages.append({"role": "tool", "tool_call_id": tool_call.id, "content": result})
        return MAX_TURNS_MESSAGE
