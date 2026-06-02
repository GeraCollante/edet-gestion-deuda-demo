# Demo — Gestión de Deuda Inteligente (EDET)

> ⚠️ **MAQUETA DE DEMOSTRACIÓN · DATOS 100% SINTÉTICOS.**
> No contiene ninguna información real de clientes de EDET. Cada fila de la cartera
> es generada artificialmente. Las métricas y parámetros de negocio (costos por
> canal, ROI por decil, contactabilidad) están calibrados con los valores reales
> del modelo, pero **ningún dato es real**.

Maqueta interactiva para mostrarle al cliente la capacidad de un sistema inteligente
de **gestión de deuda y contactabilidad** apoyado en el modelo de morosidad. Pensada
para deslumbrar en una reunión, no para producción (sin auth, sin escala, sin datos
reales).

## Qué muestra

- **📋 Gestor de Facturas** — cartera priorizada por riesgo (ranking del día): cliente,
  factura, días desde emisión, **estado de vencimiento** ("Vence en 2 días" / "Vencida…"),
  probabilidad de mora, decil (🔴 D1-D3 / 🟠 D4-D5 / 🟢 D6-D10), pago y último contacto.
- **🔎 Detalle cliente** — recomendación destacada + ficha de factura + **riesgo predictivo**
  (decil, ranking del día y **variables explicativas**: por qué el modelo cree que no paga) +
  contacto e **historial de pago** + el **embudo de notificaciones** (Día 1 / 13 / 19, canal
  según riesgo).
- **📊 Analítica** — **alerta de contactabilidad** ("X clientes de D1 sin ningún mensaje"),
  contactabilidad por decil, riesgo por decil y ROI por decil (rentable solo en D1-D3).

## Ideas de Nacho cubiertas

| Idea | Dónde |
|---|---|
| Embudo de notificaciones (Día 1/13/19, canal por riesgo) | `notifications.py` → tab Detalle |
| Columnas de la pantalla principal | tab Gestor de Facturas |
| Riesgo predictivo + ranking + variables explicativas | `explain.py` → tab Detalle |
| Historial de pago del cliente | `synthetic_data.py` (hist) → tab Detalle |
| Analítica de contactabilidad + alerta D1 | `charts.py` → tab Analítica |
| Motor de recomendaciones en texto claro | `recommendations.py` → tab Detalle |

## Correr local

```bash
cd demo_replit
pip install -r requirements.txt
streamlit run app.py
```

Abre en `http://localhost:8501`.

## Correr en Replit

1. Subir la carpeta `demo_replit/` como proyecto Replit (Python).
2. Replit instala `requirements.txt` automáticamente.
3. El archivo `.replit` ya define el comando de arranque (`streamlit ... --server.port 8080`).
4. Presionar **Run** → la app aparece en el webview.

## Estructura

| Archivo | Rol |
|---|---|
| `app.py` | UI Streamlit (sidebar + 3 tabs + KPIs + CSS de marca) |
| `synthetic_data.py` | Generador de la cartera sintética (seed fijo → reproducible) |
| `recommendations.py` | Motor de reglas decil → acción recomendada (texto claro) |
| `notifications.py` | Embudo de notificaciones (Día 1/13/19) + estado de vencimiento |
| `explain.py` | Variables explicativas (pseudo-SHAP) del riesgo por cliente |
| `charts.py` | Gráficos matplotlib de la pestaña Analítica |
| `brand.py` | Paleta y estilo de marca (vendorizado, self-contained) |

## Calibración (de dónde salen los números)

Valores reales tomados del repo del modelo (sólo para que el demo se sienta verosímil):

- Costos: SMS **$73.81**, IVR **$22.78**, WhatsApp **~$70**, corte evitado **$60.000 ARS**.
- ROI por decil: D1 **432%** · D2 111% · D3 21% → rentables **D1-D3**.
- Contactabilidad digital **~43%** (menor en D1-D3); convención **D1 = mayor riesgo**.
