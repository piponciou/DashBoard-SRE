"""
dashboard.py

Dashboard financiero interactivo del proyecto "Plataforma SRE con IA".
Construido con Streamlit. Version simplificada: solo 3 controles
(precio de suscripcion, analisis de IA por dia por empresa, tasa de
descuento) y el grafico principal de flujo de caja.

Para correrlo:
    python -m streamlit run dashboard.py

Todos los supuestos base son IDENTICOS a los usados en el informe
ejecutivo, salvo donde se indique explicitamente un ajuste (ver
ANALISIS_POR_EMPRESA_AL_DIA, corregido de "por mes" a "por dia").
"""

import streamlit as st
import plotly.graph_objects as go
import pandas as pd

# ============================================================
# CONFIGURACION DE PAGINA
# ============================================================
st.set_page_config(
    page_title="SRE-IA | Dashboard Financiero",
    page_icon="📊",
    layout="wide",
)

# ============================================================
# SUPUESTOS FIJOS (no se controlan desde el sidebar)
# ============================================================
TARIFA_HORA_CLP = 5_000
HORAS_TOTALES_DESARROLLO = 35.0
PLAN_CLAUDE_CLP = 24_000
USD_A_CLP = 950
TASA_IMPUESTO = 0.27

CAPEX_BASE = HORAS_TOTALES_DESARROLLO * TARIFA_HORA_CLP + PLAN_CLAUDE_CLP  # CLP 199.000

# Costo real por analisis de IA (Gemini 2.5 Flash-Lite), fijo: ~2000 tokens
# de entrada y 800 de salida por analisis (prompt sistema + RAG + caso de
# usuario -> respuesta JSON). Ver Seccion 7 del informe para el detalle.
PRECIO_INPUT_USD_POR_MILLON = 0.10
PRECIO_OUTPUT_USD_POR_MILLON = 0.40
TOKENS_INPUT = 2000
TOKENS_OUTPUT = 800
COSTO_ANALISIS_CLP = (
    (TOKENS_INPUT / 1_000_000) * PRECIO_INPUT_USD_POR_MILLON
    + (TOKENS_OUTPUT / 1_000_000) * PRECIO_OUTPUT_USD_POR_MILLON
) * USD_A_CLP

# Render: plan gratis hasta 3 empresas cliente con uso simultaneo regular;
# sobre eso, plan de pago (~USD 7/mes). Fijo, no se controla desde el sidebar
# porque es una caracteristica de la infraestructura, no un supuesto de negocio.
RENDER_PLAN_PAGO_USD_MES = 7
UMBRAL_EMPRESAS_RENDER_PAGO = 3

# Crecimiento de empresas cliente proyectado (B2B, adopcion gradual)
EMPRESAS_POR_ANIO = [1, 3, 8, 18, 35]

# ============================================================
# FUNCIONES DE CALCULO
# ============================================================

def construir_flujo(capex, empresas_por_anio, precio_mensual, analisis_por_empresa_dia,
                     costo_analisis, umbral_render_pago):
    flujos = [-capex]
    detalle = [{
        "Año": 0, "Empresas": 0, "Ingresos": 0, "Costo IA": 0, "Costo Render": 0,
        "Costos OPEX": capex, "UAI": -capex, "Impuesto": 0, "Flujo Neto": -capex, "Flujo Acumulado": -capex
    }]
    acumulado = -capex
    analisis_por_empresa_anual = analisis_por_empresa_dia * 365
    for anio_idx, n_empresas in enumerate(empresas_por_anio, start=1):
        ingresos = n_empresas * precio_mensual * 12
        analisis_anuales = n_empresas * analisis_por_empresa_anual
        costo_ia = analisis_anuales * costo_analisis
        costo_render = (RENDER_PLAN_PAGO_USD_MES * USD_A_CLP * 12) if n_empresas > umbral_render_pago else 0
        costos_opex = costo_ia + costo_render
        uai = ingresos - costos_opex
        impuesto = max(0, uai * TASA_IMPUESTO)
        flujo_neto = uai - impuesto
        acumulado += flujo_neto
        flujos.append(flujo_neto)
        detalle.append({
            "Año": anio_idx, "Empresas": n_empresas, "Ingresos": ingresos,
            "Costo IA": costo_ia, "Costo Render": costo_render,
            "Costos OPEX": costos_opex, "UAI": uai, "Impuesto": impuesto,
            "Flujo Neto": flujo_neto, "Flujo Acumulado": acumulado
        })
    return flujos, pd.DataFrame(detalle)


def calcular_van(tasa, flujos):
    return sum(f / ((1 + tasa) ** i) for i, f in enumerate(flujos))


def calcular_tir(flujos):
    tasa_baja, tasa_alta = -0.99, 10.0
    for _ in range(200):
        tasa_media = (tasa_baja + tasa_alta) / 2
        van_medio = calcular_van(tasa_media, flujos)
        if abs(van_medio) < 1:
            return tasa_media
        if van_medio > 0:
            tasa_baja = tasa_media
        else:
            tasa_alta = tasa_media
    return tasa_media


def calcular_payback(flujos):
    acumulado = 0
    for i, flujo in enumerate(flujos):
        acumulado_anterior = acumulado
        acumulado += flujo
        if acumulado >= 0 and i > 0:
            fraccion = -acumulado_anterior / flujo if flujo != 0 else 0
            return (i - 1) + fraccion
    return None


# ============================================================
# SIDEBAR: SOLO 3 CONTROLES
# ============================================================
st.sidebar.title("🎛️ Variables del modelo")
st.sidebar.caption("Mueve los controles para simular distintos escenarios. Los resultados se actualizan en tiempo real.")

precio_mensual = st.sidebar.slider(
    "Precio suscripción (CLP/mes por empresa)",
    min_value=500, max_value=50_000, value=15_000, step=500,
    help="Precio mensual cobrado a cada empresa cliente."
)

analisis_por_empresa_dia = st.sidebar.slider(
    "Análisis de IA por día, por empresa",
    min_value=1, max_value=200, value=15, step=1,
    help="Cuántos SRE analiza en promedio cada empresa cliente, por día. Sube este valor para simular un uso más intensivo de la plataforma a medida que escala."
)

tasa_descuento = st.sidebar.slider(
    "Tasa de descuento anual (%)", min_value=5.0, max_value=25.0, value=12.0, step=0.5,
    help="Rentabilidad mínima exigida al proyecto. Se usa para calcular el VAN."
) / 100

# ============================================================
# CALCULOS EN VIVO
# ============================================================
flujos, df_flujo = construir_flujo(
    CAPEX_BASE, EMPRESAS_POR_ANIO, precio_mensual, analisis_por_empresa_dia,
    COSTO_ANALISIS_CLP, UMBRAL_EMPRESAS_RENDER_PAGO
)
van = calcular_van(tasa_descuento, flujos)
tir = calcular_tir(flujos)
payback = calcular_payback(flujos)

# ============================================================
# HEADER
# ============================================================
st.title("📊 Dashboard Financiero — Plataforma SRE con IA")
st.caption("Evaluación Económica de Proyecto Tecnológico · Economía y Finanzas para Ingeniería · Producto Mínimo Viable")

st.divider()

# ============================================================
# KPIs PRINCIPALES
# ============================================================
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("VAN", f"CLP {van:,.0f}")
with col2:
    st.metric("TIR", f"{tir*100:.1f}%", delta=f"{(tir - tasa_descuento)*100:.1f} pp vs. costo de capital")
with col3:
    st.metric("Payback", f"{payback:.2f} años" if payback else "No se recupera")
with col4:
    st.metric("Costo por análisis IA", f"CLP {COSTO_ANALISIS_CLP:.2f}")

if van > 0:
    st.success("✅ Con los parámetros actuales, el proyecto **crea valor económico** (VAN positivo).")
else:
    st.error("⚠️ Con los parámetros actuales, el proyecto **destruye valor económico** (VAN negativo).")

st.divider()

# ============================================================
# GRAFICO PRINCIPAL: FLUJO DE CAJA
# ============================================================
col_izq, col_der = st.columns([3, 2])

with col_izq:
    st.subheader("Flujo de caja proyectado (5 años)")
    fig_flujo = go.Figure()
    fig_flujo.add_trace(go.Bar(
        x=df_flujo["Año"], y=df_flujo["Flujo Neto"],
        name="Flujo neto anual",
        marker_color=["#C0392B" if v < 0 else "#1F4E5F" for v in df_flujo["Flujo Neto"]],
    ))
    fig_flujo.add_trace(go.Scatter(
        x=df_flujo["Año"], y=df_flujo["Flujo Acumulado"],
        name="Flujo acumulado", mode="lines+markers",
        line=dict(color="#E67E22", width=3),
    ))
    fig_flujo.add_hline(y=0, line_dash="dash", line_color="gray")
    fig_flujo.update_layout(
        height=420, xaxis_title="Año", yaxis_title="CLP",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        margin=dict(t=40, b=20),
        uirevision=None,
    )
    key_flujo = f"grafico_flujo_{precio_mensual}_{analisis_por_empresa_dia}_{tasa_descuento}"
    st.plotly_chart(fig_flujo, use_container_width=True, key=key_flujo)
    st.caption(
        "Barras = flujo neto de cada año individual. Línea naranja = flujo acumulado "
        "(el punto donde cruza el cero es el Payback)."
    )

with col_der:
    st.subheader("Detalle por año (CLP, pesos completos)")
    columnas_orden = ["Año", "Empresas", "Ingresos", "Costo IA", "Costo Render",
                       "Costos OPEX", "UAI", "Impuesto", "Flujo Neto", "Flujo Acumulado"]
    df_mostrar = df_flujo[columnas_orden].copy()
    for col in ["Ingresos", "Costo IA", "Costo Render", "Costos OPEX", "UAI", "Impuesto", "Flujo Neto", "Flujo Acumulado"]:
        df_mostrar[col] = df_mostrar[col].apply(lambda x: f"{x:,.0f}")
    st.dataframe(df_mostrar, use_container_width=True, hide_index=True, height=420)
    st.caption(
        "Todos los valores son pesos chilenos completos (no en miles). "
        "'Costo IA' + 'Costo Render' = 'Costos OPEX'. El salto en 'Costo Render' "
        "ocurre el año en que el número de empresas supera las "
        f"{UMBRAL_EMPRESAS_RENDER_PAGO} (Render pasa de plan gratis a plan de pago, ~USD 7/mes)."
    )

st.divider()
st.caption(
    "Dashboard construido con Streamlit · Supuestos consistentes con el Informe Ejecutivo · "
    "Proyecto SRE-IA, Economía y Finanzas para Ingeniería."
)
