"""Demo — Gestión de Deuda Inteligente (EDET).

MAQUETA DE DEMOSTRACIÓN · DATOS 100% SINTÉTICOS.
No contiene información real de clientes de EDET. Las métricas y parámetros de
negocio (costos, ROI, contactabilidad) están calibrados con valores reales del
modelo, pero cada fila de la cartera es generada artificialmente.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from brand import BRAND, color_decil
import charts_interactive as ci
from charts import (
    chart_calibracion,
    chart_distribucion_score,
    chart_lift_por_decil,
)
from economics import (
    COSTO_CONTACTO_DEFAULT,
    RECOVERY_DEFAULT,
    resumen_negocio,
)
from explain import variables_explicativas
from metrics import auc_roc, precision_por_decil
from notifications import estado_vencimiento, plan_embudo
from recommendations import recomendar
from synthetic_data import COSTO_CORTE, generar_cartera

st.set_page_config(
    page_title="Gestión de Deuda Inteligente — EDET",
    page_icon=":material/bolt:",
    layout="wide",
)

# ----------------------------------------------------------------------------- #
# Estilo (CSS de marca)
# ----------------------------------------------------------------------------- #
st.markdown(
    f"""
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@20..48,400,0..1,0');
      @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');

      /* --- Fuente profesional (IBM Plex Sans) en todo el texto --- */
      .stApp {{ font-family:'IBM Plex Sans','Source Sans',sans-serif; background:#F6F8FB; }}
      .stApp p, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
      .stApp label, .stApp button, .stApp td, .stApp th, .stApp li,
      [data-testid="stMetricValue"], [data-testid="stMetricLabel"],
      .stTabs [data-baseweb="tab"] {{
        font-family:'IBM Plex Sans','Source Sans',sans-serif !important;
      }}

      .ms {{
        font-family:'Material Symbols Rounded' !important; font-weight:400; font-style:normal;
        line-height:1; font-feature-settings:'liga'; text-transform:none !important;
      }}
      /* Iconos vía icon= (alertas) usan stIconMaterial */
      [data-testid="stIconMaterial"] {{
        font-size:1.6rem !important; width:auto !important; height:auto !important;
        vertical-align:middle;
      }}
      /* Iconos del directivo :material/...: = <span> con la font Material, sin clase.
         Alineo icono+texto con flexbox y los agrando + color de marca. */
      [data-testid="stMetricLabel"] {{
        text-transform:uppercase; letter-spacing:.03em; font-size:.7rem !important;
        font-weight:600; color:{BRAND['text_muted']};
      }}
      [data-testid="stMetricLabel"] p {{
        display:flex; align-items:center; gap:.4rem; white-space:normal; line-height:1.2;
      }}
      [data-testid="stMetricLabel"] p > span {{
        font-family:'Material Symbols Rounded' !important; text-transform:none !important;
        font-size:1.6rem !important; color:{BRAND['navy']} !important; flex:0 0 auto;
      }}
      /* Headers de sección renderizados como HTML propio (icono + texto separados)
         para no romper el texto al aplicar la fuente Material. */
      .sec {{
        display:flex; align-items:center; gap:.55rem; margin:1.2rem 0 .4rem;
        font-size:1.18rem; font-weight:600; color:{BRAND['navy_dark']};
      }}
      .sec .ms {{ font-size:1.55rem; color:{BRAND['navy']}; }}
      .sub {{
        display:flex; align-items:center; gap:.45rem; margin:.4rem 0 .1rem;
        font-size:1.02rem; font-weight:600; color:{BRAND['navy_dark']};
      }}
      .sub .ms {{ font-size:1.35rem; color:{BRAND['navy']}; }}
      .hero {{
        background:linear-gradient(100deg,{BRAND['navy_dark']},{BRAND['navy']});
        padding:1.3rem 1.6rem; border-radius:14px; margin-bottom:.4rem;
        box-shadow:0 4px 18px rgba(15,39,68,.18);
      }}
      .hero h1 {{ color:#fff; margin:0; font-size:1.7rem; font-weight:700; }}
      .hero p  {{ color:#C9D6E5; margin:.25rem 0 0; font-size:.9rem; }}
      .hero .pill {{
        display:inline-block; background:{BRAND['accent']}; color:{BRAND['navy_dark']};
        font-weight:700; font-size:.72rem; padding:.15rem .6rem; border-radius:999px;
        margin-bottom:.5rem; letter-spacing:.04em;
      }}
      div[data-testid="stMetric"] {{
        background:#fff; border:1px solid {BRAND['rule']}; border-radius:12px;
        padding:.7rem 1rem; box-shadow:0 1px 4px rgba(15,39,68,.05);
      }}
      div[data-testid="stMetricValue"] {{ color:{BRAND['navy_dark']}; }}
      .badge {{
        display:inline-block; padding:.12rem .55rem; border-radius:999px;
        color:#fff; font-weight:700; font-size:.8rem;
      }}
      .stTabs [data-baseweb="tab"] {{ font-weight:600; }}
      .explica {{
        background:{BRAND['card_bg']}; border-left:4px solid {BRAND['accent']};
        border-radius:0 8px 8px 0; padding:.6rem .9rem; margin:.2rem 0 1.4rem;
        font-size:.86rem; color:#2A3B52; line-height:1.45;
      }}
    </style>
    """,
    unsafe_allow_html=True,
)


def seccion(icon: str, titulo: str) -> None:
    """Header de sección con icono Material propio (no rompe el texto)."""
    st.markdown(f'<div class="sec"><span class="ms">{icon}</span>{titulo}</div>',
                unsafe_allow_html=True)


def subseccion(icon: str, titulo: str) -> None:
    """Sub-header (dentro de una pestaña) con icono Material propio."""
    st.markdown(f'<div class="sub"><span class="ms">{icon}</span>{titulo}</div>',
                unsafe_allow_html=True)


def explica(texto: str) -> None:
    """Renderiza una explicación 'cómo leer este gráfico' bajo un plot."""
    st.markdown(
        '<div class="explica"><span class="ms" style="font-size:22px;color:#F0A020;'
        'vertical-align:-5px">menu_book</span> <b>Cómo leerlo:</b> '
        f"{texto}</div>",
        unsafe_allow_html=True,
    )


@st.cache_data
def cargar_datos() -> pd.DataFrame:
    return generar_cartera()


df = cargar_datos()

# ----------------------------------------------------------------------------- #
# Encabezado
# ----------------------------------------------------------------------------- #
st.markdown(
    """
    <div class="hero">
      <span class="pill">DEMO · DATOS 100% SINTÉTICOS</span>
      <h1><span class="ms" style="font-size:32px;color:#F0A020;vertical-align:-6px">bolt</span> Gestión de Deuda Inteligente — EDET</h1>
      <p>Priorización de cartera por riesgo de mora · contactabilidad · recomendación de acción</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------------------- #
# Sidebar — filtros
# ----------------------------------------------------------------------------- #
st.sidebar.header("Filtros")
rango = st.sidebar.radio(
    "Foco de riesgo",
    ["Todos", "D1-D3 (alto)", "D1-D5 (alto/medio)"],
    index=1,
)
solo_vencidas = st.sidebar.checkbox("Solo facturas vencidas", value=False)
dias_min, dias_max = st.sidebar.slider("Días desde emisión", 0, 90, (0, 90))

dff = df.copy()
if rango == "D1-D3 (alto)":
    dff = dff[dff["decil_num"] <= 3]
elif rango == "D1-D5 (alto/medio)":
    dff = dff[dff["decil_num"] <= 5]
if solo_vencidas:
    dff = dff[dff["vencida"]]
dff = dff[
    (dff["dias_desde_emision"] >= dias_min) & (dff["dias_desde_emision"] <= dias_max)
]

# KPIs de negocio (plata, no conteos)
def _money(v):
    return f"${v/1e6:.1f}M" if abs(v) >= 1e6 else f"${v/1e3:.0f}k"


res = resumen_negocio(dff) if len(dff) else None
r1 = st.columns(4)
r2 = st.columns(4)
if res:
    r1[0].metric(":material/account_balance_wallet: Deuda en cartera", _money(res["deuda_total"]))
    r1[1].metric(":material/priority_high: Deuda en riesgo (D1-D3)", _money(res["deuda_riesgo"]),
                 f"{res['pct_deuda_riesgo']:.0%} del total")
    r1[2].metric(":material/track_changes: Recupero potencial", _money(res["recupero_potencial"]),
                 "gestionando alto riesgo")
    r1[3].metric(":material/local_shipping: Cortes evitables", f"{res['cortes_evitables']:.0f}")
    r2[0].metric(":material/savings: Ahorro proyectado (D1-D3)", _money(res["ahorro_d1d3"]))
    r2[1].metric(":material/call: Contactabilidad", f"{res['contactabilidad']:.0%}")
    r2[2].metric(":material/smart_toy: AUC del modelo", f"{auc_roc(dff['y_true'].values, dff['y_pred_proba'].values):.3f}")
    r2[3].metric(":material/description: Facturas en vista", f"{res['n_facturas']:,}")
else:
    st.info("No hay facturas con los filtros actuales.")

# ----------------------------------------------------------------------------- #
# Tabs
# ----------------------------------------------------------------------------- #
tab_gestor, tab_detalle, tab_analitica, tab_modelo = st.tabs(
    [":material/table_rows: Gestor de Facturas", ":material/search: Detalle cliente",
     ":material/bar_chart: Analítica de negocio", ":material/smart_toy: Modelo"]
)

def _color_riesgo(val: str) -> str:
    """Estilo de fondo para la celda de Riesgo según el decil (D1 rojo → D10 navy)."""
    try:
        d = int(str(val)[1:])
    except (ValueError, IndexError):
        return ""
    return f"background-color:{color_decil(d)};color:white;font-weight:600;text-align:center"


with tab_gestor:
    st.subheader("Cartera priorizada por riesgo")
    vista = dff.head(500).copy()
    vista["Riesgo"] = "D" + vista["decil_num"].astype(str)
    vista["Prob. mora"] = (vista["y_pred_proba"] * 100).round(1).astype(str) + "%"
    vista["Importe"] = vista["importe_total"].map(lambda v: f"${v:,.0f}")
    vista["Vencimiento"] = [
        estado_vencimiento(d, p)
        for d, p in zip(vista["dias_desde_emision"], vista["pago_registrado"])
    ]
    vista["Pago"] = vista["pago_registrado"].map({True: "Registrado", False: "Sin pago"})
    cols = {
        "ranking_dia": "#",
        "nombre": "Cliente",
        "num_factura": "Factura",
        "dias_desde_emision": "Días emis.",
        "Vencimiento": "Vencimiento",
        "Prob. mora": "Prob. mora",
        "Riesgo": "Riesgo",
        "Pago": "Pago",
        "ultimo_contacto": "Últ. contacto",
        "Importe": "Importe",
    }
    tabla = vista[list(cols)].rename(columns=cols)
    styler = tabla.style.map(_color_riesgo, subset=["Riesgo"])
    st.dataframe(styler, width="stretch", hide_index=True, height=520)
    st.caption(f"Mostrando hasta 500 de {len(dff):,} facturas filtradas · ordenadas por riesgo.")


with tab_detalle:
    st.subheader("Detalle, contacto y recomendación")
    if len(dff) == 0:
        st.info("No hay facturas con los filtros actuales.")
    else:
        labels = {
            int(r.num_servicio): f"#{int(r.ranking_dia)} · {r.nombre} · serv. {int(r.num_servicio)}"
            for r in dff.itertuples()
        }
        sel = st.selectbox(
            "Cliente", list(labels), format_func=lambda s: labels[s]
        )
        row = dff[dff["num_servicio"] == sel].iloc[0]
        rec = recomendar(row)
        d = int(row["decil_num"])

        # --- Recomendación destacada (lo más fuerte del pitch) ---
        prio_color = {"Alta": "red", "Media": "orange", "Baja": "green"}[rec.prioridad]
        subseccion("lightbulb", "Recomendación del sistema")
        st.success(
            f":{prio_color}[**Prioridad {rec.prioridad}**] · canal sugerido: "
            f"**{rec.canal_sugerido}**\n\n{rec.accion}",
            icon=":material/lightbulb:",
        )

        a, b, c = st.columns(3)
        with a:
            subseccion("receipt_long", "Factura")
            st.write(f"**Cliente:** {row['nombre']}")
            st.write(f"**Factura:** {row['num_factura']}")
            st.write(f"**Emisión:** {row['fecha_emis']} ({row['dias_desde_emision']} días)")
            st.write(f"**Vencimiento:** {estado_vencimiento(int(row['dias_desde_emision']), bool(row['pago_registrado']))}")
            st.write(f"**Importe:** ${row['importe_total']:,.0f}")
            st.write(f"**Estado:** {row['estado_deuda']}")
        with b:
            subseccion("track_changes", "Riesgo predictivo")
            st.markdown(
                f'**Decil:** <span class="badge" style="background:{color_decil(d)}">'
                f"D{d}</span> · ranking del día: **#{int(row['ranking_dia'])}** de {len(df):,}",
                unsafe_allow_html=True,
            )
            st.progress(float(row["y_pred_proba"]), text=f"Prob. de mora: {row['y_pred_proba']:.0%}")
            st.caption("**¿Por qué? Variables explicativas:**")
            for f in variables_explicativas(row):
                sube = "↑" in f["efecto"]
                ic = ":red[:material/trending_up:]" if sube else ":green[:material/trending_down:]"
                st.markdown(
                    f"- {ic} **{f['variable']}** ({f['detalle']}) · _{f['peso']}%_"
                )
        with c:
            subseccion("forum", "Contacto")
            if row["tiene_contacto"]:
                st.write(f"**Canal:** {row['canal']}")
                st.write(f"**Último contacto:** {row['ultimo_contacto']}")
            else:
                st.write("Sin canal digital registrado.")
            st.write(f"**Pago histórico:** ~{int(row['dias_prom_pago_hist'])} días tras emisión")
            st.caption("Días de pago (últimas 6 facturas):")
            st.bar_chart(
                pd.DataFrame({"días": row["hist_pago"]}), height=140, color=BRAND["accent"]
            )

        # --- Embudo de notificaciones ---
        subseccion("notifications_active", "Embudo de notificaciones")
        pasos = plan_embudo(row)
        e1, e2, e3 = st.columns(3)
        _estado_icon = {
            "Enviado": ":green[:material/check_circle:]",
            "Pendiente (disparar)": ":orange[:material/warning:]",
            "Programado": ":gray[:material/schedule:]",
            "No necesario (pagó)": ":green[:material/task_alt:]",
        }
        for col, paso in zip((e1, e2, e3), pasos):
            with col:
                st.markdown(f"**Día {paso['dia']} — {paso['titulo']}**")
                st.write(f"Canal: {paso['canal']}")
                st.markdown(f"{_estado_icon.get(paso['estado'], '•')} {paso['estado']}")


with tab_analitica:
    # --- Alerta de contactabilidad (lo más importante para Nacho) ---
    d1 = df[df["decil_num"] == 1]
    d1_nunca = int((d1["ultimo_contacto"] == "Nunca").sum())
    d1_sin_canal = int((~d1["tiene_contacto"]).sum())
    st.error(
        f"**Alerta:** {d1_nunca + d1_sin_canal} clientes del **Decil 1 (alto riesgo)** "
        f"no recibieron **ningún** mensaje ({d1_nunca} contactables nunca notificados + "
        f"{d1_sin_canal} sin canal digital). Es la primera acción a corregir.",
        icon=":material/warning:",
    )

    seccion("payments", "Dónde está la plata")
    g1, g2 = st.columns(2)
    with g1:
        st.plotly_chart(ci.deuda_por_decil(df), width="stretch")
        explica(
            "Cada barra es <b>cuánta plata se debe</b> en cada grupo de riesgo (D1 = los "
            "que casi seguro no pagan; D10 = los que pagan siempre). La línea azul es el "
            "<b>acumulado</b>. <i>Ejemplo:</i> persiguiendo solo a D1-D3 (las 3 barras rojas) "
            "ya vas detrás de casi la <b>mitad de toda la deuda</b> de la empresa."
        )
    with g2:
        st.plotly_chart(ci.top_localidades(df), width="stretch")
        explica(
            "<b>Dónde vive</b> la deuda de alto riesgo. <i>Ejemplo:</i> si S. M. de Tucumán "
            "concentra la barra más larga, ahí conviene mandar las cuadrillas o la campaña "
            "primero, en vez de repartir esfuerzo por toda la provincia."
        )

    seccion("call", "Qué está haciendo EDET (contactabilidad)")
    g3, g4 = st.columns(2)
    with g3:
        st.plotly_chart(ci.contactabilidad_por_decil(df), width="stretch")
        explica(
            "Qué % de cada grupo tiene <b>forma de ser contactado</b> (mail/celular cargado). "
            "Lo alarmante: los más riesgosos (D1-D3) son los que <b>menos</b> contacto tienen. "
            "<i>Ejemplo:</i> a un cliente que seguro no va a pagar, hoy ni siquiera le podés "
            "mandar un WhatsApp porque no tenés su número."
        )
    with g4:
        st.plotly_chart(ci.mix_canales(df), width="stretch")
        explica(
            "Por <b>qué canales</b> se contacta hoy y <b>cuánto cuesta</b> cada uno (pasá el "
            "mouse). <i>Ejemplo:</i> un SMS sale $73, un WhatsApp ~$70 y una llamada $22, pero "
            "mandar una cuadrilla a cortar cuesta <b>$60.000</b>. Un mensaje a tiempo evita ese gasto."
        )

    seccion("center_focus_strong", "Operación y priorización")
    g5, g6 = st.columns(2)
    with g5:
        st.plotly_chart(ci.embudo_gestion(df), width="stretch")
        explica(
            "De <b>toda la cartera</b>, cómo se va filtrando hasta llegar a <b>'a quién llamar "
            "hoy'</b>. <i>Ejemplo:</i> de miles de facturas, una parte está sin pagar, de esas "
            "algunas vencidas, de esas las de alto riesgo… y al final queda un puñado concreto "
            "que además <b>nadie contactó</b> — esa es la lista de acción del día."
        )
    with g6:
        st.plotly_chart(ci.curva_ganancia_chart(df), width="stretch")
        explica(
            "Si ordenás a todos por riesgo y contactás <b>solo a una parte</b>, cuánta mora "
            "agarrás. <i>Ejemplo:</i> contactando apenas al <b>30% más riesgoso</b> ya agarrás "
            "~<b>78%</b> de los que no iban a pagar. La línea punteada es hacerlo al azar (sin "
            "modelo): muchísimo peor. Esto es lo que justifica usar el modelo."
        )

    # --- Simulador económico interactivo ---
    seccion("calculate", "Simulador económico (mové los parámetros)")
    s1, s2 = st.columns(2)
    recovery = s1.slider(
        "Tasa de recupero (% que regulariza tras gestión)", 0.05, 0.60,
        RECOVERY_DEFAULT, 0.05,
    )
    costo = s2.slider(
        "Costo por contacto ($)", 20, 1000, int(COSTO_CONTACTO_DEFAULT), 10,
    )
    st.plotly_chart(ci.simulador_roi(df, recovery, costo), width="stretch")
    explica(
        "Jugá con los dos números de arriba: <b>de cada 100 que gestionás, cuántos pagan</b> "
        "(recupero) y <b>cuánto cuesta cada contacto</b>. Las barras muestran cuánta plata "
        "<b>ganás (verde) o perdés (rojo)</b> en cada grupo, y arriba el <b>ROI</b> (retorno). "
        "<i>Ejemplo:</i> bajá el recupero al 5% y vas a ver cómo los grupos de menor riesgo "
        "dejan de convenir. Todo se recalcula solo — nada está hardcodeado."
    )
    st.caption(
        f"Cada corte evitado ahorra ~${COSTO_CORTE:,.0f} (el 70% es no enviar la camioneta)."
    )


with tab_modelo:
    st.subheader("Performance del modelo (público técnico)")
    auc = auc_roc(df["y_true"].values, df["y_pred_proba"].values)
    prec = precision_por_decil(df)
    m1, m2, m3 = st.columns(3)
    m1.metric("AUC-ROC", f"{auc:.3f}")
    m2.metric("Precisión D1-D3", f"{prec[prec['decil'] <= 3]['precision'].mean():.0%}")
    m3.metric("Tasa base de mora", f"{df['y_true'].mean():.0%}")

    explica(
        "<b>AUC</b> mide qué tan bien el modelo separa a los que pagan de los que no "
        "(0,5 = adivinar al azar, 1,0 = perfecto). <i>Ejemplo:</i> un AUC de ~0,88 significa "
        "que si agarrás un moroso y un buen pagador al azar, el modelo le pone más riesgo al "
        "moroso casi 9 de cada 10 veces."
    )
    g1, g2 = st.columns(2)
    with g1:
        st.pyplot(chart_distribucion_score(df), width="stretch")
        explica(
            "La 'nota' de riesgo (0 a 1) que el modelo le puso a cada factura, separando los "
            "que <b>sí</b> cayeron en mora (rojo) de los que pagaron (azul). <i>Ejemplo:</i> "
            "que la montaña roja esté a la derecha y la azul a la izquierda quiere decir que el "
            "modelo <b>distingue bien</b> a unos de otros."
        )
        st.pyplot(chart_lift_por_decil(df), width="stretch")
        explica(
            "<b>Lift</b> = cuántas veces más morosos hay en un grupo respecto al promedio. "
            "<i>Ejemplo:</i> un lift de 4× en D1 significa que ahí hay <b>4 veces más</b> "
            "morosos que en una lista al azar — por eso conviene empezar por ese grupo."
        )
    with g2:
        st.pyplot(chart_calibracion(df), width="stretch")
        explica(
            "¿La probabilidad que dice el modelo coincide con la realidad? Si la línea va "
            "<b>por debajo</b> de la diagonal, el modelo <b>exagera</b> el riesgo. "
            "<i>Ejemplo:</i> dice '80% de no pagar' pero en la práctica pagan más de lo que "
            "predijo. <b>No importa para priorizar:</b> aunque exagere el número, <b>ordena bien</b> "
            "de mayor a menor riesgo, que es lo que se usa para los deciles."
        )
        st.caption(
            "El modelo **no está calibrado** (sobrestima la proba) pero el **ranking es "
            f"correcto**. AUC ~{auc:.2f}, en línea con el modelo productivo (~0.86)."
        )
