import plotly.graph_objects as go

import config

SELECTED_COLOR = "#f5b700"
AVAILABLE_COLOR = "#5b8def"


def make_globe(selected_code):
    country_codes = list(config.COUNTRIES.keys())
    figure = go.Figure(go.Choropleth(
        locations=country_codes,
        locationmode="ISO-3",
        z=[1 if code == selected_code else 0 for code in country_codes],
        colorscale=[[0, AVAILABLE_COLOR], [1, SELECTED_COLOR]],
        zmin=0,
        zmax=1,
        showscale=False,
        hovertext=[f"{config.COUNTRIES[code]['flag']} {config.COUNTRIES[code]['name']}" for code in country_codes],
        hoverinfo="text",
        marker_line_color="white",
    ))
    position = config.COUNTRY_POSITIONS[selected_code]
    figure.update_geos(
        projection_type="orthographic",
        projection_rotation={"lat": position["lat"], "lon": position["lon"]},
        showocean=True,
        oceancolor="#0b1d3a",
        showland=True,
        landcolor="#2a3b55",
        showcountries=True,
        countrycolor="#46597a",
        showframe=False,
        bgcolor="rgba(0,0,0,0)",
    )
    figure.update_layout(height=380, margin={"l": 0, "r": 0, "t": 0, "b": 0}, paper_bgcolor="rgba(0,0,0,0)")
    return figure


def make_coverage_chart(topics):
    outlets = sorted({outlet for topic in topics for outlet in topic["articles_per_outlet"]})
    titles = [topic["title"] for topic in topics]
    figure = go.Figure()
    for outlet in outlets:
        figure.add_trace(go.Bar(
            name=outlet,
            y=titles,
            x=[topic["articles_per_outlet"].get(outlet, 0) for topic in topics],
            orientation="h",
        ))
    figure.update_layout(
        barmode="stack",
        height=80 + 45 * len(topics),
        margin={"l": 0, "r": 0, "t": 10, "b": 0},
        yaxis={"autorange": "reversed"},
        xaxis={"dtick": 1},
        legend={"orientation": "h", "y": -0.15},
    )
    return figure
