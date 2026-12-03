from groq import Groq

import config


class ConversationAgent:
    def __init__(self, client=None):
        if client is None:
            client = Groq(api_key=config.GROQ_API_KEY)
        self.client = client
        self.conversation_history = []
        self.last_usage = None

    def update_conversation_history(self, role, text):
        self.conversation_history.append({"role": role, "text": text})

    def get_conversation_history(self):
        return self.conversation_history

    def reset(self):
        self.conversation_history = []

    def build_messages(self):
        messages = []
        for message in self.conversation_history:
            messages.append({"role": message["role"], "content": message["text"]})
        return messages

    def ask_llm(self, text_interaction, temperature=config.TEMPERATURE):
        self.update_conversation_history(role="user", text=text_interaction)
        response = self.client.chat.completions.create(
            model=config.TEXT_MODEL,
            messages=self.build_messages(),
            temperature=temperature,
            max_tokens=config.MAX_TOKENS,
        )
        self.last_usage = response.usage
        answer = response.choices[0].message.content
        self.update_conversation_history(role="assistant", text=answer)
        return answer