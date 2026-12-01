"""Plotly in the harbour console grammar: slate ink, light grid, teal and sea-blue series. Registered once as the default template."""
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio

PALETTE = {
    "Completed": "#15803d", "Running": "#0284c7", "Waiting for response": "#b45309", "Requires human approval": "#6d28d9",
    "Failed": "#dc2626", "Idle": "#a3b1c2", "PCC": "#0f766e", "OPC": "#1e3a5f", "threshold": "#dc2626", "baseline": "#cbd5e1",
    "series": ["#0f766e", "#1e3a5f", "#0284c7", "#b45309", "#6d28d9", "#64748b", "#15803d", "#be185d", "#5eead4"],
    "text": "#0f1b2d", "muted": "#64748b", "grid": "#eef2f6", "axis": "#cbd5e1",
}
FONT = "Archivo, sans-serif"


def register():
    t = go.layout.Template()
    t.layout = go.Layout(
        font=dict(family=FONT, size=12, color=PALETTE["text"]),
        title=dict(font=dict(size=13, color=PALETTE["text"], weight=700), x=0, xanchor="left", y=0.98, yanchor="top"),
        colorway=PALETTE["series"], paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        margin=dict(l=12, r=12, t=58, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1, font=dict(size=11, color=PALETTE["muted"]),
                    title_text="", bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#0f1b2d", font=dict(family=FONT, size=12, color="#ffffff"), bordercolor="#0f1b2d"),
        xaxis=dict(showgrid=False, linecolor=PALETTE["axis"], linewidth=1, ticks="outside", tickcolor=PALETTE["axis"], ticklen=4,
                   tickfont=dict(size=11, color=PALETTE["muted"]), title_font=dict(size=11, color=PALETTE["muted"]), zeroline=False),
        yaxis=dict(gridcolor=PALETTE["grid"], linecolor="rgba(0,0,0,0)", tickfont=dict(size=11, color=PALETTE["muted"]),
                   title_font=dict(size=11, color=PALETTE["muted"]), zeroline=False),
        bargap=0.3, bargroupgap=0.05, height=320,
    )
    t.data.bar = [go.Bar(marker=dict(line=dict(width=0)))]
    pio.templates["manifest"] = t
    pio.templates.default = "plotly_white+manifest"


def show(fig, where=None):
    """st.plotly_chart with Streamlit's own theme off (it overrides this template) and room for the title, legend and axis labels."""
    import streamlit as st
    m = fig.layout.margin
    top = 58 if fig.layout.title.text else 34
    # Streamlit's frontend paints its page ground over a paper colour that only comes from the template, so set it on the figure
    fig.update_layout(paper_bgcolor=fig.layout.paper_bgcolor or "#ffffff", plot_bgcolor=fig.layout.plot_bgcolor or "#ffffff",
                      margin=dict(t=max(m.t or 0, top), b=max(m.b or 0, 40), l=max(m.l or 0, 12), r=max(m.r or 0, 18)))
    (where or st).plotly_chart(fig, use_container_width=True, theme=None)


def apply(fig, height=None):
    if height:
        fig.update_layout(height=height)
    return fig


def table(df, cols, fmt=None):
    """Display-ready table for st.dataframe: keeps `cols` ({field: label}) in order, translates the labels,
    shows missing values as '-' and numbers with thousands separators. fmt: {field: format string or callable}."""
    from i18n import T
    d = df[[c for c in cols if c in df]].rename(columns={c: T(lbl) for c, lbl in cols.items()})
    fmt = {T(cols[c]): f for c, f in (fmt or {}).items() if c in df}
    def cell(c, x):
        if x is None or (isinstance(x, float) and x != x) or x == "":
            return "-"
        f = fmt.get(c)
        if f:
            return f(x) if callable(f) else f.format(x)
        return f"{x:,.1f}" if isinstance(x, float) else (f"{x:,}" if isinstance(x, int) else str(x))

    # Streamlit draws a missing value as "None" whatever the Styler says, so a column with gaps becomes display text
    # (ponytail: it then sorts and aligns as text); complete columns stay numeric and keep right alignment and number sorting
    gaps = [c for c in d if (d[c].isna() | d[c].astype(str).eq("")).any()]
    out = d.copy()
    for c in gaps:
        out[c] = [cell(c, x) for x in d[c].tolist()]
    return (out.style.format(thousands=",", precision=1)
            .format({c: f for c, f in fmt.items() if c not in gaps}, thousands=",", precision=1))


def rows_height(n):
    """Pixel height that shows every row of an st.dataframe (no inner scroll)."""
    return 35 * (n + 1) + 3
