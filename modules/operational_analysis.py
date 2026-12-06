import pandas as pd

def _novedad(t):
    s = str(t).upper()
    if "NO SE ALCANZO" in s or "CONGESTION" in s: return "No realizado – congestión"
    if "NO SALIERON" in s: return "Servicio sin usuarios"
    return "Sin novedad"

def novedades_frequency(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["novedad"] = df["paradero_texto"].apply(_novedad)
    g = df.groupby("novedad").agg(frecuencia=("novedad", "size"), usuarios=("usuarios", "sum")).reset_index()
    total = g["frecuencia"].sum()
    g["pct"] = g["frecuencia"] / total * 100 if total else 0
    return g.sort_values("frecuencia", ascending=False).reset_index(drop=True)

def novedades_by_route(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["novedad"] = df["paradero_texto"].apply(_novedad)
    return df.pivot_table(index="novedad", columns="recorrido", values="fecha", aggfunc="count", fill_value=0).reset_index()
