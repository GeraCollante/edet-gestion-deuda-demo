"""Generador de cartera sintética para el demo de Gestión de Deuda (EDET).

⚠️ DATOS 100% SINTÉTICOS. No contiene ninguna fila real de clientes de EDET.
Los rangos y distribuciones imitan el schema de los exports reales del modelo
(`results/predictions/excel/predicciones_*.xlsx`) y están calibrados con los
parámetros de negocio documentados en `docs/resultados/analisis_financiero_roi.md`.

Convención de deciles (igual que el modelo productivo): D1 = MAYOR riesgo,
D10 = MENOR riesgo.
"""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

# --- Constantes de negocio (valores REALES del repo, para calibrar) -----------
HOY = date(2026, 6, 2)          # fecha de referencia fija → reproducible
DIAS_VENCIMIENTO = 16           # ~días desde emisión hasta 1er vencimiento
SEED = 42

# Costos por canal (con IVA), en ARS — docs/resultados/analisis_financiero_roi.md
COSTO_CANAL = {
    "WhatsApp": 70.0,           # vía Twilio (~$70/mensaje)
    "SMS": 73.81,
    "IVR": 22.78,
    "Email": 5.0,               # marginal
}
COSTO_CORTE = 60_000.0          # mano de obra + flota + overhead

CANALES = ["WhatsApp", "SMS", "IVR", "Email"]

# Pesos del mix de canales hoy: SMS/IVR dominan (saturados), WhatsApp incipiente.
_CANAL_WEIGHTS = np.array([0.15, 0.40, 0.25, 0.20])

# Nombres sintéticos (ficticios) para humanizar la cartera del demo.
_NOMBRES = [
    "María", "Juan", "Ana", "Carlos", "Lucía", "Pablo", "Sofía", "Diego",
    "Valentina", "Mateo", "Camila", "Nicolás", "Julieta", "Franco", "Martina",
    "Tomás", "Florencia", "Agustín", "Rocío", "Gonzalo",
]
_APELLIDOS = [
    "González", "Rodríguez", "Gómez", "Fernández", "López", "Díaz", "Martínez",
    "Pérez", "Romero", "Sosa", "Ramírez", "Torres", "Flores", "Benítez",
    "Acosta", "Medina", "Herrera", "Aguirre", "Cabrera", "Ledesma",
]

# Localidades reales de Tucumán (del mapa geo del repo). Pesos ~ tamaño relativo.
_LOCALIDADES = [
    "S. M. de Tucumán", "Yerba Buena", "Banda del Río Salí", "Tafí Viejo",
    "Las Talitas", "Concepción", "Aguilares", "Lastenia", "Simoca",
    "Bella Vista", "Monteros", "Famaillá", "Lules", "Alderetes",
]
_LOC_WEIGHTS = np.array(
    [0.28, 0.12, 0.10, 0.08, 0.07, 0.06, 0.05, 0.05, 0.04, 0.04, 0.035, 0.035, 0.03, 0.03]
)


def _decil_labels(proba: np.ndarray) -> np.ndarray:
    """Asigna D1..D10 por ranking de probabilidad. D1 = mayor riesgo."""
    # qcut por rango descendente: la proba más alta cae en D1.
    ranks = pd.qcut(proba.argsort().argsort(), 10, labels=False)  # 0..9 ascendente
    # ranks=9 → proba más alta → D1; ranks=0 → proba más baja → D10
    decil_num = 10 - ranks  # 1..10
    return np.array([f"D{d}" for d in decil_num]), decil_num


def _estado_deuda(dias_mora: int, pago: bool) -> str:
    """Etiqueta legible alineada con los 12 estados de src/modeling/target.py."""
    if pago:
        return "Pago Registrado"
    if dias_mora <= 0:
        return "Al día (sin vencer)"
    if dias_mora <= 7:
        return "Mora Leve (1-7d)"
    if dias_mora <= 21:
        return "Mora Leve (8-21d)"
    if dias_mora <= 90:
        return "Mora Tardía (>21d)"
    return "Deuda Perdida (>90d)"


def generar_cartera(n: int = 4000, seed: int = SEED) -> pd.DataFrame:
    """Devuelve un DataFrame con la cartera sintética lista para el dashboard."""
    rng = np.random.default_rng(seed)

    # Identificadores
    num_servicio = rng.choice(np.arange(100_000, 999_999), size=n, replace=False)
    num_factura = [f"F-{68_500_000 + i}" for i in range(n)]

    # Fechas de emisión en los últimos ~90 días → tablero "vivo"
    dias_desde_emision = rng.integers(1, 91, size=n)
    fecha_emis = [HOY - timedelta(days=int(d)) for d in dias_desde_emision]

    # Importe: lognormal centrado ~$45k, cola de "millonarios"
    importe_total = np.round(rng.lognormal(mean=np.log(45_000), sigma=0.55, size=n), 0)
    consumo_kwh = np.round(rng.lognormal(mean=np.log(160), sigma=0.5, size=n), 0)

    # Probabilidad de mora (modelo): beta sesgada hacia riesgo bajo-medio
    y_pred_proba = rng.beta(1.6, 3.0, size=n)
    decil, decil_num = _decil_labels(y_pred_proba)

    # Pago registrado: inversamente correlacionado con la probabilidad
    p_pago = np.clip(0.92 - 0.85 * y_pred_proba, 0.05, 0.95)
    pago_registrado = rng.random(n) < p_pago

    # Outcome real (mora >21d). El modelo NO está calibrado: la probabilidad
    # sobrestima la tasa real, pero el RANKING es bueno. Transformación logística
    # calibrada para reproducir AUC ~0.86 y precisión en D1-D3 ~50% (valores doc).
    p_true = 1.0 / (1.0 + np.exp(-9.0 * (y_pred_proba - 0.60)))
    y_true = (rng.random(n) < p_true).astype(int)

    # Vencida: pasó el vencimiento y no hay pago
    dias_mora = np.maximum(0, dias_desde_emision - DIAS_VENCIMIENTO)
    vencida = (dias_mora > 0) & (~pago_registrado)

    # Contactabilidad: ~43% global, MENOR en D1-D3 (hallazgo real)
    p_contacto = np.where(decil_num <= 3, 0.30, 0.50)
    tiene_contacto = rng.random(n) < p_contacto

    # Canal + último contacto (sólo contactables)
    canal = np.full(n, "—", dtype=object)
    ultimo_contacto = np.full(n, "—", dtype=object)
    idx_cont = np.where(tiene_contacto)[0]
    canal_elegido = rng.choice(CANALES, size=idx_cont.size, p=_CANAL_WEIGHTS)
    canal[idx_cont] = canal_elegido
    dias_ult = rng.integers(1, 60, size=idx_cont.size)
    ultimo_contacto[idx_cont] = [
        (HOY - timedelta(days=int(d))).isoformat() for d in dias_ult
    ]

    # "Gap" del pitch: ~40% de D1 contactables nunca fueron contactados de hecho
    d1_cont = np.where((decil_num == 1) & tiene_contacto)[0]
    nunca = rng.random(d1_cont.size) < 0.40
    for i in d1_cont[nunca]:
        ultimo_contacto[i] = "Nunca"

    estado = [_estado_deuda(int(dm), bool(p)) for dm, p in zip(dias_mora, pago_registrado)]

    # Nombre ficticio
    nombre = [
        f"{_NOMBRES[i]} {_APELLIDOS[j]}"
        for i, j in zip(
            rng.integers(0, len(_NOMBRES), n), rng.integers(0, len(_APELLIDOS), n)
        )
    ]
    localidad = rng.choice(_LOCALIDADES, size=n, p=_LOC_WEIGHTS / _LOC_WEIGHTS.sum())

    # Comportamiento histórico de pago: días promedio tras emisión (↑ con el riesgo).
    # Alto riesgo → paga más tarde (o no paga). Base ~5d, hasta ~50d.
    dias_prom_pago_hist = np.clip(
        5 + 48 * y_pred_proba + rng.normal(0, 4, n), 0, 60
    ).round(0)

    # Historial: últimas 6 facturas, días de pago alrededor del promedio del cliente.
    hist_pago = [
        np.clip(np.round(rng.normal(m, 6, 6)), 0, 75).astype(int).tolist()
        for m in dias_prom_pago_hist
    ]

    df = pd.DataFrame(
        {
            "num_servicio": num_servicio.astype(int),
            "nombre": nombre,
            "localidad": localidad,
            "num_factura": num_factura,
            "fecha_emis": [f.isoformat() for f in fecha_emis],
            "dias_desde_emision": dias_desde_emision.astype(int),
            "importe_total": importe_total,
            "consumo_kwh": consumo_kwh,
            "y_pred_proba": np.round(y_pred_proba, 4),
            "y_true": y_true,
            "decil": decil,
            "decil_num": decil_num.astype(int),
            "pago_registrado": pago_registrado,
            "vencida": vencida,
            "dias_mora": dias_mora.astype(int),
            "estado_deuda": estado,
            "tiene_contacto": tiene_contacto,
            "canal": canal,
            "ultimo_contacto": ultimo_contacto,
            "dias_prom_pago_hist": dias_prom_pago_hist.astype(int),
            "hist_pago": hist_pago,
        }
    )
    df = df.sort_values("y_pred_proba", ascending=False).reset_index(drop=True)
    # Ranking del día: 1 = mayor riesgo de la cartera
    df.insert(0, "ranking_dia", np.arange(1, len(df) + 1))
    return df


if __name__ == "__main__":
    d = generar_cartera()
    print(d.head(10).to_string())
    print(f"\n{len(d)} filas | morosos reales (proxy vencida): {d['vencida'].mean():.1%}")
    print(d["decil"].value_counts().sort_index())
