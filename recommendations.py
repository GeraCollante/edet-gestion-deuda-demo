"""Motor de recomendaciones — la pieza más fuerte del pitch.

Mapea (decil, ciclo de la factura, estado de pago, comportamiento histórico,
canal disponible) → acción sugerida en texto claro para el operador de cobranza.
Lógica de reglas simple y explicable; NO es el modelo, es la capa de decisión
que se monta encima del ranking.
"""

from __future__ import annotations

from dataclasses import dataclass

from notifications import canal_por_riesgo, estado_vencimiento


@dataclass
class Recomendacion:
    accion: str          # texto para el operador
    prioridad: str       # "Alta" | "Media" | "Baja"
    canal_sugerido: str  # canal recomendado
    motivo: str          # razón estructurada (chip/badge)


def recomendar(row) -> Recomendacion:
    """Devuelve la recomendación para una fila de la cartera sintética."""
    decil = int(row["decil_num"])
    dias = int(row["dias_desde_emision"])
    pago = bool(row["pago_registrado"])
    contacto = bool(row["tiene_contacto"])
    prom = int(row["dias_prom_pago_hist"])

    venc_txt = estado_vencimiento(dias, pago).lower()
    canal = canal_por_riesgo(decil, contacto)
    hist_txt = f"en los últimos 6 meses pagó en promedio {prom} días después de la emisión"

    # Ya pagó → nada que gestionar
    if pago:
        return Recomendacion(
            accion="Sin acción — pago registrado.",
            prioridad="Baja",
            canal_sugerido="—",
            motivo="Pago al día",
        )

    # Alto riesgo (D1-D3): donde el ROI es positivo (432% / 111% / 21%)
    if decil <= 3:
        if not contacto:
            return Recomendacion(
                accion=f"Gestión telefónica o enriquecer contacto — alto riesgo (D{decil}), "
                f"la factura {venc_txt}, sin pago registrado y {hist_txt}. "
                "No tiene canal digital cargado.",
                prioridad="Alta",
                canal_sugerido=canal,
                motivo=f"D{decil} · sin canal digital",
            )
        return Recomendacion(
            accion=f"Contactar a este usuario hoy por {canal} — pertenece al grupo de "
            f"alto riesgo (D{decil}), la factura {venc_txt}, no registra pago y {hist_txt}.",
            prioridad="Alta",
            canal_sugerido=canal,
            motivo=f"D{decil} · {venc_txt}",
        )

    # Riesgo medio (D4-D5): rentabilidad marginal → canal barato
    if decil <= 5:
        return Recomendacion(
            accion=f"Enviar SMS recordatorio — riesgo medio (D{decil}), la factura "
            f"{venc_txt}. Usar canal de bajo costo; {hist_txt}.",
            prioridad="Media",
            canal_sugerido="SMS",
            motivo=f"D{decil} · recordatorio",
        )

    # Bajo riesgo (D6-D10): no gastar plata, iban a pagar igual
    return Recomendacion(
        accion=f"Sin acción — bajo riesgo (D{decil}), monitorear. {hist_txt.capitalize()}.",
        prioridad="Baja",
        canal_sugerido="—",
        motivo=f"D{decil} · bajo riesgo",
    )


if __name__ == "__main__":
    from synthetic_data import generar_cartera

    df = generar_cartera()
    for _, r in df.head(6).iterrows():
        rec = recomendar(r)
        print(f"[{rec.prioridad}] {rec.accion}\n")
