import streamlit as st

from services.llm import ConversationAgent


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

    def show_discussion_history(self):
        for message in self.conversation_agent.get_conversation_history():
            with st.chat_message(message["role"]):
                st.markdown(message["text"])

    def run(self):
        self.show_sidebar()
        self.show_discussion_history()
        text_interaction = st.chat_input("Ask Shine anything...")
        if text_interaction:
            with st.chat_message("user"):
                st.markdown(text_interaction)
            answer = self.conversation_agent.ask_llm(text_interaction=text_interaction)
            with st.chat_message("assistant"):
                st.markdown(answer)


if __name__ == "__main__":
    user_interface = UserInterface()
    user_interface.run()
