import pandas as pd
import numpy as np

def _fmt(x, dec=0):
    if x is None or (isinstance(x, float) and np.isnan(x)): return "N/D"
    return f"{x:,.{dec}f}".replace(",", ".")

def build_summary(kpis, route_df, jornada_df, stop_pax, novedades_df, period_label, warnings=None):
    lines = [f"Informe de gestión operativa – Periodo: {period_label}.", "", "Resumen ejecutivo", ""]
    lines.append(f"Durante el periodo analizado se registraron {_fmt(kpis['total_registros'])} servicios, con {_fmt(kpis['total_usuarios'])} usuarios transportados.")
    lines.append(f"El cumplimiento operativo fue de {_fmt(kpis['pct_cumplimiento'],1)}%, con {_fmt(kpis['pct_efectivos'],1)}% de servicios efectivos, {_fmt(kpis['pct_sin_usuarios'],1)}% sin usuarios y {_fmt(kpis['pct_no_realizados'],1)}% no realizados.")
    
    if not route_df.empty:
        top = route_df.iloc[0]
        lines.append(f"- El recorrido con mayor demanda fue {top['recorrido']} con {_fmt(top['usuarios'])} usuarios ({_fmt(top['participacion_pct'],1)}%).")
        
    if not stop_pax.empty:
        lines.append("")
        lines.append("Análisis de paraderos:")
        for _, r in stop_pax.iterrows():
            p = r["paradero"]
            if p == "OXXO-Héroes":
                lines.append(f"- OXXO-Héroes (Mañana): {_fmt(r['frecuencia'])} servicios, {_fmt(r['pasajeros_reales'])} pasajeros reales.")
            elif p == "Virrey + Polo":
                lines.append(f"- Combinación 'Virrey + Polo' (Tarde): {_fmt(r['frecuencia'])} servicios, {_fmt(r['pasajeros_combinacion'])} pasajeros totales (dato real).")
            elif p in ("Virrey", "Polo"):
                lines.append(f"- {p}: {_fmt(r['frecuencia'])} servicios, {_fmt(r['pasajeros_reales'])} pasajeros individuales reales + {_fmt(r['pasajeros_promedio_individual'])} (estimación 50/50 combinación). Total: {_fmt(r['pasajeros_total_individual'])}.")
        
    lines.append("")
    lines.append("Alertas y recomendaciones:")
    if warnings:
        for w in warnings: lines.append(f"- {w}")
    return {"text": "\n".join(lines)}
