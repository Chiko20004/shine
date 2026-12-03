from groq import Groq

import config


def read_file(file_path):
    with open(file_path, encoding="utf-8") as file:
        return file.read()


class ConversationAgent:
    def __init__(self, client=None):
        if client is None:
            client = Groq(api_key=config.GROQ_API_KEY)
        self.client = client
        self.system_prompt = read_file(file_path=config.SYSTEM_PROMPT_PATH)
        self.conversation_history = []
        self.last_usage = None

    def update_conversation_history(self, role, text):
        self.conversation_history.append({"role": role, "text": text})

    def get_conversation_history(self):
        return self.conversation_history

    def reset(self):
        self.conversation_history = []

    def get_recent_history(self):
        return self.conversation_history[-config.MAX_HISTORY_MESSAGES:]

    def build_messages(self):
        messages = [{"role": "system", "content": self.system_prompt}]
        for message in self.get_recent_history():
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

    def ask_llm_stream(self, text_interaction):
        self.update_conversation_history(role="user", text=text_interaction)
        stream = self.client.chat.completions.create(
            model=config.TEXT_MODEL,
            messages=self.build_messages(),
            temperature=config.TEMPERATURE,
            max_tokens=config.MAX_TOKENS,
            stream=True,
        )
        answer = ""
        for chunk in stream:
            if not chunk.choices:
                continue
            text_piece = chunk.choices[0].delta.content or ""
            answer += text_piece
            yield text_piece
        self.update_conversation_history(role="assistant", text=answer)
