import pandas as pd
import numpy as np
from collections import Counter
from .data_cleaning import PARADEROS_CANONICOS

def paradero_frequency(df: pd.DataFrame) -> pd.DataFrame:
    counter = Counter(df["paradero_canonico"].dropna().tolist())
    if not counter: return pd.DataFrame(columns=["paradero", "frecuencia", "participacion_pct"])
    g = pd.DataFrame(list(counter.items()), columns=["paradero", "frecuencia"])
    total = g["frecuencia"].sum()
    g["participacion_pct"] = g["frecuencia"] / total * 100 if total else np.nan
    return g.sort_values("frecuencia", ascending=False).reset_index(drop=True)

def paradero_frequency_by_route(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for ruta, sub in df.groupby("recorrido"):
        c = Counter(sub["paradero_canonico"].dropna().tolist())
        for p in PARADEROS_CANONICOS: rows.append({"recorrido": ruta, "paradero": p, "frecuencia": c.get(p, 0)})
    return pd.DataFrame(rows)

def paradero_monthly_frequency(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["mes"] = df["fecha"].dt.to_period("M").astype(str)
    rows = []
    for mes, sub in df.groupby("mes"):
        c = Counter(sub["paradero_canonico"].dropna().tolist())
        for p in PARADEROS_CANONICOS: rows.append({"mes": mes, "paradero": p, "frecuencia": c.get(p, 0)})
    if not rows: return pd.DataFrame()
    return pd.DataFrame(rows).pivot(index="mes", columns="paradero", values="frecuencia").fillna(0).reset_index()

def pasajeros_por_paradero(df: pd.DataFrame) -> pd.DataFrame:
    filas = []
    combo_usuarios = df.loc[df["paradero_canonico"] == "Virrey + Polo", "usuarios"].sum()
    for p in PARADEROS_CANONICOS:
        sub = df[df["paradero_canonico"] == p]
        freq = len(sub)
        if p in ("OXXO-Héroes", "Héroes"):
            pax_real, pax_combo, pax_prom, pax_total = sub["usuarios"].sum(), np.nan, np.nan, sub["usuarios"].sum()
        elif p in ("Virrey", "Polo"):
            pax_real = sub["usuarios"].sum()
            pax_combo = np.nan
            pax_prom = combo_usuarios / 2.0
            pax_total = pax_real + pax_prom
        else:
            pax_real, pax_combo, pax_prom = np.nan, sub["usuarios"].sum(), np.nan
            pax_total = pax_combo
        filas.append({"paradero": p, "frecuencia": freq, "pasajeros_reales": pax_real,
                      "pasajeros_combinacion": pax_combo, "pasajeros_promedio_individual": pax_prom,
                      "pasajeros_total_individual": pax_total})
    return pd.DataFrame(filas)

def combination_changes(df: pd.DataFrame) -> dict:
    df = df.copy()
    df["mes"] = df["fecha"].dt.to_period("M").astype(str)
    df["combo"] = df["paradero_canonico"].fillna("SIN PARADERO")
    meses = sorted(df["mes"].unique())
    if len(meses) < 2: return {"available": False, "meses": meses}
    sets = {m: set(df.loc[df["mes"] == m, "combo"]) for m in meses}
    cambios = []
    for i in range(1, len(meses)):
        prev, cur = sets[meses[i-1]], sets[meses[i]]
        cambios.append({"mes": meses[i], "nuevas": sorted(cur - prev), "dejaron": sorted(prev - cur), "mantenidas": sorted(prev & cur)})
    return {"available": True, "meses": meses, "cambios": cambios}
