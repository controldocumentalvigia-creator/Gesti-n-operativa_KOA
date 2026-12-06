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
if r_sel !=
