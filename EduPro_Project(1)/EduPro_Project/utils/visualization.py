"""
utils/visualization.py
------------------------
Centralized Plotly chart builders. Every Streamlit page imports from here
so styling stays consistent and logic isn't duplicated across pages.
Every function is defensive against empty DataFrames (returns an
empty-state figure with an annotation rather than crashing).
"""

from __future__ import annotations

from typing import Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

TEMPLATE = "plotly_white"
COLOR_SEQUENCE = px.colors.qualitative.Set2


def _empty_state_figure(message: str = "No data available for the current filter selection.") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text=message, xref="paper", yref="paper", x=0.5, y=0.5,
        showarrow=False, font=dict(size=16, color="gray"),
    )
    fig.update_layout(template=TEMPLATE, xaxis_visible=False, yaxis_visible=False, height=350)
    return fig


def bar_chart(df: pd.DataFrame, x: str, y: str, title: str, orientation: str = "v",
              color: Optional[str] = None, top_n: Optional[int] = None) -> go.Figure:
    if df.empty:
        return _empty_state_figure()
    data = df.copy()
    if top_n:
        data = data.sort_values(y if orientation == "v" else x, ascending=False).head(top_n)
    if orientation == "h":
        fig = px.bar(data, x=y, y=x, orientation="h", title=title, color=color,
                     color_discrete_sequence=COLOR_SEQUENCE, template=TEMPLATE)
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
    else:
        fig = px.bar(data, x=x, y=y, title=title, color=color,
                     color_discrete_sequence=COLOR_SEQUENCE, template=TEMPLATE)
    return fig


def scatter_plot(df: pd.DataFrame, x: str, y: str, title: str, color: Optional[str] = None,
                  size: Optional[str] = None, hover_name: Optional[str] = None,
                  trendline: Optional[str] = None) -> go.Figure:
    if df.empty:
        return _empty_state_figure()
    kwargs = dict(x=x, y=y, title=title, color=color, size=size, hover_name=hover_name,
                  color_discrete_sequence=COLOR_SEQUENCE, template=TEMPLATE)
    if trendline:
        kwargs["trendline"] = trendline
    fig = px.scatter(df, **kwargs)
    return fig


def histogram(df: pd.DataFrame, x: str, title: str, nbins: int = 20,
              color: Optional[str] = None) -> go.Figure:
    if df.empty:
        return _empty_state_figure()
    fig = px.histogram(df, x=x, nbins=nbins, title=title, color=color,
                        color_discrete_sequence=COLOR_SEQUENCE, template=TEMPLATE)
    return fig


def box_plot(df: pd.DataFrame, x: str, y: str, title: str, color: Optional[str] = None) -> go.Figure:
    if df.empty:
        return _empty_state_figure()
    fig = px.box(df, x=x, y=y, title=title, color=color,
                 color_discrete_sequence=COLOR_SEQUENCE, template=TEMPLATE)
    return fig


def violin_plot(df: pd.DataFrame, x: str, y: str, title: str, color: Optional[str] = None) -> go.Figure:
    if df.empty:
        return _empty_state_figure()
    fig = px.violin(df, x=x, y=y, title=title, color=color, box=True,
                     color_discrete_sequence=COLOR_SEQUENCE, template=TEMPLATE)
    return fig


def line_chart(df: pd.DataFrame, x: str, y: str, title: str, color: Optional[str] = None) -> go.Figure:
    if df.empty:
        return _empty_state_figure()
    fig = px.line(df, x=x, y=y, title=title, color=color, markers=True,
                  color_discrete_sequence=COLOR_SEQUENCE, template=TEMPLATE)
    return fig


def heatmap(pivot_df: pd.DataFrame, title: str, color_scale: str = "RdYlGn") -> go.Figure:
    if pivot_df.empty:
        return _empty_state_figure()
    fig = px.imshow(pivot_df, text_auto=".2f", aspect="auto", title=title,
                     color_continuous_scale=color_scale, template=TEMPLATE)
    return fig


def treemap(df: pd.DataFrame, path: list[str], values: str, title: str,
            color: Optional[str] = None) -> go.Figure:
    if df.empty:
        return _empty_state_figure()
    fig = px.treemap(df, path=path, values=values, title=title, color=color,
                      color_continuous_scale="RdYlGn", template=TEMPLATE)
    return fig


def radar_chart(categories: list[str], values: list[float], title: str) -> go.Figure:
    if not categories or not values:
        return _empty_state_figure()
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=values + [values[0]], theta=categories + [categories[0]],
                                   fill="toself", name=title))
    fig.update_layout(title=title, template=TEMPLATE,
                       polar=dict(radialaxis=dict(visible=True)))
    return fig


def bubble_chart(df: pd.DataFrame, x: str, y: str, size: str, title: str,
                  color: Optional[str] = None, hover_name: Optional[str] = None) -> go.Figure:
    if df.empty:
        return _empty_state_figure()
    fig = px.scatter(df, x=x, y=y, size=size, color=color, hover_name=hover_name,
                      title=title, size_max=40, color_discrete_sequence=COLOR_SEQUENCE,
                      template=TEMPLATE)
    return fig


def correlation_matrix_heatmap(corr_df: pd.DataFrame, title: str = "Correlation Matrix") -> go.Figure:
    if corr_df.empty:
        return _empty_state_figure()
    fig = px.imshow(corr_df, text_auto=".2f", aspect="auto", title=title,
                     color_continuous_scale="RdBu_r", zmin=-1, zmax=1, template=TEMPLATE)
    return fig


def quadrant_scatter(df: pd.DataFrame, x: str, y: str, quadrant_col: str, title: str,
                      hover_name: Optional[str] = None) -> go.Figure:
    """Scatter plot colored by performance quadrant, with median reference lines."""
    if df.empty:
        return _empty_state_figure()
    fig = px.scatter(df, x=x, y=y, color=quadrant_col, hover_name=hover_name, title=title,
                      color_discrete_sequence=COLOR_SEQUENCE, template=TEMPLATE)
    x_median = df[x].median()
    y_median = df[y].median()
    fig.add_vline(x=x_median, line_dash="dash", line_color="gray")
    fig.add_hline(y=y_median, line_dash="dash", line_color="gray")
    return fig
