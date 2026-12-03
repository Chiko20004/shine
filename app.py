import streamlit as st

import config
from services.llm import ConversationAgent

DEFAULT_IMAGE_QUESTION = "Describe this image."


class UserInterface:
    def __init__(self):
        st.set_page_config(page_title="Shine", page_icon="✨")
        st.title("✨ Shine")
        st.caption("Shine light on the truth")
        self.conversation_agent = self.get_persistent_conversation_agent()

    @staticmethod
    def get_persistent_conversation_agent():
        if "conversation_agent" not in st.session_state:
            st.session_state.conversation_agent = ConversationAgent()
        return st.session_state.conversation_agent

    def show_sidebar(self):
        with st.sidebar:
            if st.button("New conversation"):
                self.conversation_agent.reset()
                st.rerun()

    @staticmethod
    def display_message(role, text, image=None):
        with st.chat_message(role):
            if image is not None:
                st.image(image, width=200)
            st.markdown(text)

    def show_discussion_history(self):
        for message in self.conversation_agent.get_conversation_history():
            self.display_message(role=message["role"], text=message["text"], image=message["image"])

    def handle_user_input(self, user_input):
        text_interaction = user_input.text
        image = None
        if user_input.files:
            image = ConversationAgent.prepare_image(image_bytes=user_input.files[0].getvalue())
            if not text_interaction:
                text_interaction = DEFAULT_IMAGE_QUESTION
        if not text_interaction:
            return
        self.display_message(role="user", text=text_interaction, image=image)
        with st.chat_message("assistant"):
            st.write_stream(
                self.conversation_agent.ask_llm_stream(text_interaction=text_interaction, image=image)
            )

    def run(self):
        self.show_sidebar()
        self.show_discussion_history()
        user_input = st.chat_input(
            "Ask Shine anything, or add an image...",
            accept_file=True,
            file_type=config.IMAGE_TYPES,
        )
        if user_input:
            self.handle_user_input(user_input)


if __name__ == "__main__":
    user_interface = UserInterface()
    user_interface.run()