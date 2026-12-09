#!/usr/bin/env python3
"""
Genera los polígonos geográficos limpios de las 5 zonas de Santiago
(Norte, Oriente, Centro, Poniente, Sur) disolviendo los límites comunales oficiales
de la Región Metropolitana Y recortándolos al área real de cobertura de los
11.939 paraderos del Sistema Red (evitando zonas rurales / cordillera sin servicio).
"""

from __future__ import annotations

import json
import os
from collections import defaultdict

import numpy as np
import pandas as pd
from shapely.geometry import Point, mapping, shape
from shapely.ops import unary_union

from limpiar_datos_red import COMUNA_TO_ZONA, ZONA_ORDER

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raíz del proyecto
RM_GEOJSON = os.path.join(BASE_DIR, "datos_raw", "rm_comunas.geojson")
STOPS_PARQUET = os.path.join(BASE_DIR, "datos_limpios", "red_paraderos_catalogo.parquet")
OUT_ZONAS_GEOJSON = os.path.join(BASE_DIR, "datos_limpios", "santiago_zonas.geojson")

def round_coords(obj, prec: int = 4):
    if isinstance(obj, (list, tuple)):
        if len(obj) == 2 and isinstance(obj[0], (int, float)) and isinstance(obj[1], (int, float)):
            return [round(float(obj[0]), prec), round(float(obj[1]), prec)]
        return [round_coords(x, prec) for x in obj]
    return obj


def main() -> None:
    # La columna "zona" ya viene asignada desde generar_datos_horarios.py (COMUNA_TO_ZONA)
    df_stops = pd.read_parquet(STOPS_PARQUET)

    # 1. Construir la huella real de cobertura del Sistema Red (~1.1 km alrededor de cada paradero)
    #    y rellenar pequeños huecos internos (parques/cerros urbanos) manteniendo el borde urbano real.
    pts = [Point(lon, lat).buffer(0.011, resolution=6) for lon, lat in zip(df_stops["longitud"], df_stops["latitud"])]
    red_footprint = unary_union(pts).buffer(0.005, resolution=6).buffer(-0.004, resolution=6)
    red_footprint = red_footprint.buffer(0)

    with open(RM_GEOJSON, encoding="utf-8") as f:
        rm_gj = json.load(f)

    geoms_by_zona: dict[str, list] = defaultdict(list)
    comunas_by_zona: dict[str, list[str]] = defaultdict(list)

    for ft in rm_gj["features"]:
        com = ft["properties"].get("Comuna", "").strip()
        zona = COMUNA_TO_ZONA.get(com)
        if not zona:
            continue
        geom = shape(ft["geometry"]).buffer(0)
        geoms_by_zona[zona].append(geom)
        comunas_by_zona[zona].append(com)

    features = []
    for idx, zona in enumerate(ZONA_ORDER):
        g_list = geoms_by_zona[zona]
        dissolved = unary_union(g_list).buffer(0)
        # Recortar exactamente al área real donde opera el Sistema Red
        clipped = dissolved.intersection(red_footprint).buffer(0)
        clipped = clipped.simplify(0.0011, preserve_topology=True)

        sub_s = df_stops.loc[df_stops["zona"] == zona]
        lbl_lon = round(float(sub_s["longitud"].median()), 5)
        lbl_lat = round(float(sub_s["latitud"].median()), 5)

        min_lon = round(float(np.percentile(sub_s["longitud"], 2)), 5)
        max_lon = round(float(np.percentile(sub_s["longitud"], 98)), 5)
        min_lat = round(float(np.percentile(sub_s["latitud"], 2)), 5)
        max_lat = round(float(np.percentile(sub_s["latitud"], 98)), 5)

        geom_dict = mapping(clipped)
        geom_dict["coordinates"] = round_coords(geom_dict["coordinates"], 4)

        features.append(
            {
                "type": "Feature",
                "id": idx,
                "properties": {
                    "zona": zona,
                    "n_comunas": len(comunas_by_zona[zona]),
                    "n_paraderos": int(len(sub_s)),
                    "comunas": sorted(comunas_by_zona[zona]),
                    "label_lon": lbl_lon,
                    "label_lat": lbl_lat,
                    "bbox": [[min_lon, min_lat], [max_lon, max_lat]],
                },
                "geometry": geom_dict,
            }
        )

    out_gj = {"type": "FeatureCollection", "features": features}
    with open(OUT_ZONAS_GEOJSON, "w", encoding="utf-8") as f:
        json.dump(out_gj, f, ensure_ascii=False, separators=(",", ":"))

    print(f"OK! {OUT_ZONAS_GEOJSON} recortado al área real de Red ({os.path.getsize(OUT_ZONAS_GEOJSON)/1024:.1f} KB)")
    for ft in features:
        p = ft["properties"]
        print(f"  {p['zona']:9s}: {p['n_comunas']:2d} comunas | {p['n_paraderos']:4d} paraderos | geom={ft['geometry']['type']}")


if __name__ == "__main__":
    main()
