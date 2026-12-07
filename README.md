# ¿Dónde y cuándo sobran o faltan buses en el Sistema Red de Santiago?

Proyecto aplicado de Visualización de Datos (UTEM, diciembre 2026). Dashboard interactivo en Streamlit que cruza la demanda real (subidas por paradero y media hora) con la oferta programada (GTFS) del Sistema Red, con datos abiertos del DTPM de abril de 2026.

## Cómo correrlo

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
./iniciar_dashboard.sh   # abre http://localhost:8501
```

Para regenerar los datos limpios desde los archivos crudos: `.venv/bin/python regenerar_datos.py` (~30 s).

## Contenido

| Archivo | Qué hace |
| --- | --- |
| `app.py` | Dashboard: panel de KPI y gráficos |
| `map_component.py` | Mapa interactivo (MapLibre) |
| `limpiar_datos_red.py` | Funciones de limpieza y auditoría |
| `generar_datos_horarios.py` | Cruce oferta–demanda, variables calculadas y clasificación |
| `generar_zonas_santiago.py`, `generar_flota_en_calle.py`, `enriquecer_zonas_pagas.py` | Zonas, flota en calle y zonas pagas |
| `regenerar_datos.py` | Ejecuta todo el proceso en orden |
| `Limpieza_Sistema_Red_DTPM.ipynb` | Notebook de la limpieza |
| `datos_raw/` | Datos originales del DTPM |
| `datos_limpios/` | Datos listos para el dashboard y `reporte_auditoria_limpieza.json` |
| `entregables/` | Informe, bitácora y fuentes de la presentación |

## Fuentes

Directorio de Transporte Público Metropolitano (DTPM), Datos Abiertos: https://www.dtpm.cl
