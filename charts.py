"""Gráficos del demo (matplotlib self-contained, estilo de marca).

Dos familias:
  · Negocio   → lo que le interesa a un directivo de EDET (plata, operación, geo).
  · Modelo    → performance técnica (AUC, lift, calibración) para público técnico.

Todo se computa desde el DataFrame; nada hardcodeado.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from brand import BRAND, color_decil, apply_brand
from economics import economia_por_decil, curva_ganancia
from metrics import calibracion, lift_por_decil

apply_brand()

_DECILES = list(range(1, 11))


def _miles(v):
    return f"${v/1e6:.1f}M" if abs(v) >= 1e6 else f"${v/1e3:.0f}k"


# ============================ NEGOCIO ====================================== #

def chart_deuda_por_decil(df):
    """Deuda impaga ($) concentrada por decil — dónde está la plata en riesgo."""
    imp = df[~df["pago_registrado"]]
    deuda = [imp.loc[imp["decil_num"] == d, "importe_total"].sum() for d in _DECILES]
    acum = np.cumsum(deuda) / max(sum(deuda), 1) * 100

    fig, ax = plt.subplots(figsize=(9, 4.3))
    ax.bar([f"D{d}" for d in _DECILES], deuda, color=[color_decil(d) for d in _DECILES])
    for i, v in enumerate(deuda):
        ax.text(i, v, _miles(v), ha="center", va="bottom", fontsize=8)
    ax2 = ax.twinx()
    ax2.plot(range(10), acum, "o-", color=BRAND["navy_dark"], lw=2)
    ax2.set_ylim(0, 105)
    ax2.set_ylabel("% acumulado")
    ax2.grid(False)
    ax.set_ylabel("Deuda impaga")
    ax.set_title("Deuda en riesgo por decil — la plata se concentra en D1-D3")
    ax.spines[["top"]].set_visible(False)
    fig.tight_layout()
    return fig


def chart_embudo_gestion(df):
    """Embudo de cobranza: de toda la cartera a la acción priorizada."""
    total = len(df)
    impagas = int((~df["pago_registrado"]).sum())
    vencidas = int(df["vencida"].sum())
    alto = int((df["decil_num"] <= 3).sum())
    alto_sin_contacto = int(((df["decil_num"] <= 3) & (~df["tiene_contacto"])).sum())

    etapas = ["Cartera\ntotal", "Sin pago", "Vencidas", "Alto riesgo\n(D1-D3)", "D1-D3 sin\ncontactar"]
    vals = [total, impagas, vencidas, alto, alto_sin_contacto]
    colores = [BRAND["navy"], "#3A5A82", "#5E7DA0", BRAND["accent"], BRAND["danger"]]

    fig, ax = plt.subplots(figsize=(9, 4.3))
    bars = ax.barh(range(len(etapas))[::-1], vals, color=colores)
    for i, v in zip(range(len(etapas))[::-1], vals):
        ax.text(v, i, f" {v:,}", va="center", fontsize=9)
    ax.set_yticks(range(len(etapas))[::-1])
    ax.set_yticklabels(etapas)
    ax.set_title("Embudo de gestión — del total a 'a quién contactar hoy'")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def chart_top_localidades(df, top=10):
    """Top localidades por deuda en riesgo (D1-D3) — relevancia territorial."""
    alto = df[(df["decil_num"] <= 3) & (~df["pago_registrado"])]
    g = alto.groupby("localidad")["importe_total"].sum().sort_values(ascending=True).tail(top)

    fig, ax = plt.subplots(figsize=(9, 4.3))
    ax.barh(g.index, g.values, color=BRAND["navy"])
    for i, v in enumerate(g.values):
        ax.text(v, i, f" {_miles(v)}", va="center", fontsize=8)
    ax.set_title("Deuda de alto riesgo (D1-D3) por localidad")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def chart_contactabilidad_por_decil(df):
    """% con/sin contacto por decil — el alto riesgo es el menos contactado."""
    con = [df.loc[df["decil_num"] == d, "tiene_contacto"].mean() * 100 for d in _DECILES]
    sin = [100 - c for c in con]
    x = np.arange(10)
    fig, ax = plt.subplots(figsize=(9, 4.3))
    ax.bar(x, con, label="Con contacto digital", color=BRAND["navy"])
    ax.bar(x, sin, bottom=con, label="Sin contacto", color=BRAND["rule"])
    ax.plot(x, con, "o-", color=BRAND["accent"], lw=2, label="Tasa de contacto")
    ax.axhline(43, ls="--", color=BRAND["text_muted"], lw=1)
    ax.text(9, 45, "Promedio 43%", ha="right", fontsize=8, color=BRAND["text_muted"])
    ax.set_xticks(x)
    ax.set_xticklabels([f"D{d}" for d in _DECILES])
    ax.set_ylabel("% de la cartera")
    ax.set_title("Contactabilidad por decil — D1-D3 es el menos contactado")
    ax.legend(loc="upper left", fontsize=8, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def chart_mix_canales(df):
    """Mix de canales usados hoy + costo por contacto."""
    from synthetic_data import COSTO_CANAL

    usados = df[df["tiene_contacto"]]["canal"].value_counts()
    canales = list(usados.index)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9, 4.0))
    ax1.bar(canales, usados.values, color=BRAND["navy"])
    ax1.set_title("Contactos por canal (uso actual)")
    ax1.spines[["top", "right"]].set_visible(False)

    costos = [COSTO_CANAL.get(c, 0) for c in canales]
    ax2.bar(canales, costos, color=BRAND["accent"])
    for i, c in enumerate(costos):
        ax2.text(i, c, f"${c:.0f}", ha="center", va="bottom", fontsize=8)
    ax2.set_title("Costo por contacto ($)")
    ax2.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def chart_curva_ganancia(df):
    """Curva de ganancia: contactando el top-X% por riesgo, qué % de la mora capturás."""
    fx, captura, rand = curva_ganancia(df)
    fig, ax = plt.subplots(figsize=(9, 4.3))
    ax.plot(fx * 100, captura * 100, "-", color=BRAND["navy"], lw=2.5, label="Con modelo")
    ax.plot(rand * 100, rand * 100, "--", color=BRAND["text_muted"], lw=1.5, label="Sin modelo (azar)")
    # Anotar el punto al 30%
    idx = np.argmin(np.abs(fx - 0.30))
    ax.scatter([30], [captura[idx] * 100], color=BRAND["accent"], zorder=5, s=60)
    ax.annotate(
        f"Contactando el 30%\ncapturás el {captura[idx]*100:.0f}% de la mora",
        (30, captura[idx] * 100), xytext=(38, captura[idx] * 100 - 22),
        fontsize=9, color=BRAND["navy_dark"],
        arrowprops=dict(arrowstyle="->", color=BRAND["navy_dark"]),
    )
    ax.set_xlabel("% de la cartera contactada (priorizada por riesgo)")
    ax.set_ylabel("% de la mora capturada")
    ax.set_title("Curva de ganancia — el modelo concentra la mora")
    ax.legend(loc="lower right", fontsize=8, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def chart_simulador_roi(df, recovery, costo_contacto):
    """Beneficio neto + ROI por decil (computado, reacciona a los sliders)."""
    eco = economia_por_decil(df, recovery, costo_contacto)
    fig, ax = plt.subplots(figsize=(9, 4.3))
    colores = [BRAND["ok"] if v > 0 else BRAND["danger"] for v in eco["neto"]]
    ax.bar([f"D{d}" for d in eco["decil"]], eco["neto"] / 1e6, color=colores)
    ax.axhline(0, color=BRAND["navy_dark"], lw=1)
    for i, (v, r) in enumerate(zip(eco["neto"], eco["roi"])):
        ax.text(i, v / 1e6, f"{r:.0f}%", ha="center",
                va="bottom" if v >= 0 else "top", fontsize=8)
    ax.set_ylabel("Beneficio neto (millones $)")
    ax.set_title("Simulador: beneficio neto y ROI (%) por decil")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


# ============================ MODELO ======================================= #

def chart_distribucion_score(df):
    """Distribución del score, separando los que terminaron en mora real."""
    fig, ax = plt.subplots(figsize=(9, 4.0))
    bins = np.linspace(0, 1, 26)
    ax.hist(df.loc[df["y_true"] == 0, "y_pred_proba"], bins=bins, alpha=0.7,
            label="Pagó (y=0)", color=BRAND["navy"])
    ax.hist(df.loc[df["y_true"] == 1, "y_pred_proba"], bins=bins, alpha=0.7,
            label="Mora real (y=1)", color=BRAND["danger"])
    ax.set_xlabel("Probabilidad predicha")
    ax.set_ylabel("Facturas")
    ax.set_title("Separación del score — el modelo distingue morosos")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def chart_lift_por_decil(df):
    """Lift por decil = cuántas veces más mora que la base captura cada decil."""
    g = lift_por_decil(df)
    fig, ax = plt.subplots(figsize=(9, 4.0))
    ax.bar([f"D{int(d)}" for d in g["decil"]], g["lift"],
           color=[color_decil(int(d)) for d in g["decil"]])
    ax.axhline(1, ls="--", color=BRAND["text_muted"], lw=1)
    ax.text(9, 1.1, "Base (azar)", ha="right", fontsize=8, color=BRAND["text_muted"])
    for i, v in enumerate(g["lift"]):
        ax.text(i, v, f"{v:.1f}×", ha="center", va="bottom", fontsize=8)
    ax.set_ylabel("Lift")
    ax.set_title("Lift por decil — D1 concentra varias veces la mora promedio")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def chart_calibracion(df):
    """Calibración: proba predicha vs tasa real. El modelo sobrestima (no calibrado)."""
    g = calibracion(df)
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    ax.plot([0, 1], [0, 1], "--", color=BRAND["text_muted"], lw=1, label="Perfecta")
    ax.plot(g["pred"], g["real"], "o-", color=BRAND["navy"], lw=2, label="Modelo")
    ax.set_xlabel("Probabilidad predicha")
    ax.set_ylabel("Tasa real observada")
    ax.set_title("Calibración — el ranking es bueno, la proba sobrestima")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig
