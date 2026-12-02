from groq import Groq

import config


class ConversationAgent:
    def __init__(self, client=None):
        if client is None:
            client = Groq(api_key=config.GROQ_API_KEY)
        self.client = client
        self.last_usage = None

    def ask_llm(self, text_interaction, temperature=config.TEMPERATURE):
        messages = [{"role": "user", "content": text_interaction}]
        response = self.client.chat.completions.create(
            model=config.TEXT_MODEL,
            messages=messages,
            temperature=temperature,
            max_tokens=config.MAX_TOKENS,
        )
        self.last_usage = response.usage
        return response.choices[0].message.content
