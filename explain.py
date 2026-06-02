"""Variables explicativas — el 'por qué' del modelo para un cliente.

Pseudo-explicación tipo SHAP, derivada de forma determinística de los atributos
de la fila sintética. NO es el modelo real; imita cómo se vería un panel de
contribuciones de features para el pitch ("por qué el sistema cree que no paga").

Los nombres de variables están inspirados en las features reales del modelo
(ver header de `results/predictions/csv/predictions_P90_plus.csv`).
"""

from __future__ import annotations


def variables_explicativas(row) -> list[dict]:
    """Top contribuciones al riesgo de esta factura.

    Devuelve lista de {variable, detalle, efecto, peso} ordenada por |peso|.
    `efecto` ∈ {'↑ riesgo', '↓ riesgo'}; `peso` es un % relativo (suman ~100).
    """
    prom = int(row["dias_prom_pago_hist"])
    dias_mora = int(row["dias_mora"])
    consumo = float(row["consumo_kwh"])
    importe = float(row["importe_total"])
    contacto = bool(row["tiene_contacto"])

    factores = []

    # Comportamiento histórico de pago (el más fuerte, à la Nacho)
    if prom >= 21:
        factores.append((
            "Retraso histórico de pago", f"paga ~{prom} días tras la emisión",
            "↑ riesgo", 1.0 * (prom / 30)))
    else:
        factores.append((
            "Buen comportamiento de pago", f"paga ~{prom} días tras la emisión",
            "↓ riesgo", -0.6 * (1 - prom / 30)))

    # Mora actual
    if dias_mora > 0:
        factores.append((
            "Mora actual", f"{dias_mora} días vencida sin pago",
            "↑ riesgo", 0.5 + dias_mora / 60))

    # Cortes recientes (proxy del riesgo alto)
    if row["decil_num"] <= 3:
        factores.append((
            "Cortes ejecutados (últimos 12m)", "registra cortes previos",
            "↑ riesgo", 0.7))

    # Consumo bajo → señal de servicio en problemas
    if consumo < 120:
        factores.append((
            "Consumo bajo", f"{consumo:.0f} kWh (por debajo del promedio)",
            "↑ riesgo", 0.3))

    # Sin canal de contacto → más difícil de cobrar
    if not contacto:
        factores.append((
            "Sin canal de contacto digital", "no se puede notificar fácil",
            "↑ riesgo", 0.4))

    # Importe alto
    if importe > 60_000:
        factores.append((
            "Importe elevado de la factura", f"${importe:,.0f}",
            "↑ riesgo", 0.25))

    # Normalizar pesos a % relativo sobre el total absoluto
    total = sum(abs(w) for *_, w in factores) or 1.0
    salida = [
        {"variable": v, "detalle": d, "efecto": e, "peso": round(abs(w) / total * 100)}
        for v, d, e, w in factores
    ]
    salida.sort(key=lambda r: r["peso"], reverse=True)
    return salida[:5]
