"""Modelo económico de la gestión de cobranza — calculado sobre la cartera.

Nada hardcodeado: todo se computa desde el DataFrame y dos parámetros que el
usuario controla por slider (tasa de recupero y costo por contacto). Las
constantes de negocio (costo de corte, recargo) son los valores reales del repo
(`docs/resultados/analisis_financiero_roi.md`).

Lógica: gestionar a un cliente cuesta `costo_contacto`. El beneficio esperado es
recuperar, con probabilidad `recovery`, la pérdida evitable de ese cliente:
  pérdida_evitable = P(mora) · (frac_corte · COSTO_CORTE + recargo · importe)
El ahorro logístico (no mandar la camioneta) domina — el 70% del valor.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from synthetic_data import COSTO_CORTE

RECARGO_RATE = 0.15            # 5% mora + 10% rehabilitación (real)
FRAC_CORTE = 0.18             # fracción de morosos que escalan a corte evitable
COSTO_CONTACTO_DEFAULT = 96.59  # SMS $73.81 + IVR $22.78 (real)
RECOVERY_DEFAULT = 0.30        # % de gestionados que regularizan su pago


def _perdida_evitable(df: pd.DataFrame) -> pd.Series:
    """Pérdida esperada por cliente si NO se gestiona (ahorro logístico + financiero)."""
    return df["y_pred_proba"] * (FRAC_CORTE * COSTO_CORTE + RECARGO_RATE * df["importe_total"])


def economia_por_decil(
    df: pd.DataFrame,
    recovery: float = RECOVERY_DEFAULT,
    costo_contacto: float = COSTO_CONTACTO_DEFAULT,
) -> pd.DataFrame:
    """Inversión, ahorro, beneficio neto y ROI por decil (todo computado)."""
    perdida = _perdida_evitable(df)
    rows = []
    for d in range(1, 11):
        mask = df["decil_num"] == d
        n = int(mask.sum())
        if n == 0:
            continue
        inversion = n * costo_contacto
        ahorro = float(recovery * perdida[mask].sum())
        neto = ahorro - inversion
        roi = (neto / inversion * 100) if inversion else 0.0
        rows.append(
            {"decil": d, "n": n, "inversion": inversion, "ahorro": ahorro,
             "neto": neto, "roi": roi}
        )
    return pd.DataFrame(rows)


def resumen_negocio(
    df: pd.DataFrame,
    recovery: float = RECOVERY_DEFAULT,
    costo_contacto: float = COSTO_CONTACTO_DEFAULT,
) -> dict:
    """KPIs de negocio agregados sobre la cartera filtrada."""
    impagas = df[~df["pago_registrado"]]
    alto = df[df["decil_num"] <= 3]
    alto_imp = alto[~alto["pago_registrado"]]

    deuda_total = float(impagas["importe_total"].sum())
    deuda_riesgo = float(alto_imp["importe_total"].sum())
    # Cortes esperados evitables en alto riesgo
    cortes_evitables = float((alto["y_pred_proba"] * FRAC_CORTE).sum())
    recupero_potencial = float(recovery * deuda_riesgo)
    # Ahorro proyectado gestionando D1-D3
    eco = economia_por_decil(df, recovery, costo_contacto)
    ahorro_d1d3 = float(eco[eco["decil"] <= 3]["neto"].sum())

    return {
        "deuda_total": deuda_total,
        "deuda_riesgo": deuda_riesgo,
        "pct_deuda_riesgo": (deuda_riesgo / deuda_total) if deuda_total else 0.0,
        "cortes_evitables": cortes_evitables,
        "ahorro_corte": cortes_evitables * recovery * COSTO_CORTE,
        "recupero_potencial": recupero_potencial,
        "ahorro_d1d3": ahorro_d1d3,
        "contactabilidad": float(df["tiene_contacto"].mean()) if len(df) else 0.0,
        "n_facturas": len(df),
    }


def curva_ganancia(df: pd.DataFrame, pasos: int = 20):
    """Gain curve: % de la mora real capturada al contactar el top-X% por riesgo.

    Devuelve (pct_contactado, pct_mora_capturada, pct_random) para graficar.
    """
    d = df.sort_values("y_pred_proba", ascending=False)
    total_pos = d["y_true"].sum()
    if total_pos == 0:
        return np.array([0, 1]), np.array([0, 1]), np.array([0, 1])
    fracs = np.linspace(0, 1, pasos + 1)
    captura = []
    for f in fracs:
        k = int(round(f * len(d)))
        captura.append(d["y_true"].iloc[:k].sum() / total_pos if k else 0.0)
    return fracs, np.array(captura), fracs
