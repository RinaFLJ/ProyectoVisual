#!/usr/bin/env python3
"""
Generador de datasets cada 30 minutos (Paradero x Tipo_dia x Slot 0..47) — Sistema Red (DTPM):
  1. red_paraderos_catalogo.parquet        (11.939 paraderos + recorridos + Zonas Pagas)
  2. red_paraderos_por_mediahora.parquet   (Paradero x Tipo_dia x Slot 0..47)
  3. red_oferta_ruta_paradero_mh.parquet   (Oferta exacta GTFS por Recorrido x Paradero x Tipo_dia x Slot 0..47)
  4. red_recorridos_catalogo.json          (415 recorridos oficiales con nombre, color y trazado simplificado)
  5. reporte_auditoria_limpieza.json       (conteos de cada paso de limpieza + umbrales de clasificación)

La limpieza de las fuentes vive en limpiar_datos_red.py. Uso:
  python procesamiento/generar_datos_horarios.py               # proceso completo
  python procesamiento/generar_datos_horarios.py --solo-estados # solo recalcula carga y estado
"""

from __future__ import annotations

import csv
import io
import json
import os
import zipfile
from collections import defaultdict

import numpy as np
import pandas as pd

from enriquecer_zonas_pagas import load_zonas_pagas
from limpiar_datos_red import (
    COMUNA_TO_ZONA,
    GTFS_ZIP,
    LAT_MAX,
    LAT_MIN,
    LON_MAX,
    LON_MIN,
    OUT_DIR,
    add_interval_to_slots,
    cargar_paraderos_gtfs,
    cargar_subidas,
    hms_to_secs,
)


def simplify_polyline(pts: list[tuple[float, float]], min_dist_deg: float = 0.00065) -> list[list[float]]:
    if len(pts) <= 2:
        return [[round(lon, 5), round(lat, 5)] for lon, lat in pts]
    out = [pts[0]]
    last_lon, last_lat = pts[0]
    min_d2 = min_dist_deg * min_dist_deg
    for lon, lat in pts[1:-1]:
        dlon = lon - last_lon
        dlat = lat - last_lat
        if dlon * dlon + dlat * dlat >= min_d2:
            out.append((lon, lat))
            last_lon, last_lat = lon, lat
    if out[-1] != pts[-1]:
        out.append(pts[-1])
    return [[round(lon, 5), round(lat, 5)] for lon, lat in out]


def natural_route_key(rid: str):
    num = ""
    rest = ""
    for ch in rid:
        if ch.isdigit() and not rest:
            num += ch
        else:
            rest += ch
    if num:
        return (0, int(num), rest.lower())
    prefix, num2, tail = "", "", ""
    for ch in rid:
        if ch.isalpha() and not num2:
            prefix += ch.upper()
        elif ch.isdigit() and not tail:
            num2 += ch
        else:
            tail += ch.lower()
    return (1, prefix, int(num2) if num2 else 9999, tail)


# ---------------------------------------------------------------------------
# Carga por bus y clasificación de estado (paradero x tipo_dia x media hora)
# ---------------------------------------------------------------------------
MH_PARQUET = os.path.join(OUT_DIR, "red_paraderos_por_mediahora.parquet")
STOPS_PARQUET = os.path.join(OUT_DIR, "red_paraderos_catalogo.parquet")
REPORTE_JSON = os.path.join(OUT_DIR, "reporte_auditoria_limpieza.json")

# Si en un tramo hubo subidas, pasó al menos 1 bus a recogerlas. Sin este piso, los
# recorridos de baja frecuencia aportan "fracciones de bus" (ej. 0,04) y la carga se dispara.
PISO_BUSES_TRAMO = 1.0
# Un bus estándar Red lleva ~90 pasajeros: más subidas por bus en UN paradero es
# físicamente imposible y delata una inconsistencia en cómo se asignó la demanda al paradero.
CAPACIDAD_MAX_PAX_BUS = 90.0
# Umbrales relativos: percentiles de la carga observada (tramos con subidas > 0,
# toda la semana tipo), en vez de valores fijos arbitrarios.
PERCENTIL_EQUILIBRADO = 0.25
PERCENTIL_PRESION = 0.80
PERCENTIL_CRITICO = 0.95
# Volumen mínimo para que un tramo pueda ser crítico / presión (evita ruido de 1-2 personas)
MIN_SUBIDAS_CRITICO = 9.0
MIN_SUBIDAS_PRESION = 4.0


def calcular_carga_y_estado(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    sub = df["subidas"].to_numpy(dtype=np.float64)
    carga = sub / np.maximum(df["buses"].to_numpy(dtype=np.float64), PISO_BUSES_TRAMO)

    validos = carga <= CAPACIDAD_MAX_PAX_BUS
    excluidos = df.loc[~validos]
    df = df.loc[validos].reset_index(drop=True)
    sub, carga = sub[validos], carga[validos]

    p_eq, p_pr, p_cr = np.quantile(
        carga[sub > 0], [PERCENTIL_EQUILIBRADO, PERCENTIL_PRESION, PERCENTIL_CRITICO]
    )
    df["pasajeros_por_bus"] = np.round(carga, 2).astype(np.float32)
    df["estado_code"] = np.select(
        [
            (carga >= p_cr) & (sub >= MIN_SUBIDAS_CRITICO),
            (carga >= p_pr) & (sub >= MIN_SUBIDAS_PRESION),
            carga >= p_eq,
        ],
        [3, 2, 1],
        default=0,
    ).astype(np.uint8)

    info = {
        "metodo": "Carga = subidas / max(buses programados, 1) por paradero y media hora; "
                  "umbrales = percentiles de la carga en tramos con subidas > 0 (semana tipo).",
        "piso_buses_tramo": PISO_BUSES_TRAMO,
        "capacidad_max_pax_bus": CAPACIDAD_MAX_PAX_BUS,
        "umbral_equilibrado_p25": round(float(p_eq), 3),
        "umbral_alta_presion_p80": round(float(p_pr), 3),
        "umbral_deficit_critico_p95": round(float(p_cr), 3),
        "min_subidas_alta_presion": MIN_SUBIDAS_PRESION,
        "min_subidas_deficit_critico": MIN_SUBIDAS_CRITICO,
        "filas_excluidas_carga_imposible": int(len(excluidos)),
        "subidas_excluidas_carga_imposible": round(float(excluidos["subidas"].sum()), 1),
        "distribucion_estado_por_dia": {
            str(td): {
                lbl: round(float((g["estado_code"] == code).mean()), 4)
                for code, lbl in [(3, "Déficit Crítico"), (2, "Alta Presión"), (1, "Equilibrado"), (0, "Sobreoferta")]
            }
            for td, g in df.groupby("tipo_dia", observed=True)
        },
    }
    return df, info


def umbrales_zona(df_mh_stops: pd.DataFrame, df_stops: pd.DataFrame) -> dict:
    """
    Mismo criterio de percentiles, aplicado a la carga agregada de cada zona
    (suma de subidas / suma de pasadas de bus) en cada tipo de día y media hora.
    El mapa usa estos umbrales para rotular las 5 zonas.
    """
    g = (
        df_mh_stops.merge(df_stops[["stop_idx", "zona"]], on="stop_idx")
        .groupby(["tipo_dia", "zona", "slot"], observed=True)[["subidas", "buses"]]
        .sum()
    )
    carga = (g["subidas"] / g["buses"]).to_numpy()
    p_eq, p_pr, p_cr = np.quantile(carga, [PERCENTIL_EQUILIBRADO, PERCENTIL_PRESION, PERCENTIL_CRITICO])
    return {
        "equilibrado": round(float(p_eq), 3),
        "alta_presion": round(float(p_pr), 3),
        "sobrecarga": round(float(p_cr), 3),
    }


def clasificar_y_guardar(df_mh_stops: pd.DataFrame, df_stops: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    df_mh_stops, info = calcular_carga_y_estado(df_mh_stops)
    info["umbrales_zona_pasadas"] = umbrales_zona(df_mh_stops, df_stops)
    df_mh_stops.to_parquet(MH_PARQUET, index=False)
    return df_mh_stops, info


def solo_reclasificar() -> None:
    """Recalcula carga y estado sobre el parquet existente (sin releer GTFS ni Excel)."""
    _, info = clasificar_y_guardar(pd.read_parquet(MH_PARQUET), pd.read_parquet(STOPS_PARQUET))
    with open(REPORTE_JSON, encoding="utf-8") as f:
        reporte = json.load(f)
    reporte["clasificacion"] = info
    with open(REPORTE_JSON, "w", encoding="utf-8") as f:
        json.dump(reporte, f, ensure_ascii=False, indent=2)
    print(json.dumps(info, ensure_ascii=False, indent=2))


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    print("1/4 Cargando GTFS vigente (oferta cada 30 min por ruta, paraderos y trazados)...")

    routes_info: dict[str, dict] = {}
    trip_meta: dict[str, tuple[str, str]] = {}
    route_shape_ids: dict[str, dict[str, str]] = defaultdict(dict)
    trip_freqs: dict[str, list[tuple[int, int, float]]] = defaultdict(list)
    frecuencias_post_medianoche = 0

    with zipfile.ZipFile(GTFS_ZIP) as z:
        stops_meta, audit_gtfs = cargar_paraderos_gtfs(z)

        with z.open("routes.txt") as f:
            for row in csv.DictReader(io.TextIOWrapper(f, "utf-8-sig")):
                if row["route_type"].strip() == "3":
                    rid = row["route_id"].strip()
                    raw_col = row.get("route_color", "").strip().lstrip("#")
                    color = f"#{raw_col}" if len(raw_col) == 6 else "#E11D48"
                    routes_info[rid] = {
                        "id": rid,
                        "name": row.get("route_long_name", "").strip() or rid,
                        "color": color,
                    }

        with z.open("trips.txt") as f:
            for row in csv.DictReader(io.TextIOWrapper(f, "utf-8-sig")):
                rid = row["route_id"].strip()
                svc = row["service_id"].strip()
                if rid in routes_info and svc in ("L", "S", "D"):
                    trip_meta[row["trip_id"].strip()] = (rid, svc)
                    sh_id = row.get("shape_id", "").strip()
                    dir_id = row.get("direction_id", "0").strip() or "0"
                    if sh_id and dir_id not in route_shape_ids[rid]:
                        route_shape_ids[rid][dir_id] = sh_id

        needed_shapes = {sh for d in route_shape_ids.values() for sh in d.values()}
        raw_shapes: dict[str, list[tuple[int, float, float]]] = defaultdict(list)
        with z.open("shapes.txt") as f:
            for row in csv.DictReader(io.TextIOWrapper(f, "utf-8-sig")):
                sh_id = row["shape_id"].strip()
                if sh_id not in needed_shapes:
                    continue
                try:
                    seq = int(row["shape_pt_sequence"])
                    lat = float(row["shape_pt_lat"])
                    lon = float(row["shape_pt_lon"])
                except ValueError:
                    continue
                if LAT_MIN <= lat <= LAT_MAX and LON_MIN <= lon <= LON_MAX:
                    raw_shapes[sh_id].append((seq, lon, lat))

        with z.open("frequencies.txt") as f:
            for row in csv.DictReader(io.TextIOWrapper(f, "utf-8-sig")):
                tid = row["trip_id"].strip()
                if tid not in trip_meta:
                    continue
                s_sec = hms_to_secs(row["start_time"])
                e_sec = hms_to_secs(row["end_time"])
                if s_sec >= 86400 or e_sec >= 86400:
                    frecuencias_post_medianoche += 1
                trip_freqs[tid].append((s_sec, e_sec, float(row["headway_secs"])))

        supply_route_48: dict[tuple[str, str, str], list[float]] = defaultdict(lambda: [0.0] * 48)
        routes_by_stop: dict[str, set[str]] = defaultdict(set)

        with z.open("stop_times.txt") as f:
            for row in csv.DictReader(io.TextIOWrapper(f, "utf-8-sig")):
                tid = row["trip_id"].strip()
                if tid not in trip_meta:
                    continue
                freqs = trip_freqs.get(tid)
                if not freqs:
                    continue
                stop_id = row["stop_id"].strip().upper()
                if stop_id not in stops_meta:
                    continue
                rid, svc = trip_meta[tid]
                offset_sec = hms_to_secs(row["arrival_time"])
                slots = supply_route_48[(svc, rid, stop_id)]
                routes_by_stop[stop_id].add(rid)
                for s_sec, e_sec, hw in freqs:
                    add_interval_to_slots(s_sec + offset_sec, e_sec + offset_sec, hw, slots)

    audit_gtfs.update(
        {
            "recorridos_bus": len(routes_info),
            "viajes_bus_laboral_sabado_domingo": len(trip_meta),
            "frecuencias_post_medianoche_normalizadas": frecuencias_post_medianoche,
        }
    )

    print("2/4 Leyendo y limpiando demanda real cada 30 min (Subidas_Paradero_Estacion_2026_04.xlsx)...")
    demand_48, stop_comuna, audit_subidas = cargar_subidas(stops_meta)

    print("3/4 Generando tablas de paraderos (con Zonas Pagas) y oferta/demanda cada 30 min...")
    zp_map = load_zonas_pagas()

    laboral_totals = {
        simit: sum(demand_48.get(("L", simit), [0.0] * 48))
        for simit in stop_comuna
    }
    lab_vals = sorted(laboral_totals.values())
    p99_stop = lab_vals[int(len(lab_vals) * 0.99)] if lab_vals else 2287.0

    stops_sorted = sorted(stop_comuna.keys())
    stop_to_idx = {sid: i for i, sid in enumerate(stops_sorted)}

    active_routes_set: set[str] = set()
    stop_rows = []
    for idx, sid in enumerate(stops_sorted):
        meta = stops_meta[sid]
        com = stop_comuna[sid]
        es_intermodal = (
            "INTERMODAL" in meta["nombre"].upper()
            or laboral_totals.get(sid, 0.0) >= p99_stop
        )
        r_sorted = sorted(routes_by_stop.get(sid, set()), key=natural_route_key)
        active_routes_set.update(r_sorted)
        top_r = ", ".join(r_sorted[:6]) + ("..." if len(r_sorted) > 6 else "")
        all_r = ",".join(r_sorted)

        zp_info = zp_map.get(sid)
        stop_rows.append(
            {
                "stop_idx": idx,
                "codigo_paradero": sid,
                "nombre_paradero": meta["nombre"],
                "comuna": com,
                "zona": COMUNA_TO_ZONA[com],
                "tipo_paradero": "Nodo Mayor / Intermodal" if es_intermodal else "Paradero Regular",
                "latitud": meta["lat"],
                "longitud": meta["lon"],
                "recorridos_principales": top_r,
                "recorridos_todos": all_r,
                "es_zona_paga": bool(zp_info is not None),
                "zp_horario_laboral": " · ".join(sorted(zp_info["L_iv"])) if zp_info else "",
                "zp_horario_sabado": " · ".join(sorted(zp_info["S_iv"])) if zp_info else "",
                "zp_horario_domingo": " · ".join(sorted(zp_info["D_iv"])) if zp_info else "",
                "zp_mask_laboral": np.uint32(zp_info["L_mask"] if zp_info else 0),
                "zp_mask_sabado": np.uint32(zp_info["S_mask"] if zp_info else 0),
                "zp_mask_domingo": np.uint32(zp_info["D_mask"] if zp_info else 0),
            }
        )

    df_stops_meta = pd.DataFrame(stop_rows)
    df_stops_meta.to_parquet(STOPS_PARQUET, index=False)

    svc_label = {"L": "Laboral", "S": "Sábado", "D": "Domingo"}
    routes_sorted = sorted(active_routes_set, key=natural_route_key)
    route_to_cat = pd.CategoricalDtype(categories=routes_sorted)

    # Catálogo de recorridos para el mapa: nombre, color y un trazado simplificado por sentido
    route_shapes_out: dict[str, list] = {}
    for rid in routes_sorted:
        polylines = []
        for dir_id in sorted(route_shape_ids.get(rid, {})):
            pts = raw_shapes.get(route_shape_ids[rid][dir_id], [])
            if len(pts) >= 2:
                polylines.append(simplify_polyline([(lon, lat) for _, lon, lat in sorted(pts)]))
        route_shapes_out[rid] = polylines
    with open(os.path.join(OUT_DIR, "red_recorridos_catalogo.json"), "w", encoding="utf-8") as f:
        json.dump(
            {"routes": [routes_info[r] for r in routes_sorted], "shapes": route_shapes_out},
            f,
            ensure_ascii=False,
            separators=(",", ":"),
        )

    rs_td, rs_sl, rs_rid, rs_sid, rs_bus = [], [], [], [], []
    stop_total_48: dict[tuple[str, int], list[float]] = defaultdict(lambda: [0.0] * 48)
    stop_nroutes_48: dict[tuple[str, int], list[int]] = defaultdict(lambda: [0] * 48)

    for (svc, rid, sid), slots in supply_route_48.items():
        s_idx = stop_to_idx.get(sid)
        if s_idx is None:
            continue
        td = svc_label[svc]
        tot_arr = stop_total_48[(svc, s_idx)]
        nr_arr = stop_nroutes_48[(svc, s_idx)]
        for sl in range(48):
            b_sl = slots[sl]
            if b_sl <= 0.03:
                continue
            tot_arr[sl] += b_sl
            nr_arr[sl] += 1
            rs_td.append(td)
            rs_sl.append(sl)
            rs_rid.append(rid)
            rs_sid.append(s_idx)
            rs_bus.append(round(b_sl, 2))

    df_route_supply_mh = pd.DataFrame(
        {
            "tipo_dia": pd.Categorical(rs_td, categories=["Laboral", "Sábado", "Domingo"]),
            "slot": np.array(rs_sl, dtype=np.uint8),
            "route_id": pd.Categorical(rs_rid, dtype=route_to_cat),
            "stop_idx": np.array(rs_sid, dtype=np.uint16),
            "buses_ruta": np.array(rs_bus, dtype=np.float32),
        }
    )
    route_supply_parquet = os.path.join(OUT_DIR, "red_oferta_ruta_paradero_mh.parquet")
    df_route_supply_mh.to_parquet(route_supply_parquet, index=False)

    rec_td, rec_sl, rec_sid, rec_sub, rec_bus, rec_nr = [], [], [], [], [], []
    # Subidas registradas en tramos donde el GTFS no programa buses (demanda asignada a un paradero
    # que en ese horario no tiene recorridos programados):
    # no se puede medir carga sin oferta, así que quedan fuera y se informan en la auditoría.
    subidas_sin_oferta = 0.0
    tramos_sin_oferta = 0
    for (svc, sid), d48 in demand_48.items():
        tot_arr = stop_total_48.get((svc, stop_to_idx[sid]))
        for sl in range(48):
            if d48[sl] > 0 and (not tot_arr or tot_arr[sl] <= 0.03):
                subidas_sin_oferta += d48[sl]
                tramos_sin_oferta += 1
    for svc in ("L", "S", "D"):
        td = svc_label[svc]
        for s_idx, sid in enumerate(stops_sorted):
            tot_arr = stop_total_48.get((svc, s_idx))
            if not tot_arr:
                continue
            nr_arr = stop_nroutes_48[(svc, s_idx)]
            d48 = demand_48.get((svc, sid))
            for sl in range(48):
                buses_sl = tot_arr[sl]
                if buses_sl <= 0.03:
                    continue
                sub_sl = d48[sl] if d48 else 0.0
                rec_td.append(td)
                rec_sl.append(sl)
                rec_sid.append(s_idx)
                rec_sub.append(round(sub_sl, 2))
                rec_bus.append(round(buses_sl, 2))
                rec_nr.append(nr_arr[sl])

    df_mh_stops = pd.DataFrame(
        {
            "tipo_dia": pd.Categorical(rec_td, categories=["Laboral", "Sábado", "Domingo"]),
            "slot": np.array(rec_sl, dtype=np.uint8),
            "stop_idx": np.array(rec_sid, dtype=np.uint16),
            "subidas": np.array(rec_sub, dtype=np.float32),
            "buses": np.array(rec_bus, dtype=np.float32),
            "n_recorridos_activos": np.array(rec_nr, dtype=np.uint8),
        }
    )

    buses_arr = df_mh_stops["buses"].to_numpy()
    nr_arr_np = np.maximum(df_mh_stops["n_recorridos_activos"].to_numpy(), 1)
    # En un tramo de 30 minutos: frecuencia (min entre buses) = 30 / buses_en_30min
    df_mh_stops["intervalo_espera_min"] = np.round(np.minimum(30.0 / buses_arr, 180.0), 1).astype(np.float32)
    df_mh_stops["frec_media_ruta_min"] = np.round(
        np.minimum(30.0 / (buses_arr / nr_arr_np), 180.0), 1
    ).astype(np.float32)

    df_mh_stops, info_estados = clasificar_y_guardar(df_mh_stops, df_stops_meta)
    mh_parquet = MH_PARQUET

    reporte = {
        "fuentes": {
            "demanda": "Subidas_Paradero_Estacion_2026_04.xlsx (DTPM, promedio laboral 13-17 abr 2026, sáb 11 y dom 12 abr)",
            "oferta": "GTFS_20260321_v3.zip (DTPM, programa V161 vigente del 21 mar al 17 abr 2026)",
            "zonas_pagas": "Base_Dato_ZP_31-07-2025_L436.xlsx (DTPM)",
            "limites_comunales": "rm_comunas.geojson",
        },
        "gtfs": audit_gtfs,
        "subidas": audit_subidas,
        "integracion": {
            "tramos_con_demanda_sin_oferta_programada_excluidos": tramos_sin_oferta,
            "subidas_en_tramos_sin_oferta_excluidas": round(subidas_sin_oferta, 1),
            "paraderos_catalogo": len(df_stops_meta),
            "paraderos_por_zona": {
                z: int(n) for z, n in df_stops_meta["zona"].value_counts().items()
            },
            "paraderos_nodo_mayor_intermodal": int(
                (df_stops_meta["tipo_paradero"] == "Nodo Mayor / Intermodal").sum()
            ),
            "umbral_p99_nodo_mayor_subidas_dia_laboral": round(float(p99_stop), 1),
            "paraderos_zona_paga": int(df_stops_meta["es_zona_paga"].sum()),
            "filas_dataset_paradero_mediahora": len(df_mh_stops),
            "columnas_dataset_paradero_mediahora": len(df_mh_stops.columns),
            "nulos_dataset_paradero_mediahora": int(df_mh_stops.isna().sum().sum()),
            "variables_calculadas": [
                "buses (pasadas de bus programadas por paradero en la media hora, desde GTFS)",
                "n_recorridos_activos",
                "intervalo_espera_min = 30 / buses",
                "frec_media_ruta_min = 30 / (buses / n_recorridos_activos)",
                "pasajeros_por_bus = subidas / max(buses, 1)",
                "estado_code (Sobreoferta / Equilibrado / Alta Presión / Déficit Crítico)",
                "zona (5 zonas de Santiago a partir de la comuna)",
                "tipo_paradero (Nodo Mayor / Intermodal vs. Regular)",
                "es_zona_paga + horarios",
            ],
        },
        "clasificacion": info_estados,
    }
    with open(REPORTE_JSON, "w", encoding="utf-8") as f:
        json.dump(reporte, f, ensure_ascii=False, indent=2)
    print(json.dumps(reporte, ensure_ascii=False, indent=2))

    print("4/4 Verificando PG1751 + G02 a las 08:00 y 08:30 (Laboral)...")
    print(f"OK! Paraderos 30min : {len(df_mh_stops):,} filas ({os.path.getsize(mh_parquet)/1024/1024:.2f} MB)")
    print(f"OK! Oferta ruta 30m : {len(df_route_supply_mh):,} filas ({os.path.getsize(route_supply_parquet)/1024/1024:.2f} MB)")

    pg_idx = stop_to_idx.get("PG1751")
    if pg_idx is not None:
        for sl in (14, 15, 16, 17, 18):
            hh, mm = (sl * 30) // 60, (sl * 30) % 60
            sub_r = df_route_supply_mh[
                (df_route_supply_mh["tipo_dia"] == "Laboral")
                & (df_route_supply_mh["slot"] == sl)
                & (df_route_supply_mh["stop_idx"] == pg_idx)
            ]
            txt = ", ".join(
                f"{r['route_id']}={r['buses_ruta']:.2f} buses (c/{30.0/r['buses_ruta']:.1f}m)"
                for _, r in sub_r.iterrows()
            )
            print(f"  PG1751 {hh:02d}:{mm:02d} -> {txt}")


if __name__ == "__main__":
    import sys

    if "--solo-estados" in sys.argv:
        solo_reclasificar()
    else:
        main()
