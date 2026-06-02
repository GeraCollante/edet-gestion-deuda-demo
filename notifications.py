"""Embudo de notificaciones — lógica temporal de contacto (idea de Nacho).

Flujo de 3 mensajes atados al ciclo de vida de la factura (vence a los 15 días,
corte a partir de ~21):
  · Día 1  — emisión + link de pago
  · Día 13 — recordatorio (2 días antes de vencer) si no pagó
  · Día 19 — último aviso antes del corte

El canal de cada mensaje depende del NIVEL DE RIESGO del cliente (decil).
"""

from __future__ import annotations

VENCIMIENTO = 15  # días desde emisión hasta el 1er vencimiento
DIA_EMISION = 1
DIA_RECORDATORIO = 13   # 2 días antes de vencer
DIA_ULTIMATUM = 19      # días antes del corte


def estado_vencimiento(dias_desde_emision: int, pago: bool) -> str:
    """Texto legible del estado de vencimiento ('Vence en 2 días', 'Vencida...')."""
    if pago:
        return "Pagada"
    rem = VENCIMIENTO - int(dias_desde_emision)
    if rem > 1:
        return f"Vence en {rem} días"
    if rem == 1:
        return "Vence mañana"
    if rem == 0:
        return "Vence hoy"
    return f"Vencida hace {-rem} días"


def canal_por_riesgo(decil_num: int, tiene_contacto: bool) -> str:
    """Canal recomendado según riesgo. Alto riesgo → canal directo (WhatsApp)."""
    if decil_num <= 3:
        return "WhatsApp" if tiene_contacto else "Telefónico / IVR"
    if decil_num <= 5:
        return "SMS"
    return "Email"


def plan_embudo(row) -> list[dict]:
    """Devuelve los 3 pasos del embudo con su estado para esta factura.

    Cada paso: {dia, titulo, canal, estado}. Estado ∈ {Enviado, Pendiente,
    Programado, No necesario}.
    """
    dias = int(row["dias_desde_emision"])
    pago = bool(row["pago_registrado"])
    canal = canal_por_riesgo(int(row["decil_num"]), bool(row["tiene_contacto"]))

    pasos = [
        (DIA_EMISION, "Emisión + link de pago", "WhatsApp / Email"),
        (DIA_RECORDATORIO, "Recordatorio (vence en 2 días)", canal),
        (DIA_ULTIMATUM, "Último aviso antes del corte", canal),
    ]

    out = []
    for dia, titulo, canal_paso in pasos:
        if pago and dia > DIA_EMISION:
            estado = "No necesario (pagó)"
        elif dias >= dia:
            estado = "Enviado"
        elif dias >= dia - 2:
            estado = "Pendiente (disparar)"
        else:
            estado = "Programado"
        out.append({"dia": dia, "titulo": titulo, "canal": canal_paso, "estado": estado})
    return out
