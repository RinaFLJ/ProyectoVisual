#!/usr/bin/env python3
"""
Limpieza y normalización de las fuentes del Sistema Red (DTPM)
==============================================================
Módulo único de limpieza: todo el proceso (generar_datos_horarios.py y el notebook
Limpieza_Sistema_Red_DTPM.ipynb) usa estas mismas funciones, de modo que la bitácora
describe exactamente los datos que ve el dashboard.

Fuentes oficiales (Directorio de Transporte Público Metropolitano - dtpm.cl):
  1. Subidas_Paradero_Estacion_2026_04.xlsx (Demanda real: promedio laboral 13-17 abr 2026,
     sábado 11 abr 2026 y domingo 12 abr 2026; transacciones Bip!/QR + GPS).
  2. GTFS_20260321_v3.zip (Oferta programada V161, vigente del 21 mar al 17 abr 2026, es decir,
     la misma semana de la demanda: paraderos con lat/lon,
     recorridos, viajes, frecuencias y tiempos de paso por paradero).

Cada función devuelve, además de los datos limpios, un diccionario de auditoría con
cuántos registros se descartaron en cada filtro y por qué.
"""

from __future__ import annotations

import csv
import io
import os
import re
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raíz del proyecto
RAW_DIR = os.path.join(BASE_DIR, "datos_raw")
OUT_DIR = os.path.join(BASE_DIR, "datos_limpios")

SUBIDAS_XLSX = os.path.join(RAW_DIR, "Subidas_Paradero_Estacion_2026_04.xlsx")
# Programa vigente durante la semana de la demanda (descargado de GTFS Históricos 2026 de dtpm.cl).
# El GTFS vigente actual (GTFS_20261114_v2.zip) se conserva en datos_raw como referencia.
GTFS_ZIP = os.path.join(RAW_DIR, "GTFS_20260321_v3.zip")

# Caja geográfica de la Región Metropolitana (validación de coordenadas)
LAT_MIN, LAT_MAX = -34.2, -32.9
LON_MIN, LON_MAX = -71.4, -70.2

# Estandarización de comunas: MAYÚSCULAS del Excel -> nombre oficial con tildes
COMUNA_TITLE = {
    "BUIN": "Buin",
    "CERRILLOS": "Cerrillos",
    "CERRO NAVIA": "Cerro Navia",
    "COLINA": "Colina",
    "CONCHALÍ": "Conchalí",
    "EL BOSQUE": "El Bosque",
    "ESTACIÓN CENTRAL": "Estación Central",
    "HUECHURABA": "Huechuraba",
    "INDEPENDENCIA": "Independencia",
    "LA CISTERNA": "La Cisterna",
    "LA FLORIDA": "La Florida",
    "LA GRANJA": "La Granja",
    "LA PINTANA": "La Pintana",
    "LA REINA": "La Reina",
    "LAMPA": "Lampa",
    "LAS CONDES": "Las Condes",
    "LO BARNECHEA": "Lo Barnechea",
    "LO ESPEJO": "Lo Espejo",
    "LO PRADO": "Lo Prado",
    "MACUL": "Macul",
    "MAIPÚ": "Maipú",
    "PADRE HURTADO": "Padre Hurtado",
    "PEDRO AGUIRRE CERDA": "Pedro Aguirre Cerda",
    "PEÑALOLÉN": "Peñalolén",
    "PIRQUE": "Pirque",
    "PROVIDENCIA": "Providencia",
    "PUDAHUEL": "Pudahuel",
    "PUENTE ALTO": "Puente Alto",
    "QUILICURA": "Quilicura",
    "QUINTA NORMAL": "Quinta Normal",
    "RECOLETA": "Recoleta",
    "RENCA": "Renca",
    "SAN BERNARDO": "San Bernardo",
    "SAN JOAQUÍN": "San Joaquín",
    "SAN MIGUEL": "San Miguel",
    "SAN RAMÓN": "San Ramón",
    "SANTIAGO": "Santiago",
    "VITACURA": "Vitacura",
    "ÑUÑOA": "Ñuñoa",
}

# Agrupación territorial única del proyecto: 5 zonas de Santiago (39 comunas)
ZONA_ORDER = ["Norte", "Oriente", "Centro", "Poniente", "Sur"]
COMUNA_TO_ZONA = {
    # Norte
    "Conchalí": "Norte",
    "Huechuraba": "Norte",
    "Quilicura": "Norte",
    "Renca": "Norte",
    "Colina": "Norte",
    "Lampa": "Norte",
    # Oriente
    "Providencia": "Oriente",
    "Las Condes": "Oriente",
    "Vitacura": "Oriente",
    "Lo Barnechea": "Oriente",
    "La Reina": "Oriente",
    "Ñuñoa": "Oriente",
    "Macul": "Oriente",
    "Peñalolén": "Oriente",
    # Centro
    "Santiago": "Centro",
    "Estación Central": "Centro",
    "Independencia": "Centro",
    "Recoleta": "Centro",
    "San Miguel": "Centro",
    "San Joaquín": "Centro",
    "Pedro Aguirre Cerda": "Centro",
    "Quinta Normal": "Centro",
    # Poniente
    "Maipú": "Poniente",
    "Pudahuel": "Poniente",
    "Cerrillos": "Poniente",
    "Cerro Navia": "Poniente",
    "Lo Prado": "Poniente",
    "Padre Hurtado": "Poniente",
    # Sur
    "La Florida": "Sur",
    "Puente Alto": "Sur",
    "La Cisterna": "Sur",
    "El Bosque": "Sur",
    "Lo Espejo": "Sur",
    "San Bernardo": "Sur",
    "San Ramón": "Sur",
    "La Granja": "Sur",
    "La Pintana": "Sur",
    "Buin": "Sur",
    "Pirque": "Sur",
}

# Estandarización del tipo de día: (etiqueta con tilde, service_id GTFS, fecha ISO de referencia)
TIPO_DIA_NORM = {
    "LABORAL": ("Laboral", "L", "2026-04-15"),
    "SABADO": ("Sábado", "S", "2026-04-11"),
    "DOMINGO": ("Domingo", "D", "2026-04-12"),
}

XLSX_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def hms_to_secs(hms: str) -> int:
    """'25:10:00' -> segundos. El GTFS usa horas >= 24 para viajes post-medianoche."""
    h, m, s = hms.strip().split(":")
    return int(h) * 3600 + int(m) * 60 + int(s)


def clean_stop_name(stop_id: str, raw_name: str) -> str:
    name = raw_name.strip()
    # Quita prefijo redundante como "PD1641-Parada 7 / (M) Macul"
    prefix = stop_id + "-"
    if name.upper().startswith(prefix.upper()):
        name = name[len(prefix):].strip()
    return re.sub(r"\s+", " ", name)


def add_interval_to_slots(start_sec: int, end_sec: int, headway_sec: float, target_48: list):
    """
    Distribuye los buses programados de un intervalo [start_sec, end_sec) con frecuencia
    headway_sec en los 48 tramos de media hora del día. Los tiempos >= 24:00 se pliegan
    al día (módulo 24 h), así los servicios nocturnos caen en su hora real.
    """
    if headway_sec <= 0 or end_sec <= start_sec:
        return
    cur = start_sec
    while cur < end_sec:
        day_start = (cur // 86400) * 86400
        seg_end = min(end_sec, day_start + 86400)
        local_start = cur - day_start
        local_end = seg_end - day_start
        for s in range(local_start // 1800, (local_end - 1) // 1800 + 1):
            ov_start = max(local_start, s * 1800)
            ov_end = min(local_end, (s + 1) * 1800)
            if ov_end > ov_start:
                target_48[s] += (ov_end - ov_start) / headway_sec
        cur = seg_end


def iter_xlsx_rows(z: zipfile.ZipFile, sheet_path: str):
    """Lee una hoja xlsx en streaming (el Excel de subidas pesa ~29 MB) -> dict columna->texto."""
    ss: list[str] = []
    if "xl/sharedStrings.xml" in z.namelist():
        for _, elem in ET.iterparse(z.open("xl/sharedStrings.xml"), events=("end",)):
            if elem.tag.endswith("}si"):
                ss.append("".join(elem.itertext()))
                elem.clear()
    with z.open(sheet_path) as sf:
        for _, elem in ET.iterparse(sf, events=("end",)):
            if not elem.tag.endswith("}row"):
                continue
            r_idx = int(elem.attrib.get("r", 0))
            vals: dict[str, str] = {}
            for c in elem:
                col = "".join(ch for ch in c.attrib.get("r", "") if ch.isalpha())
                v_el = c.find(XLSX_NS + "v")
                if v_el is None or v_el.text is None:
                    vals[col] = ""
                else:
                    vals[col] = ss[int(v_el.text)] if c.attrib.get("t") == "s" else v_el.text
            elem.clear()
            yield r_idx, vals


def cargar_paraderos_gtfs(z: zipfile.ZipFile) -> tuple[dict[str, dict], dict]:
    """stops.txt -> {stop_id: {nombre, lat, lon}} solo con coordenadas válidas en la RM."""
    stops_meta: dict[str, dict] = {}
    total = sin_coord = fuera_rm = 0
    with z.open("stops.txt") as f:
        for row in csv.DictReader(io.TextIOWrapper(f, "utf-8-sig")):
            total += 1
            sid = row["stop_id"].strip().upper()
            try:
                lat = float(row["stop_lat"])
                lon = float(row["stop_lon"])
            except ValueError:
                sin_coord += 1
                continue
            if not (LAT_MIN <= lat <= LAT_MAX and LON_MIN <= lon <= LON_MAX):
                fuera_rm += 1
                continue
            stops_meta[sid] = {
                "nombre": clean_stop_name(sid, row["stop_name"]),
                "lat": round(lat, 6),
                "lon": round(lon, 6),
            }
    audit = {
        "paraderos_en_stops_txt": total,
        "paraderos_sin_coordenadas": sin_coord,
        "paraderos_fuera_de_la_rm": fuera_rm,
        "paraderos_validos": len(stops_meta),
    }
    return stops_meta, audit


def cargar_subidas(stops_meta: dict[str, dict]) -> tuple[dict, dict[str, str], dict]:
    """
    Limpia la hoja de subidas (sheet3) y devuelve:
      demand_48[(service_id, paradero)] = [subidas por cada media hora 0..47]
      stop_comuna[paradero] = comuna estandarizada
      audit = conteo de registros descartados en cada paso
    Columnas usadas: A=Tipo_dia, B=Modo, D=Paradero (SIMIT), E=Comuna, F=Media_hora, G=Subidas.
    """
    demand_48: dict[tuple[str, str], list[float]] = defaultdict(lambda: [0.0] * 48)
    stop_comuna: dict[str, str] = {}
    seen: set[tuple[str, str, int]] = set()
    obsoletos: set[str] = set()
    c = defaultdict(int)
    comunas_sin_zona: set[str] = set()

    with zipfile.ZipFile(SUBIDAS_XLSX) as z:
        for r_idx, vals in iter_xlsx_rows(z, "xl/worksheets/sheet3.xml"):
            if r_idx == 1:  # encabezado
                continue
            c["filas_crudas"] += 1

            # 1) Alcance: solo buses (Metro y Tren no tienen paradero SIMIT)
            if vals.get("B", "").strip().upper() != "BUS":
                c["excluidas_metro_tren"] += 1
                continue

            td_raw = vals.get("A", "").strip().upper()
            simit = vals.get("D", "").strip().upper()
            com_raw = vals.get("E", "").strip().upper()

            # 2) Nulos y valores centinela que deja el DTPM cuando falla el GPS
            if not simit or simit == "SIN_SIMIT" or not com_raw or com_raw == "SIN_COMUNA":
                c["excluidas_nulos_centinela"] += 1
                continue
            if td_raw not in TIPO_DIA_NORM:
                c["excluidas_tipo_dia_invalido"] += 1
                continue

            # 3) Cruce con el GTFS: paraderos de la demanda sin coordenadas válidas en el programa
            if simit not in stops_meta:
                c["excluidas_paradero_obsoleto"] += 1
                obsoletos.add(simit)
                continue

            # 4) Valores no numéricos o subidas <= 0
            try:
                sub = float(vals.get("G", "").strip())
                mh_frac = float(vals.get("F", "").strip())
            except ValueError:
                c["excluidas_valor_no_numerico"] += 1
                continue
            if sub <= 0:
                c["excluidas_subidas_cero_o_negativas"] += 1
                continue

            # 5) Formato: Media_hora viene como fracción decimal de día de Excel -> tramo 0..47
            slot = ((int(round(mh_frac * 1440.0)) % 1440) // 30) % 48

            # 6) Duplicados por llave (tipo_dia, paradero, media hora)
            key = (td_raw, simit, slot)
            if key in seen:
                c["excluidas_duplicadas"] += 1
                continue
            seen.add(key)

            comuna = COMUNA_TITLE.get(com_raw, com_raw.title())
            if comuna not in COMUNA_TO_ZONA:
                comunas_sin_zona.add(comuna)
            _, svc, _ = TIPO_DIA_NORM[td_raw]
            stop_comuna[simit] = comuna
            demand_48[(svc, simit)][slot] += sub
            c["subidas_validas_total"] += sub

    if comunas_sin_zona:
        raise ValueError(f"Comunas sin zona asignada en COMUNA_TO_ZONA: {sorted(comunas_sin_zona)}")

    audit = {
        "filas_crudas_totales": c["filas_crudas"],
        "excluidas_metro_y_tren": c["excluidas_metro_tren"],
        "excluidas_nulos_o_centinela_SIN_SIMIT_SIN_COMUNA": c["excluidas_nulos_centinela"],
        "excluidas_tipo_dia_invalido": c["excluidas_tipo_dia_invalido"],
        "excluidas_paraderos_obsoletos_no_en_gtfs": c["excluidas_paradero_obsoleto"],
        "paraderos_obsoletos_unicos": len(obsoletos),
        "excluidas_valor_no_numerico": c["excluidas_valor_no_numerico"],
        "excluidas_subidas_cero_o_negativas": c["excluidas_subidas_cero_o_negativas"],
        "excluidas_duplicadas": c["excluidas_duplicadas"],
        "filas_validas_paradero_mediahora": len(seen),
        "paraderos_con_demanda": len(stop_comuna),
        "comunas": len(set(stop_comuna.values())),
        "subidas_validas_total": round(c["subidas_validas_total"], 1),
    }
    return demand_48, stop_comuna, audit
