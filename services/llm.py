import base64
import io

from groq import Groq
from PIL import Image

import config
from agents.orchestrator import Newsroom
from services.errors import ServiceError, explain_error

OLD_IMAGE_NOTE = "[The user sent an image here earlier. It is no longer available.]"


def read_file(file_path):
    with open(file_path, encoding="utf-8") as file:
        return file.read()


class ConversationAgent:
    def __init__(self, client=None):
        if client is None:
            if not config.GROQ_API_KEY:
                raise ServiceError("GROQ_API_KEY is missing. Copy .env.example to .env and add your Groq key.")
            client = Groq(
                api_key=config.GROQ_API_KEY,
                timeout=config.REQUEST_TIMEOUT,
                max_retries=config.MAX_RETRIES,
            )
        self.client = client
        self.system_prompt = read_file(file_path=config.SYSTEM_PROMPT_PATH)
        self.voice_prompt = read_file(file_path=config.VOICE_PROMPT_PATH)
        self.conversation_history = []
        self.last_usage = None
        self.last_total_tokens = None
        self.newsroom = Newsroom(client=self.client)

    @staticmethod
    def prepare_image(image_bytes):
        try:
            image = Image.open(io.BytesIO(image_bytes))
            image = image.convert("RGB")
        except (OSError, ValueError):
            raise ServiceError("Shine cannot read this file as an image. Try a JPG or PNG photo.")
        image.thumbnail((config.IMAGE_MAX_SIZE, config.IMAGE_MAX_SIZE))
        output = io.BytesIO()
        image.save(output, format="JPEG", quality=config.IMAGE_JPEG_QUALITY)
        return output.getvalue()

    @staticmethod
    def encode_image(image_bytes):
        image_base64 = base64.b64encode(image_bytes).decode("utf-8")
        return f"data:image/jpeg;base64,{image_base64}"

    def update_conversation_history(self, role, text, image=None, tool_calls=None):
        self.conversation_history.append({"role": role, "text": text, "image": image, "tool_calls": tool_calls})

    def get_conversation_history(self):
        return self.conversation_history

    def reset(self):
        self.conversation_history = []
        self.newsroom.cancel_post()

    def get_recent_history(self):
        return self.conversation_history[-config.MAX_HISTORY_MESSAGES:]

    @staticmethod
    def find_last_image_index(messages):
        last_image_index = None
        for index, message in enumerate(messages):
            if message["image"] is not None:
                last_image_index = index
        return last_image_index

    def build_messages(self, voice_mode=False):
        recent_history = self.get_recent_history()
        last_image_index = self.find_last_image_index(recent_history)
        messages = [{"role": "system", "content": self.system_prompt}]
        if voice_mode:
            messages.append({"role": "system", "content": self.voice_prompt})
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

    def choose_model(self, voice_mode=False):
        if self.find_last_image_index(self.get_recent_history()) is not None:
            return config.VISION_MODEL
        if voice_mode:
            return config.VOICE_MODEL
        return config.TEXT_MODEL

    def build_request(self, temperature, voice_mode=False):
        model = self.choose_model(voice_mode=voice_mode)
        max_tokens = config.MAX_TOKENS
        if voice_mode:
            max_tokens = config.VOICE_MAX_TOKENS
        request = {
            "model": model,
            "messages": self.build_messages(voice_mode=voice_mode),
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if model in config.REASONING_MODELS:
            request["include_reasoning"] = False
        if model == config.VOICE_MODEL:
            request["reasoning_effort"] = config.VOICE_REASONING_EFFORT
        return request

    def ask_llm(self, text_interaction, image=None, temperature=config.TEMPERATURE):
        self.update_conversation_history(role="user", text=text_interaction, image=image)
        try:
            response = self.client.chat.completions.create(**self.build_request(temperature=temperature))
        except Exception as error:
            self.conversation_history.pop()
            raise ServiceError(explain_error(error))
        self.last_usage = response.usage
        self.last_total_tokens = response.usage.total_tokens
        answer = response.choices[0].message.content
        self.update_conversation_history(role="assistant", text=answer)
        return answer

    def ask_llm_stream(self, text_interaction, image=None, voice_mode=False):
        self.update_conversation_history(role="user", text=text_interaction, image=image)
        self.last_total_tokens = None
        answer = ""
        try:
            stream = self.client.chat.completions.create(
                **self.build_request(temperature=config.TEMPERATURE, voice_mode=voice_mode),
                stream=True,
            )
            for chunk in stream:
                if chunk.x_groq is not None and chunk.x_groq.usage is not None:
                    self.last_total_tokens = chunk.x_groq.usage.total_tokens
                if not chunk.choices:
                    continue
                text_piece = chunk.choices[0].delta.content or ""
                answer += text_piece
                yield text_piece
        except Exception as error:
            self.conversation_history.pop()
            raise ServiceError(explain_error(error))
        self.update_conversation_history(role="assistant", text=answer)

    def ask_newsroom(self, text_interaction, country_code, language_name):
        history = [
            {"role": message["role"], "content": message["text"]}
            for message in self.get_recent_history()
        ]
        self.update_conversation_history(role="user", text=text_interaction)
        try:
            answer = self.newsroom.ask(
                request=text_interaction,
                history=history,
                country_code=country_code,
                language_name=language_name,
            )
        except ServiceError:
            self.conversation_history.pop()
            raise
        self.last_total_tokens = self.newsroom.activity.total_tokens
        self.update_conversation_history(
            role="assistant",
            text=answer,
            tool_calls=self.newsroom.activity.tool_calls,
        )
        return answer

    def get_dashboard(self, country_code, language_name, refresh=False):
        return self.newsroom.get_dashboard(country_code=country_code, language_name=language_name, refresh=refresh)

    def prepare_country_brief(self, country_code, language_name):
        return self.newsroom.prepare_country_brief(country_code=country_code, language_name=language_name)

    def get_pending_post(self):
        return self.newsroom.pending_post

    def confirm_pending_post(self):
        self.newsroom.confirm_post()

    def cancel_pending_post(self):
        self.newsroom.cancel_post()
