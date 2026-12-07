#!/usr/bin/env python3
"""
Calcula la flota simultánea operando en calle (buses físicos en circulación)
mediante la Ley de Little (sum(dt_segmento / headway)) sobre el GTFS del proyecto (GTFS_ZIP en limpiar_datos_red.py):
  - Total Gran Santiago (por tipo_dia x 48 medias horas)
  - Por Zona (Norte, Oriente, Centro, Poniente, Sur) — la suma de zonas = total ciudad
  - Por Comuna (39 comunas)
  - Por Recorrido (415 rutas)
Salida: datos_limpios/red_flota_en_calle.json
"""

from __future__ import annotations

import csv
import io
import json
import os
import zipfile
from collections import defaultdict

import pandas as pd

from limpiar_datos_red import GTFS_ZIP, OUT_DIR, hms_to_secs

STOPS_PARQUET = os.path.join(OUT_DIR, "red_paraderos_catalogo.parquet")
OUT_JSON = os.path.join(OUT_DIR, "red_flota_en_calle.json")


def main() -> None:
    df_stops = pd.read_parquet(STOPS_PARQUET)
    stop_to_zona = dict(zip(df_stops["codigo_paradero"].astype(str), df_stops["zona"].astype(str)))
    stop_to_comuna = dict(zip(df_stops["codigo_paradero"].astype(str), df_stops["comuna"].astype(str)))

    svc_label = {"L": "Laboral", "S": "Sábado", "D": "Domingo"}

    with zipfile.ZipFile(GTFS_ZIP) as z:
        bus_routes = {
            r["route_id"].strip()
            for r in csv.DictReader(io.TextIOWrapper(z.open("routes.txt"), "utf-8-sig"))
            if r["route_type"].strip() == "3"
        }
        trip_meta: dict[str, tuple[str, str]] = {}
        for r in csv.DictReader(io.TextIOWrapper(z.open("trips.txt"), "utf-8-sig")):
            rid = r["route_id"].strip()
            svc = r["service_id"].strip()
            if rid in bus_routes and svc in svc_label:
                trip_meta[r["trip_id"].strip()] = (rid, svc)

        trip_freqs: dict[str, list[tuple[int, int, float]]] = defaultdict(list)
        for r in csv.DictReader(io.TextIOWrapper(z.open("frequencies.txt"), "utf-8-sig")):
            tid = r["trip_id"].strip()
            if tid in trip_meta:
                hw = float(r["headway_secs"])
                if hw > 0:
                    trip_freqs[tid].append((hms_to_secs(r["start_time"]), hms_to_secs(r["end_time"]), hw))

        # Agrupar secuencia de paradas por trip_id para obtener segmentos (stop_k -> stop_{k+1})
        trip_stops: dict[str, list[tuple[int, int, str]]] = defaultdict(list)
        for r in csv.DictReader(io.TextIOWrapper(z.open("stop_times.txt"), "utf-8-sig")):
            tid = r["trip_id"].strip()
            if tid not in trip_freqs:
                continue
            seq = int(r["stop_sequence"])
            arr = hms_to_secs(r["arrival_time"])
            sid = r["stop_id"].strip().upper()
            trip_stops[tid].append((seq, arr, sid))

    # Acumuladores por tipo_dia
    city = {td: [0.0] * 48 for td in svc_label.values()}
    by_zona = {td: defaultdict(lambda: [0.0] * 48) for td in svc_label.values()}
    by_comuna = {td: defaultdict(lambda: [0.0] * 48) for td in svc_label.values()}
    by_route = {td: defaultdict(lambda: [0.0] * 48) for td in svc_label.values()}

    for tid, pts in trip_stops.items():
        if len(pts) < 2:
            continue
        pts.sort(key=lambda x: x[0])
        rid, svc = trip_meta[tid]
        td = svc_label[svc]
        freqs = trip_freqs[tid]

        # Precalcular segmentos (offset_medio, dt_sec, zona, comuna)
        segs: list[tuple[int, int, str | None, str | None]] = []
        total_dur = 0
        for i in range(len(pts) - 1):
            t0, s0 = pts[i][1], pts[i][2]
            t1 = pts[i + 1][1]
            dt = t1 - t0
            if dt <= 0:
                continue
            total_dur += dt
            segs.append(((t0 + t1) // 2, dt, stop_to_zona.get(s0), stop_to_comuna.get(s0)))
        if total_dur <= 0:
            continue

        # Evaluar en el punto medio de cada tramo de 30 min (sl*1800 + 900)
        for s_sec, e_sec, hw in freqs:
            # Rango de slots potencialmente activos (incluyendo viajes post-medianoche mod 24h)
            for sl in range(48):
                t_mid = sl * 1800 + 900
                # Comprobar tanto t_mid como t_mid + 86400 (para servicios nocturnos 24:00-29:00)
                active_factor = 0
                for t_eval in (t_mid, t_mid + 86400):
                    # Un bus que salió en [s_sec, e_sec) está en el segmento (mid_off) en t_eval
                    # si s_sec <= t_eval - mid_off < e_sec
                    if e_sec + total_dur < t_eval or s_sec > t_eval:
                        continue
                    active_factor = 1
                    seg_sum = 0.0
                    for mid_off, dt, zn, com in segs:
                        dep = t_eval - mid_off
                        if s_sec <= dep < e_sec:
                            b_seg = dt / hw
                            seg_sum += b_seg
                            if zn:
                                by_zona[td][zn][sl] += b_seg
                            if com:
                                by_comuna[td][com][sl] += b_seg
                    if seg_sum > 0:
                        city[td][sl] += seg_sum
                        by_route[td][rid][sl] += seg_sum

    def round_list(arr: list[float], dec: int = 1) -> list[float]:
        return [round(v, dec) for v in arr]

    out = {
        "city": {td: [round(v) for v in arr] for td, arr in city.items()},
        "by_zona": {td: {k: [round(v) for v in arr] for k, arr in d.items()} for td, d in by_zona.items()},
        "by_comuna": {td: {k: [round(v) for v in arr] for k, arr in d.items()} for td, d in by_comuna.items()},
        "by_route": {td: {k: round_list(arr, 1) for k, arr in d.items()} for td, d in by_route.items()},
    }

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))

    print(f"OK! {OUT_JSON} ({os.path.getsize(OUT_JSON)/1024:.1f} KB)")
    for sl in (6, 14, 26, 36, 44):
        hh, mm = (sl * 30) // 60, (sl * 30) % 60
        z_str = " | ".join(f"{z}:{out['by_zona']['Laboral'].get(z, [0]*48)[sl]}" for z in ["Norte", "Oriente", "Centro", "Poniente", "Sur"])
        print(f"  Laboral {hh:02d}:{mm:02d} -> Ciudad={out['city']['Laboral'][sl]:,} buses | {z_str}")
    for rid in ("210", "G02", "282"):
        arr = out["by_route"]["Laboral"].get(rid, [0]*48)
        print(f"  Ruta {rid:3s} (Laboral) -> 07:00={arr[14]} buses | 14:00={arr[28]} buses | 18:00={arr[36]} buses")


if __name__ == "__main__":
    main()
