import base64
import io

from groq import Groq
from PIL import Image

import config

OLD_IMAGE_NOTE = "[The user sent an image here earlier. It is no longer available.]"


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

    @staticmethod
    def prepare_image(image_bytes):
        image = Image.open(io.BytesIO(image_bytes))
        image = image.convert("RGB")
        image.thumbnail((config.IMAGE_MAX_SIZE, config.IMAGE_MAX_SIZE))
        output = io.BytesIO()
        image.save(output, format="JPEG", quality=config.IMAGE_JPEG_QUALITY)
        return output.getvalue()

    @staticmethod
    def encode_image(image_bytes):
        image_base64 = base64.b64encode(image_bytes).decode("utf-8")
        return f"data:image/jpeg;base64,{image_base64}"

    def update_conversation_history(self, role, text, image=None):
        self.conversation_history.append({"role": role, "text": text, "image": image})

    def get_conversation_history(self):
        return self.conversation_history

    def reset(self):
        self.conversation_history = []

    def get_recent_history(self):
        return self.conversation_history[-config.MAX_HISTORY_MESSAGES:]

    @staticmethod
    def find_last_image_index(messages):
        last_image_index = None
        for index, message in enumerate(messages):
            if message["image"] is not None:
                last_image_index = index
        return last_image_index

    def build_messages(self):
        recent_history = self.get_recent_history()
        last_image_index = self.find_last_image_index(recent_history)
        messages = [{"role": "system", "content": self.system_prompt}]
        for index, message in enumerate(recent_history):
            if index == last_image_index:
                content = [
                    {"type": "text", "text": message["text"]},
                    {"type": "image_url", "image_url": {"url": self.encode_image(message["image"])}},
                ]
            elif message["image"] is not None:
                content = f"{message['text']}\n{OLD_IMAGE_NOTE}"
            else:
                content = message["text"]
            messages.append({"role": message["role"], "content": content})
        return messages

    def choose_model(self):
        if self.find_last_image_index(self.get_recent_history()) is not None:
            return config.VISION_MODEL
        return config.TEXT_MODEL

    def build_request(self, temperature):
        model = self.choose_model()
        request = {
            "model": model,
            "messages": self.build_messages(),
            "temperature": temperature,
            "max_tokens": config.MAX_TOKENS,
        }
        if model in config.REASONING_MODELS:
            request["include_reasoning"] = False
        return request

    def ask_llm(self, text_interaction, image=None, temperature=config.TEMPERATURE):
        self.update_conversation_history(role="user", text=text_interaction, image=image)
        response = self.client.chat.completions.create(**self.build_request(temperature=temperature))
        self.last_usage = response.usage
        answer = response.choices[0].message.content
        self.update_conversation_history(role="assistant", text=answer)
        return answer

    def ask_llm_stream(self, text_interaction, image=None):
        self.update_conversation_history(role="user", text=text_interaction, image=image)
        stream = self.client.chat.completions.create(
            **self.build_request(temperature=config.TEMPERATURE),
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
