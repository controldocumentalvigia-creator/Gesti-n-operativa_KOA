"""
Carga de la hoja operativa real 'seguimiento_h_op' (KOA/Vigía).
Rango real: hasta 2026-11-30.
"""
import pandas as pd

COLUMN_MAP = {
    "jornada_codigo":    "Tipo de jornada",
    "fecha":             "DIA DEL SERVICIO",
    "recorrido":         "RECORRIDO",
    "jornada":           "JORNADA",
    "paradero_origen":   "PARADERO1",
    "paradero_destino":  "PARADERO2",
    "hora_inicio_prog":  "HORARIO-P1-REAL DE INICIO",
    "hora_llegada_teor": "HORARIO-P2 REAL",
    "hora_inicio_real":  "Hora de inicio R1P1",
    "hora_llegada_real": "Hora de llegada a KOA  P2",
    "usuarios":          "usuarios",
    "paradero_texto":    "PARADAS",
    "tipo_dia":          "diaop",
}

SHEET_OPERATIVA = "seguimiento_h_op"
SHEET_FESTIVOS  = "fest"

def load_excel(uploaded_file) -> dict:
    result = {"ok": False, "df": None, "mapping": {}, "sheet": None, "warnings": [], "error": None, "festivos": None}
    
    try:
        xls = pd.ExcelFile(uploaded_file)
    except Exception as e:
        result["error"] = f"No se pudo abrir el archivo: {e}"
        return result

    if SHEET_OPERATIVA not in xls.sheet_names:
        result["error"] = f"No se encontró la hoja '{SHEET_OPERATIVA}'. Hojas: {xls.sheet_names}"
        return result

    try:
        # AJUSTE CRÍTICO: Los títulos reales están en la fila 5 (índice 4)
        df = xls.parse(SHEET_OPERATIVA, header=4)
    except Exception as e:
        result["error"] = f"Error leyendo '{SHEET_OPERATIVA}': {e}"
        return result

    # Limpieza de espacios en los nombres de las columnas
    df.columns = [str(c).strip() for c in df.columns]
    
    # Validación de columnas
    faltantes = [v for v in COLUMN_MAP.values() if v not in df.columns]
    if faltantes:
        result["error"] = f"Faltan columnas esperadas: {faltantes}. Encontradas: {list(df.columns)}"
        return result

    # Renombrar a nombres lógicos para el resto del sistema
    df = df.rename(columns={v: k for k, v in COLUMN_MAP.items()})
    result["mapping"] = COLUMN_MAP
    result["sheet"] = SHEET_OPERATIVA

    # Carga de festivos
    if SHEET_FESTIVOS in xls.sheet_names:
        try:
            fest = xls.parse(SHEET_FESTIVOS, header=None)
            fest = pd.to_datetime(fest.iloc[:, 0], errors="coerce").dropna()
            result["festivos"] = set(fest.dt.date)
        except Exception:
            result["warnings"].append("No se pudo leer hoja de festivos.")

    result.update({"ok": True, "df": df})
    return result
