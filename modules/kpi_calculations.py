import pandas as pd
import numpy as np

def _safe_div(a, b):
    return float(a) / float(b) if b else np.nan

def compute_kpis(df: pd.DataFrame) -> dict:
    kpis = {}
    n = len(df)
    kpis["total_registros"] = n
    kpis["total_usuarios"] = float(df["usuarios"].fillna(0).sum())

    estado = df["estado_inferido"].fillna("")
    mask_con = estado.str.contains("con usuarios", case=False, na=False)
    mask_sin = estado.str.contains("sin usuarios", case=False, na=False)
    mask_no  = estado.str.contains("no realizado", case=False, na=False)

    n_programados = int((mask_con | mask_sin | mask_no).sum())
    n_con = int(mask_con.sum())
    n_sin = int(mask_sin.sum())
    n_no  = int(mask_no.sum())
    n_ejec = n_con + n_sin

    kpis.update({
        "servicios_programados": n_programados,
        "servicios_ejecutados_con_usuarios": n_con,
        "servicios_ejecutados_sin_usuarios": n_sin,
        "servicios_no_realizados": n_no,
        "servicios_ejecutados": n_ejec,
        "pct_cumplimiento":  _safe_div(n_ejec, n_programados) * 100,
        "pct_efectivos":     _safe_div(n_con, n_programados) * 100,
        "pct_sin_usuarios":  _safe_div(n_sin, n_programados) * 100,
        "pct_no_realizados": _safe_div(n_no,  n_programados) * 100,
        "usuarios_promedio": _safe_div(kpis["total_usuarios"], n_con),
    })

    dur = pd.to_numeric(df.get("duracion_min", pd.Series(dtype=float)), errors="coerce").dropna()
    kpis["duracion_promedio"] = float(dur.mean()) if len(dur) else np.nan
    kpis["duracion_p90"]      = float(dur.quantile(0.90)) if len(dur) else np.nan
    return kpis

def variation(current, previous):
    if previous is None or (isinstance(previous, float) and np.isnan(previous)):
        return {"abs": np.nan, "pct": np.nan}
    abs_v = current - previous
    pct_v = _safe_div(abs_v, previous) * 100 if previous else np.nan
    return {"abs": abs_v, "pct": pct_v}
