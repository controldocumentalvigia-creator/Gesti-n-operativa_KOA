import pandas as pd
import numpy as np

def by_route(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("recorrido", dropna=False).agg(usuarios=("usuarios", "sum"), servicios=("recorrido", "size")).reset_index()
    total_u = g["usuarios"].sum()
    g["participacion_pct"] = np.where(total_u > 0, g["usuarios"] / total_u * 100, np.nan)
    return g.sort_values("usuarios", ascending=False).reset_index(drop=True)

def by_jornada(df: pd.DataFrame) -> pd.DataFrame:
    estado = df["estado_inferido"].fillna("")
    df = df.copy()
    df["_con"] = estado.str.contains("con usuarios", case=False, na=False)
    df["_sin"] = estado.str.contains("sin usuarios", case=False, na=False)
    df["_no"]  = estado.str.contains("no realizado", case=False, na=False)
    return df.groupby("jornada", dropna=False).agg(
        servicios=("jornada", "size"), usuarios=("usuarios", "sum"),
        con_usuarios=("_con", "sum"), sin_usuarios=("_sin", "sum"), no_realizados=("_no", "sum"),
    ).reset_index()

def by_route_jornada(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby(["jornada", "recorrido"], dropna=False).agg(usuarios=("usuarios", "sum"), servicios=("recorrido", "size")).reset_index()

def monthly_users_by_route(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["mes"] = df["fecha"].dt.to_period("M").astype(str)
    return df.pivot_table(index="mes", columns="recorrido", values="usuarios", aggfunc="sum", fill_value=0).reset_index()
