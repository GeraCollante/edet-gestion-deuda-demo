"""Gráficos interactivos de negocio (Plotly) — hover, zoom, pan.

Reemplazan a los matplotlib estáticos en la pestaña de Analítica de negocio.
Mismo dato computado; acá la diferencia es que el directivo puede pasar el mouse
y explorar. Estilo de marca consistente con el resto del demo.
"""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from brand import BRAND, RISK_GRADIENT
from economics import curva_ganancia, economia_por_decil
from synthetic_data import COSTO_CANAL

_DECILES = list(range(1, 11))
_FONT = dict(family="IBM Plex Sans, Segoe UI, sans-serif", color=BRAND["navy_dark"])


def _layout(fig, title, height=380):
    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color=BRAND["navy_dark"])),
        template="plotly_white",
        font=_FONT,
        height=height,
        margin=dict(l=10, r=10, t=50, b=10),
        hoverlabel=dict(font=dict(family="IBM Plex Sans, sans-serif")),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0),
    )
    return fig


def deuda_por_decil(df):
    imp = df[~df["pago_registrado"]]
    deuda = [float(imp.loc[imp["decil_num"] == d, "importe_total"].sum()) for d in _DECILES]
    acum = (np.cumsum(deuda) / max(sum(deuda), 1) * 100)

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(
        x=[f"D{d}" for d in _DECILES], y=deuda, marker_color=RISK_GRADIENT,
        name="Deuda impaga", hovertemplate="%{x}<br>Deuda: $%{y:,.0f}<extra></extra>",
    )
    fig.add_scatter(
        x=[f"D{d}" for d in _DECILES], y=acum, name="% acumulado",
        line=dict(color=BRAND["navy_dark"], width=3), mode="lines+markers",
        hovertemplate="%{x}<br>Acumulado: %{y:.0f}%<extra></extra>", secondary_y=True,
    )
    fig.update_yaxes(title_text="Deuda impaga ($)", secondary_y=False)
    fig.update_yaxes(title_text="% acumulado", range=[0, 105], secondary_y=True)
    return _layout(fig, "Deuda en riesgo por decil — la plata se concentra en D1-D3")


def top_localidades(df, top=10):
    alto = df[(df["decil_num"] <= 3) & (~df["pago_registrado"])]
    g = alto.groupby("localidad")["importe_total"].sum().sort_values().tail(top)
    fig = go.Figure(
        go.Bar(
            x=g.values, y=g.index, orientation="h", marker_color=BRAND["navy"],
            hovertemplate="%{y}<br>Deuda: $%{x:,.0f}<extra></extra>",
        )
    )
    return _layout(fig, "Deuda de alto riesgo (D1-D3) por localidad")


def contactabilidad_por_decil(df):
    con = [float(df.loc[df["decil_num"] == d, "tiene_contacto"].mean() * 100) for d in _DECILES]
    sin = [100 - c for c in con]
    x = [f"D{d}" for d in _DECILES]
    fig = go.Figure()
    fig.add_bar(x=x, y=con, name="Con contacto", marker_color=BRAND["navy"],
                hovertemplate="%{x}<br>Con contacto: %{y:.0f}%<extra></extra>")
    fig.add_bar(x=x, y=sin, name="Sin contacto", marker_color=BRAND["rule"],
                hovertemplate="%{x}<br>Sin contacto: %{y:.0f}%<extra></extra>")
    fig.add_scatter(x=x, y=con, name="Tasa de contacto", mode="lines+markers",
                    line=dict(color=BRAND["accent"], width=3))
    fig.add_hline(y=43, line_dash="dash", line_color=BRAND["text_muted"],
                  annotation_text="Promedio 43%", annotation_position="top right")
    fig.update_layout(barmode="stack")
    fig.update_yaxes(title_text="% de la cartera")
    return _layout(fig, "Contactabilidad por decil — D1-D3 es el menos contactado")


def mix_canales(df):
    usados = df[df["tiene_contacto"]]["canal"].value_counts()
    canales = list(usados.index)
    costos = [COSTO_CANAL.get(c, 0) for c in canales]
    fig = go.Figure(
        go.Bar(
            x=canales, y=usados.values, marker_color=BRAND["navy"],
            customdata=costos,
            hovertemplate="%{x}<br>Contactos: %{y:,}<br>Costo c/u: $%{customdata:.2f}<extra></extra>",
        )
    )
    fig.update_yaxes(title_text="Contactos")
    return _layout(fig, "Contactos por canal (uso actual) · hover = costo")


def embudo_gestion(df):
    total = len(df)
    impagas = int((~df["pago_registrado"]).sum())
    vencidas = int(df["vencida"].sum())
    alto = int((df["decil_num"] <= 3).sum())
    alto_sin = int(((df["decil_num"] <= 3) & (~df["tiene_contacto"])).sum())
    fig = go.Figure(
        go.Funnel(
            y=["Cartera total", "Sin pago", "Vencidas", "Alto riesgo (D1-D3)",
               "D1-D3 sin contactar"],
            x=[total, impagas, vencidas, alto, alto_sin],
            textposition="inside", textinfo="value+percent initial",
            marker=dict(color=[BRAND["navy"], "#3A5A82", "#5E7DA0", BRAND["accent"],
                               BRAND["danger"]]),
        )
    )
    return _layout(fig, "Embudo de gestión — del total a 'a quién contactar hoy'")


def curva_ganancia_chart(df):
    fx, captura, rand = curva_ganancia(df)
    idx = int(np.argmin(np.abs(fx - 0.30)))
    fig = go.Figure()
    fig.add_scatter(x=fx * 100, y=captura * 100, name="Con modelo",
                    line=dict(color=BRAND["navy"], width=3), mode="lines",
                    hovertemplate="Contactás %{x:.0f}%<br>Capturás %{y:.0f}% de la mora<extra></extra>")
    fig.add_scatter(x=rand * 100, y=rand * 100, name="Sin modelo (azar)",
                    line=dict(color=BRAND["text_muted"], width=2, dash="dash"), mode="lines")
    fig.add_scatter(x=[30], y=[captura[idx] * 100], mode="markers",
                    marker=dict(color=BRAND["accent"], size=13), showlegend=False,
                    hovertemplate=f"Top 30%% → {captura[idx]*100:.0f}%% de la mora<extra></extra>")
    fig.add_annotation(x=30, y=captura[idx] * 100,
                       text=f"Contactando el 30%<br>capturás el {captura[idx]*100:.0f}% de la mora",
                       showarrow=True, arrowhead=2, ax=70, ay=40)
    fig.update_xaxes(title_text="% de la cartera contactada (priorizada)")
    fig.update_yaxes(title_text="% de la mora capturada")
    return _layout(fig, "Curva de ganancia — el modelo concentra la mora")


def simulador_roi(df, recovery, costo_contacto):
    eco = economia_por_decil(df, recovery, costo_contacto)
    colores = [BRAND["ok"] if v > 0 else BRAND["danger"] for v in eco["neto"]]
    fig = go.Figure(
        go.Bar(
            x=[f"D{d}" for d in eco["decil"]], y=eco["neto"] / 1e6, marker_color=colores,
            customdata=np.stack([eco["roi"], eco["inversion"], eco["ahorro"]], axis=-1),
            hovertemplate=("%{x}<br>Beneficio neto: $%{y:.2f}M<br>ROI: %{customdata[0]:.0f}%"
                           "<br>Inversión: $%{customdata[1]:,.0f}"
                           "<br>Ahorro: $%{customdata[2]:,.0f}<extra></extra>"),
            text=[f"{r:.0f}%" for r in eco["roi"]], textposition="outside",
        )
    )
    fig.add_hline(y=0, line_color=BRAND["navy_dark"])
    fig.update_yaxes(title_text="Beneficio neto (millones $)")
    return _layout(fig, "Simulador: beneficio neto y ROI (%) por decil")
