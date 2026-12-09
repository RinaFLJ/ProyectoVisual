#!/usr/bin/env python3
"""
Proceso completo de datos del dashboard, de punta a punta y en orden:

  1. limpiar_datos_red.py + generar_datos_horarios.py
     Limpieza de GTFS y subidas, cruce oferta-demanda cada 30 min, zonas pagas,
     clasificación de estados y reporte_auditoria_limpieza.json (base de la bitácora).
  2. generar_zonas_santiago.py  -> polígonos de las 5 zonas (santiago_zonas.geojson)
  3. generar_flota_en_calle.py  -> buses en circulación simultánea (red_flota_en_calle.json)

Uso (desde la raíz):  .venv/bin/python procesamiento/regenerar_datos.py
"""

import time

import generar_datos_horarios
import generar_flota_en_calle
import generar_zonas_santiago

PASOS = [
    ("Limpieza + datos cada 30 min + auditoría", generar_datos_horarios.main),
    ("Polígonos de las 5 zonas", generar_zonas_santiago.main),
    ("Flota en calle", generar_flota_en_calle.main),
]

if __name__ == "__main__":
    t0 = time.time()
    for i, (nombre, fn) in enumerate(PASOS, 1):
        print(f"\n=== Paso {i}/{len(PASOS)}: {nombre} ===")
        t = time.time()
        fn()
        print(f"--- listo en {time.time() - t:.0f} s")
    print(f"\nProceso completo en {time.time() - t0:.0f} s")
