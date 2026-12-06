"""
Limpieza, clasificación de estado, paradero canónico y
cálculo de pasajeros por paradero (reales + promedio individual).
Reglas confirmadas por KOA.
"""
import pandas as pd
import numpy as np
import re
import unicodedata

PARADEROS_CANONICOS = ["OXXO-Héroes", "Héroes", "Virrey", "Polo", "Virrey + Polo"]


def _strip_accents(s):
    if not isinstance(s, str):
        return s
    return "".join(c for c in unicodedata.normalize("NFKD", s)
                   if not unicodedata.combining(c))


def _norm(s):
    if pd.isna(s):
        return ""
    return _strip_accents(str(s).strip().upper())


def clasificar_estado(paradero_texto: str) -> str:
    t = _norm(paradero_texto)
    if "NO SE ALCANZO" in t or "CONGESTION" in t:
        return "No realizado"
    if "NO SALIERON" in t:
        return "Ejecutado sin usuarios"
    return "Ejecutado con usuarios"


def identificar_paradero(paradero_texto: str, jornada: str):
    """
    Devuelve el paradero/combinación canónico.
      - 'OXXO'+'HEROE' juntos -> 'OXXO-Héroes'   (solo Mañana)
      - 'VIRREY'+'POLO' juntos -> 'Virrey + Polo' (solo Tarde)
      - 'VIRREY' solo -> 'Virrey'
      - 'HEROE' solo  -> 'Héroes'
      - 'POLO' solo   -> 'Polo'
    """
    t = _norm(paradero_texto)
    j = _norm(jornada)
    if not t or "NO SALIERON" in t or "NO SE ALCANZO" in t:
        return None

    tiene_oxxo   = "OXXO" in t
    tiene_heroe  = "HEROE" in t or "HÉROE" in t
    tiene_virrey = "VIRREY" in t or "VIRRE" in t
    tiene_polo   = "POLO" in t

    if tiene_oxxo and tiene_heroe:
        return "OXXO-Héroes"
    if tiene_virrey and tiene_polo and j == "TARDE":
        return "Virrey + Polo"
    if tiene_virrey:
        return "Virrey"
    if tiene_heroe:
        return "Héroes"
    if tiene_polo:
        return "Polo"
    return None


def _to_time_min(s):
    if pd.isna(s):
        return np.nan
    if hasattr(s, "hour") and hasattr(s, "minute"):
        h, mi, se = s.hour, s.minute, getattr(s, "second", 0)
        return np.nan if (h == 0 and mi == 0 and se == 0) else h*60 + mi + se/60
    m = re.match(r"^(\d{1,2}):(\d{2})(?::(\d{2}))?", str(s).strip())
    if not m:
        return np.nan
    h, mi, se = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
    if h == 0 and mi == 0 and se == 0:
        return np.nan
    return h*60 + mi + se/60


def clean_and_validate(df: pd.DataFrame, festivos=None) -> dict:
    alerts, report = [], {}
    df = df.copy()

    # Fechas
    df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce")
    bad = int(df["fecha"].isna().sum())
    if bad:
        alerts.append(f"{bad} filas sin fecha válida (excluidas).")
    df = df[df["fecha"].notna()].copy()

    # Textos
    for c in ["recorrido", "jornada", "paradero_texto"]:
        df[c] = df[c].apply(lambda x: x.strip() if isinstance(x, str) else x)
    df["recorrido"] = df["recorrido"].astype(str).str.upper().str.strip()
    df["jornada"]   = df["jornada"].astype(str).str.upper().str.strip()

    # Usuarios
    df["usuarios"] = pd.to_numeric(df["usuarios"], errors="coerce").fillna(0)

    # Estado
    df["estado_inferido"] = df["paradero_texto"].apply(clasificar_estado)

    # Paradero canónico
    df["paradero_canonico"] = df.apply(
        lambda r: identificar_paradero(r["paradero_texto"], r["jornada"]), axis=1)

    # Duración real
    def _dur(row):
        a = _to_time_min(row.get("hora_inicio_real"))
        b = _to_time_min(row.get("hora_llegada_real"))
        if pd.isna(a) or pd.isna(b):
            return np.nan
        d = b - a
        if d < 0:
            d += 24*60
        if d <= 0 or d > 300:
            return np.nan
        return d
    df["duracion_min"] = df.apply(_dur, axis=1)

    # Tipo de día
    if "tipo_dia" not in df.columns or df["tipo_dia"].isna().all():
        fest = festivos or set()
        def _tipo(r):
            d = r["fecha"].date()
            if d in fest:                return "FESTIVO"
            if r["fecha"].weekday() >= 5: return "NO HÁBIL"
            return "HÁBIL"
        df["tipo_dia"] = df.apply(_tipo, axis=1)

    # Duplicados
    dup_cols = ["fecha", "recorrido", "jornada"]
    n_dup = int(df.duplicated(subset=dup_cols, keep=False).sum())
    if n_dup:
        alerts.append(f"{n_dup} filas duplicadas por (fecha, recorrido, jornada).")
    report["duplicados"] = n_dup

    report["vacios"] = {c: int(df[c].isna().sum()) for c in df.columns}
    report["filas"] = len(df)
    report["rango_fechas"] = (df["fecha"].min(), df["fecha"].max())
    report["recorridos"] = sorted(df["recorrido"].dropna().unique().tolist())
    report["jornadas"]   = sorted(df["jornada"].dropna().unique().tolist())
    report["paraderos_canonicos"] = PARADEROS_CANONICOS
    report["alerts"] = alerts

    alerts.append(
        "El archivo no desagrega pasajeros por paradero en la combinación "
        "'Virrey + Polo'. Se reporta el total real de la combinación y, además, "
        "un promedio individual (50/50) EXPLÍCITAMENTE marcado como estimación."
    )
    return {"df": df, "report": report, "alerts": alerts}
