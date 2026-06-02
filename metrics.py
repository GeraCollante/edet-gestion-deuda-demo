"""Métricas de performance del modelo — calculadas desde y_true / y_pred_proba.

Sin sklearn (para mantener el folder liviano y portable a Replit). AUC por el
método de rangos (Mann-Whitney), precisión por decil, lift y calibración.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def auc_roc(y_true: np.ndarray, y_score: np.ndarray) -> float:
    """AUC-ROC vía estadístico de rangos (equivalente a Mann-Whitney U)."""
    y = np.asarray(y_true)
    s = np.asarray(y_score)
    order = s.argsort()
    ranks = np.empty(len(s), dtype=float)
    ranks[order] = np.arange(1, len(s) + 1)
    npos = y.sum()
    nneg = len(y) - npos
    if npos == 0 or nneg == 0:
        return 0.5
    return float((ranks[y == 1].sum() - npos * (npos + 1) / 2) / (npos * nneg))


def precision_por_decil(df: pd.DataFrame) -> pd.DataFrame:
    """Tasa real de mora (precisión) por decil."""
    g = df.groupby("decil_num")["y_true"].agg(["mean", "size"]).reset_index()
    g.columns = ["decil", "precision", "n"]
    return g.sort_values("decil")


def lift_por_decil(df: pd.DataFrame) -> pd.DataFrame:
    """Lift por decil = precisión del decil / tasa base de la cartera."""
    base = df["y_true"].mean() or 1e-9
    g = precision_por_decil(df).copy()
    g["lift"] = g["precision"] / base
    return g


def calibracion(df: pd.DataFrame, bins: int = 10) -> pd.DataFrame:
    """Curva de calibración: proba media predicha vs tasa real observada por bin."""
    d = df.copy()
    d["bin"] = pd.cut(d["y_pred_proba"], np.linspace(0, 1, bins + 1), include_lowest=True)
    g = d.groupby("bin", observed=True).agg(
        pred=("y_pred_proba", "mean"), real=("y_true", "mean"), n=("y_true", "size")
    ).reset_index(drop=True).dropna()
    return g
