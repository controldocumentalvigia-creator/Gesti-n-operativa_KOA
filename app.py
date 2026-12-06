import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from modules.data_loader import load_excel
from modules.data_cleaning import clean_and_validate
from modules.kpi_calculations import compute_kpis
from modules.route_analysis import by_route, by_jornada, monthly_users_by_route
from modules.stop_analysis import paradero_frequency, pasajeros_por_paradero, combination_changes, paradero_frequency_by_route, paradero_monthly_frequency
from modules.operational_analysis import novedades_frequency, novedades_by_route
from modules.executive_summary import build_summary
from modules.report_generator import build_pdf, to_excel_bytes, to_csv_bytes

st.set_page_config(page_title="KOA – Informes Operativos", page_icon="🚌", layout="wide")

st.markdown("""
<style>
:root { --koa-azul:#0B2A6F; --koa-gris:#F4F6FB; --koa-texto:#1F2430; }
h1, h2, h3 { color: var(--koa-azul) !important; }
.koa-header { background: linear-gradient(90deg, #0B2A6F, #133A8C); color: white; padding: 18px 22px; border-radius: 12px; margin-bottom: 16px; }
.koa-header h1 { color: white !important; margin:0; font-size:1.5rem; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="koa-header">
  <h1>KOA · Sistema Automatizado de Informes de Gestión Operativa</h1>
  <p>Operación de transporte empresarial – Vigía Servicio Especial S.A.S.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### 1. Cargar archivo")
    uploaded = st.file_uploader("Excel mensual o trimestral (.xlsx)", type=["xlsx", "xls"])
    st.markdown("---")
    st.caption("Reglas aplicadas: OXXOHEROES (Mañana) = Pasajeros reales. VIRREY Y POLO (Tarde) = Dato real combinado + Promedio individual 50/50 (estimación).")

if not uploaded:
    st.info("👈 Cargue el archivo Excel desde la barra lateral para comenzar.")
    st.stop()

load = load_excel(uploaded)
if not load["ok"]:
    st.error(load.get("error"))
    st.stop()

raw_df = load["df"]
cleaned = clean_and_validate(raw_df, festivos=load.get("festivos"))
df = cleaned["df"]
alerts = cleaned["alerts"]

with st.expander("🔎 Validación de columnas detectadas", expanded=False):
    st.write("**Columnas mapeadas correctamente.**")
    if alerts:
        for a in alerts: st.warning(a)

# Filtros
st.markdown("### 2. Filtros de periodo")
df["mes"] = df["fecha"].dt.to_period("M").astype(str)
meses = sorted(df["mes"].dropna().unique())

col1, col2, col3 = st.columns(3)
with col1:
    sel_mes = st.selectbox("Mes de análisis", meses, index=len(meses)-1)
with col2:
    j_sel = st.selectbox("Jornada", ["Todas"] + sorted(df["jornada"].unique()))
with col3:
    r_sel = st.selectbox("Recorrido", ["Todas"] + sorted(df["recorrido"].unique()))

# Filtrar
fdf = df[df["mes"] == sel_mes].copy()
if j_sel != "Todas": fdf = fdf[fdf["jornada"] == j_sel]
if r_sel != "Todas": fdf = fdf[fdf["recorrido"] == r_sel]

if fdf.empty:
    st.warning("No hay datos para los filtros seleccionados.")
    st.stop()

# KPIs
kpis = compute_kpis(fdf)
st.markdown(f"### 3. Indicadores Principales ({sel_mes})")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Usuarios", f"{kpis['total_usuarios']:,.0f}")
c2.metric("Servicios Programados", f"{kpis['servicios_programados']:,}")
c3.metric("% Cumplimiento", f"{kpis['pct_cumplimiento']:.1f}%")
c4.metric("Usuarios prom/serv", f"{kpis['usuarios_promedio']:.1f}")

# Tabs
tabs = st.tabs(["📊 Resumen Ejecutivo", "📍 Paraderos y Pasajeros", "🚌 Recorridos", "⚠️ Novedades", "📄 Exportar"])

with tabs[0]:
    st.markdown("#### Resumen ejecutivo")
    route_df = by_route(fdf)
    jornada_df = by_jornada(fdf)
    stop_pax = pasajeros_por_paradero(fdf)
    nov_df = novedades_frequency(fdf)
    summary = build_summary(kpis, route_df, jornada_df, stop_pax, nov_df, sel_mes, warnings=alerts)
    st.text_area("Texto listo para copiar:", summary["text"], height=400)

with tabs[1]:
    st.markdown("#### Análisis de Paraderos y Pasajeros")
    st.info("El archivo no desagrega la proporción real de pasajeros en 'Virrey + Polo'. Se muestra el total real de la combinación y un promedio individual 50/50 (estimación).")
    
    stop_pax = pasajeros_por_paradero(fdf)
    st.dataframe(stop_pax, use_container_width=True)
    
    # Grafico de Pasajeros
    df_plot = stop_pax.dropna(subset=["pasajeros_total_individual"])
    if not df_plot.empty:
        fig = px.bar(df_plot, x="paradero", y="pasajeros_total_individual", 
                     title="Pasajeros Totales (Reales + Estimados Individuales)",
                     color="paradero", color_discrete_sequence=["#0B2A6F", "#133A8C", "#4A6FC0", "#89A6E0", "#C0504D"])
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Frecuencia de Mención (Nº de Servicios)")
    freq = paradero_frequency(fdf)
    st.dataframe(freq, use_container_width=True)
    
    st.markdown("#### Cambios de Combinaciones")
    cc = combination_changes(fdf)
    if cc.get("available"):
        for c in cc["cambios"]:
            with st.expander(f"Mes {c['mes']}"):
                st.write("Nuevas:", c["nuevas"] or "—")
                st.write("Dejaron:", c["dejaron"] or "—")

with tabs[2]:
    st.markdown("#### Usuarios por Recorrido")
    route_df = by_route(fdf)
    st.dataframe(route_df, use_container_width=True)
    if not route_df.empty:
        fig = px.bar(route_df, x="recorrido", y="usuarios", color="recorrido", color_discrete_sequence=["#0B2A6F", "#133A8C", "#4A6FC0"])
        st.plotly_chart(fig, use_container_width=True)

with tabs[3]:
    st.markdown("#### Novedades Operativas")
    nov_df = novedades_frequency(fdf)
    st.dataframe(nov_df, use_container_width=True)
    if not nov_df.empty:
        fig = px.bar(nov_df, x="novedad", y="frecuencia", color="novedad", color_discrete_sequence=["#0B2A6F", "#4A6FC0", "#C0504D"])
        st.plotly_chart(fig, use_container_width=True)

with tabs[4]:
    st.markdown("#### Exportar Informes")
    route_df = by_route(fdf)
    jornada_df = by_jornada(fdf)
    stop_pax = pasajeros_por_paradero(fdf)
    nov_df = novedades_frequency(fdf)
    summary = build_summary(kpis, route_df, jornada_df, stop_pax, nov_df, sel_mes, warnings=alerts)

    if st.button("📄 Generar PDF Ejecutivo"):
        pdf_bytes = build_pdf(kpis, route_df, jornada_df, stop_pax, nov_df, summary["text"], sel_mes, alerts)
        st.download_button("⬇️ Descargar PDF", pdf_bytes, file_name=f"KOA_{sel_mes}.pdf", mime="application/pdf")
    
    tables = {"Resumen_KPI": pd.DataFrame([kpis]), "Recorridos": route_df, "Paraderos": stop_pax, "Novedades": nov_df, "Datos": fdf}
    xlsx = to_excel_bytes(tables)
    st.download_button("⬇️ Descargar Excel", xlsx, file_name=f"KOA_{sel_mes}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
