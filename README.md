# ¿Dónde y cuándo sobran o faltan buses en el Sistema Red de Santiago?

Proyecto aplicado de Visualización de Datos (UTEM, diciembre 2026). Dashboard interactivo en Streamlit que cruza la demanda real (subidas por paradero y media hora) con la oferta programada (GTFS) del Sistema Red, con datos abiertos del DTPM de abril de 2026.

## Cómo correrlo

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
./iniciar_dashboard.sh   # abre http://localhost:8501
```

Para regenerar los datos limpios desde los archivos crudos: `.venv/bin/python procesamiento/regenerar_datos.py` (~30 s).

## Estructura

```
visual/
├── app.py                  Dashboard: panel de KPI y gráficos
├── map_component.py        Mapa interactivo (MapLibre)
├── iniciar_dashboard.sh    Inicia el dashboard en el puerto 8501
├── requirements.txt
├── .streamlit/             Configuración de Streamlit
├── datos_raw/              Datos originales del DTPM (GTFS, subidas, zonas pagas, comunas)
├── datos_limpios/          Datos listos para el dashboard y reporte_auditoria_limpieza.json
├── procesamiento/          Limpieza y preparación de los datos
│   ├── regenerar_datos.py          Ejecuta todo el proceso en orden
│   ├── limpiar_datos_red.py        Funciones de limpieza y auditoría
│   ├── generar_datos_horarios.py   Cruce oferta–demanda, variables y clasificación
│   ├── generar_zonas_santiago.py   Polígonos de las 5 zonas
│   ├── generar_flota_en_calle.py   Buses en circulación simultánea
│   ├── enriquecer_zonas_pagas.py   Zonas pagas oficiales
│   └── Limpieza_Sistema_Red_DTPM.ipynb   Notebook de la limpieza
├── entregables/
│   ├── Informe_Red_Santiago.docx
│   ├── Bitacora_limpieza_Red_Santiago.docx
│   ├── Presentacion_Red_Santiago.pdf
│   └── presentacion_fuente/        Fuentes HTML/CSS de las 11 láminas
└── docs/
    └── Pauta_Proyecto.pdf          Pauta del curso
```

## Fuentes

Directorio de Transporte Público Metropolitano (DTPM), Datos Abiertos: https://www.dtpm.cl
