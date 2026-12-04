import streamlit as st

import config
from services.errors import ServiceError
from views.charts import make_coverage_chart, make_globe


class DashboardView:
    def __init__(self, conversation_agent, language, texts):
        self.conversation_agent = conversation_agent
        self.language = language
        self.texts = texts

    @staticmethod
    def get_country_code():
        if "country" not in st.session_state:
            st.session_state.country = config.DEFAULT_COUNTRY
        return st.session_state.country

    @staticmethod
    def select_from_globe():
        points = st.session_state.globe["selection"]["points"]
        if points and points[0]["location"] in config.COUNTRIES:
            st.session_state.country = points[0]["location"]

    def show_country_picker(self, country_code):
        st.caption(self.texts["click_globe"])
        st.plotly_chart(
            make_globe(selected_code=country_code),
            key="globe",
            on_select=self.select_from_globe,
            selection_mode="points",
            config={"displayModeBar": False},
        )
        columns = st.columns(2)
        for index, (code, country) in enumerate(config.COUNTRIES.items()):
            column = columns[index % 2]
            button_type = "primary" if code == country_code else "secondary"
            if column.button(f"{country['flag']} {country['name']}", key=f"country_{code}", type=button_type, width="stretch"):
                st.session_state.country = code
                st.rerun()

    @staticmethod
    def make_source_link(article):
        return f"[{article['outlet']} · {article['date']}]({article['link']})"

    def show_topic(self, topic, dashboard):
        with st.container(border=True):
            st.markdown(f"#### {topic['title']}")
            st.caption(self.texts["covered_by"].format(
                outlets=len(topic["outlets"]),
                total=len(dashboard["outlets"]),
                articles=topic["article_count"],
            ))
            st.markdown(topic["summary"])
            st.markdown(f"**{self.texts['points_of_view']}**")
            for point_of_view in topic["points_of_view"]:
                links = [self.make_source_link(article) for article in point_of_view["articles"]]
                st.markdown(f"- **{point_of_view['outlet']}**: {point_of_view['view']} {' '.join(links)}")
            if topic["missing_outlets"]:
                st.caption(self.texts["not_covered_by"].format(outlets=", ".join(topic["missing_outlets"])))
            else:
                st.caption(self.texts["covered_by_all"])
            with st.expander(self.texts["sources"].format(count=topic["article_count"])):
                for article in topic["articles"]:
                    st.markdown(f"- [{article['title']}]({article['link']}) · {article['outlet']} · {article['date']}")

    def show_dashboard(self, dashboard):
        title_column, refresh_column, brief_column = st.columns([2, 1, 2])
        title_column.subheader(f"{dashboard['flag']} {dashboard['name']}")
        title_column.caption(self.texts["updated"].format(tokens=dashboard["tokens"]))
        if refresh_column.button(self.texts["refresh"], width="stretch"):
            st.session_state.refresh_dashboard = True
            st.rerun()
        if not dashboard["topics"]:
            st.warning(self.texts["no_articles"])
            return
        if brief_column.button(self.texts["prepare_brief"], type="primary", width="stretch"):
            with st.spinner(self.texts["preparing_brief"]):
                self.conversation_agent.prepare_country_brief(
                    country_code=dashboard["country_code"],
                    language_name=self.language["name"],
                )
            st.rerun()
        # The stats row is counted by our code, not by the model
        first, second, third = st.columns(3)
        first.metric(self.texts["articles_read"], dashboard["article_count"])
        second.metric(self.texts["outlets_reached"], f"{dashboard['outlets_reached']} / {len(dashboard['outlets'])}")
        third.metric(self.texts["last_refresh"], dashboard["built_at"])
        st.markdown(f"**{self.texts['coverage_chart']}**")
        st.plotly_chart(make_coverage_chart(dashboard["topics"]), config={"displayModeBar": False})
        st.caption(self.texts["coverage_note"])
        for topic in dashboard["topics"]:
            self.show_topic(topic, dashboard)
        with st.expander(self.texts["outlets_table"]):
            st.dataframe(dashboard["outlets"], hide_index=True, width="stretch")

    def show(self):
        country_code = self.get_country_code()
        globe_column, dashboard_column = st.columns([2, 3])
        with globe_column:
            self.show_country_picker(country_code)
        with dashboard_column:
            refresh = st.session_state.pop("refresh_dashboard", False)
            outlet_count = len(config.COUNTRIES[country_code]["outlets"])
            try:
                with st.spinner(self.texts["loading_dashboard"].format(count=outlet_count)):
                    dashboard = self.conversation_agent.get_dashboard(
                        country_code=country_code,
                        language_name=self.language["name"],
                        refresh=refresh,
                    )
                self.show_dashboard(dashboard)
            except ServiceError as error:
                st.error(str(error))
