"""Paleta y estilo de marca para el demo (vendorizado, self-contained).

Réplica de `templates/reporting/_brand_mpl.py` del repo, copiada acá para que el
folder sea portable a Replit sin depender de `templates/`. Mantener sincronizado
si cambia la marca corporativa.
"""

from __future__ import annotations

import logging

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

# Silenciar el spam de "findfont: Font family ... not found" en entornos sin las
# fonts de marca (p. ej. Replit). matplotlib cae a DejaVu Sans igual.
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)


def _pick_font() -> str:
    """Primera font disponible de la lista de marca; DejaVu Sans siempre existe."""
    disponibles = {f.name for f in font_manager.fontManager.ttflist}
    for fam in ("IBM Plex Sans", "Liberation Sans", "DejaVu Sans"):
        if fam in disponibles:
            return fam
    return "DejaVu Sans"

# Paleta corporativa (consistente con la plantilla Quarto/Typst del repo)
BRAND = {
    "navy": "#1F3A5F",       # primario
    "navy_dark": "#0F2744",  # bold/emphasis
    "accent": "#F0A020",     # naranja, números/highlights
    "card_bg": "#E8EEF5",    # fondo de cards/KPIs
    "rule": "#CCD4E0",       # divisores tenues
    "text_muted": "#666666",
    "danger": "#B22222",     # alto riesgo
    "ok": "#2E8F5B",         # bajo riesgo / positivo
}

# Gradiente de riesgo: D1 (mayor riesgo, rojo) → D10 (menor riesgo, navy)
RISK_GRADIENT = [
    "#B22222", "#D2691E", "#E68A00", "#F0A020", "#D4B040",
    "#A8B860", "#7BC080", "#4FAA98", "#2E8FA0", "#1F3A5F",
]


def color_decil(decil_num: int) -> str:
    """Color del gradiente de riesgo para un decil 1..10."""
    return RISK_GRADIENT[max(1, min(10, int(decil_num))) - 1]


def apply_brand(base_size: float = 9.0) -> None:
    """Aplica el estilo de marca a matplotlib globalmente."""
    plt.rcParams.update(
        {
            "font.family": _pick_font(),
            "font.size": base_size,
            "axes.titlesize": base_size + 3,
            "axes.titleweight": "bold",
            "axes.titlecolor": BRAND["navy_dark"],
            "axes.labelcolor": BRAND["text_muted"],
            "axes.edgecolor": BRAND["rule"],
            "axes.grid": True,
            "grid.color": BRAND["rule"],
            "grid.linewidth": 0.6,
            "grid.alpha": 0.5,
            "xtick.color": BRAND["text_muted"],
            "ytick.color": BRAND["text_muted"],
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )
