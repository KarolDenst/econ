import dash
from dash import dcc, html, Input, Output
import plotly.graph_objs as go

from constants import END_YEAR, START_YEAR
from world_bank_data_store import WorldBankDataStore


data_store = WorldBankDataStore()

app = dash.Dash(__name__, serve_locally=True)
app.layout = html.Div(
    [
        dcc.Dropdown(
            id="indicator-select",
            options=[
                {"label": f"{i["name"]}, ({i["id"]})", "value": i["id"]}
                for i in data_store.indicators
            ],
            value="NY.GDP.MKTP.KD.ZG",
        ),
        dcc.Dropdown(
            id="country-select",
            options=[{"label": c, "value": c} for c in data_store.countries.keys()],
            value=["Austria"],
            multi=True,
        ),
        html.Div(
            [
                dcc.Input(
                    id="start-year",
                    type="number",
                    min=START_YEAR,
                    max=END_YEAR,
                    step=1,
                    value=2000,
                    style={"width": "100px", "marginRight": "10px"},
                ),
                dcc.Input(
                    id="end-year",
                    type="number",
                    min=START_YEAR,
                    max=END_YEAR,
                    step=1,
                    value=END_YEAR,
                    style={"width": "100px", "marginRight": "20px"},
                ),
                dcc.Checklist(
                    id="accumulated-switch",
                    options=[{"label": "Show Accumulated Value", "value": "accum"}],
                    value=["no"],
                    style={"margin": "0"},
                ),
            ],
            style={"display": "flex", "alignItems": "center", "margin": "10px 0"},
        ),
        dcc.Graph(id="plot"),
    ],
)


@app.callback(
    Output("plot", "figure"),
    Input("country-select", "value"),
    Input("start-year", "value"),
    Input("end-year", "value"),
    Input("indicator-select", "value"),
    Input("accumulated-switch", "value"),
)
def update_plot(selected_countries, start_year, end_year, indicator_code, accum_switch):
    fig = go.Figure()
    if not selected_countries or not indicator_code:
        return fig

    raw = data_store.get_data(
        indicator_code, selected_countries, start=START_YEAR, end=END_YEAR
    )
    if raw is None or raw.empty:
        print("No data found for the selected parameters.")
        return fig

    pivot_data = raw.pivot_table(index="year", columns="country", values=indicator_code)
    pivot_data.index = pivot_data.index.astype(int)

    for c in selected_countries:
        if c in pivot_data.columns:
            segment = pivot_data.loc[start_year:end_year, c]
            if segment.notna().any():
                if "accum" in accum_switch:
                    acc_growth = (1 + segment / 100).cumprod() - 1
                    y = acc_growth * 100
                    name = f"{c} (Accumulated)"
                else:
                    y = segment
                    name = f"{c} (Annual)"
                fig.add_trace(go.Scatter(x=segment.index, y=y, mode="lines", name=name))

    indicator_name = data_store.get_indicator_name(indicator_code)
    fig.update_layout(
        xaxis_title="Year",
        yaxis_title=f"{'Accumulated ' if 'accum' in accum_switch else ''}{indicator_name}",
        title_text=f"{'Accumulated ' if 'accum' in accum_switch else ''}{indicator_name} from {start_year} to {end_year}",
    )
    return fig


if __name__ == "__main__":
    app.run(debug=True)
