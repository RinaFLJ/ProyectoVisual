from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from map_component import render_santiago_map

# ---------------------------------------------------------------------------
# Configuración de página (sin panel lateral, protagonismo total del mapa)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Sistema Red Santiago — Distribución de Buses",
    page_icon="🚌",
    layout="wide",
    initial_sidebar_state="collapsed",
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "datos_limpios"
STOPS_PARQUET = DATA_DIR / "red_paraderos_catalogo.parquet"
MH_STOPS_PARQUET = DATA_DIR / "red_paraderos_por_mediahora.parquet"
ROUTE_SUPPLY_PARQUET = DATA_DIR / "red_oferta_ruta_paradero_mh.parquet"
ROUTES_JSON = DATA_DIR / "red_recorridos_catalogo.json"
ZONAS_GEOJSON = DATA_DIR / "santiago_zonas.geojson"
FLEET_JSON = DATA_DIR / "red_flota_en_calle.json"
REPORTE_JSON = DATA_DIR / "reporte_auditoria_limpieza.json"

ZONA_ORDER = ["Norte", "Oriente", "Centro", "Poniente", "Sur"]

# Un solo idioma visual en todo el dashboard: los 4 estados responden la pregunta
# "¿sobran o faltan buses?". Paleta divergente apta para daltónicos
# (rojo → naranja → gris neutro → azul; sin la combinación rojo/verde).
ESTADO_CODE_TO_LABEL = {
    3: "Faltan buses",
    2: "Presión",
    1: "Equilibrio",
    0: "Sobran buses",
}
ESTADO_ORDER = ["Faltan buses", "Presión", "Equilibrio", "Sobran buses"]

ESTADO_COLORS = {
    "Faltan buses": "#E11D48",
    "Presión": "#F59E0B",
    "Equilibrio": "#94A3B8",
    "Sobran buses": "#2563EB",
}
ESTADO_TEXT_COLORS = {
    "Faltan buses": "#FFFFFF",
    "Presión": "#0F172A",
    "Equilibrio": "#0F172A",
    "Sobran buses": "#FFFFFF",
}
METRICA_TXT = "subidas por bus"
METRICA_AYUDA = (
    "Subidas por bus = personas que suben en el paradero ÷ buses que pasan por él en la media hora. "
    "No es la ocupación del bus: mide cuánta demanda recibe cada pasada."
)

# ---------------------------------------------------------------------------
# Estilos globales
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
        header[data-testid="stHeader"] {
            height: 0px !important;
            min-height: 0px !important;
            visibility: hidden !important;
        }
        [data-testid="stSidebar"],
        [data-testid="collapsedControl"] {
            display: none !important;
        }
        .block-container {
            padding-top: 0.55rem !important;
            padding-left: 0.85rem !important;
            padding-right: 0.85rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 100% !important;
        }
        div[data-testid="stVerticalBlock"] > div {
            gap: 0.55rem;
        }

        .analytics-wrap {
            max-width: 1460px;
            margin: 1.4rem auto 0 auto;
        }
        .analytics-head {
            display: flex;
            flex-wrap: wrap;
            align-items: baseline;
            justify-content: space-between;
            gap: 0.5rem;
            border-bottom: 1px solid #E2E8F0;
            padding-bottom: 0.55rem;
            margin-bottom: 1rem;
        }
        .analytics-title {
            font-size: 1.25rem;
            font-weight: 800;
            color: #0F172A;
            margin: 0;
        }
        .analytics-meta {
            font-size: 0.84rem;
            color: #64748B;
            font-weight: 600;
        }

        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 0.9rem 1.05rem;
            box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
            border-top: 4px solid #0F172A;
            height: 100%;
        }
        .kpi-card.red { border-top-color: #E11D48; }
        .kpi-card.amber { border-top-color: #F59E0B; }
        .kpi-card.green { border-top-color: #10B981; }
        .kpi-card.slate { border-top-color: #475569; }
        .kpi-card.blue { border-top-color: #2563EB; }
        .kpi-label {
            font-size: 0.74rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #64748B;
            margin-bottom: 0.22rem;
        }
        .kpi-value {
            font-size: 1.62rem;
            font-weight: 800;
            color: #0F172A;
            line-height: 1.12;
            margin-bottom: 0.24rem;
        }
        .kpi-delta {
            font-size: 0.79rem;
            color: #475569;
            line-height: 1.3;
        }
        .kpi-badge-danger { color: #BE123C; font-weight: 700; }
        .kpi-badge-blue { color: #1D4ED8; font-weight: 700; }
        .kpi-badge-ok { color: #047857; font-weight: 700; }

        .sec-title {
            font-size: 1.05rem;
            font-weight: 800;
            color: #0F172A;
            margin: 0.9rem 0 0.12rem 0;
        }
        .g3-key { display:flex; flex-wrap:wrap; gap:6px 16px; align-items:center; margin:2px 0 8px; font-size:13px; color:#334155; }
        .g3-item { display:inline-flex; align-items:center; gap:6px; white-space:nowrap; }
        .g3-sw { display:inline-block; width:14px; height:10px; border-radius:2px; opacity:.55; }
        body.rm-page-dark .g3-key { color:#CBD5E1; }
        .sec-sub {
            font-size: 0.83rem;
            color: #64748B;
            margin-bottom: 0.45rem;
        }
        .insight-pill {
            background: #FFF1F2;
            border-left: 4px solid #E11D48;
            border-radius: 0 10px 10px 0;
            padding: 0.72rem 1rem;
            margin: 0.7rem 0 0.9rem 0;
            font-size: 0.88rem;
            color: #1E293B;
        }
        .insight-pill strong { color: #9F1239; }

        /* ---------- Panel flotante de diagnóstico sobre el mapa ---------- */
        :root { --rm-panel-w: min(620px, 46vw); }
        .st-key-panel_analisis {
            position: fixed !important;
            top: 12px;
            right: 12px;
            bottom: 12px;
            width: var(--rm-panel-w) !important;
            z-index: 999990;
            background: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 16px;
            box-shadow: 0 18px 48px rgba(15, 23, 42, 0.22);
            overflow-y: auto;
            overflow-x: hidden;
            padding: 0 16px 18px 16px;
            gap: 0.5rem !important;
            transform: translateX(calc(100% + 24px));
            visibility: hidden;
            transition: transform 0.25s ease, visibility 0s linear 0.25s;
        }
        body.rm-panel-open .st-key-panel_analisis {
            transform: none;
            visibility: visible;
            transition: transform 0.25s ease;
        }
        /* El mapa cede espacio al panel: sus controles flotantes se reacomodan solos */
        #red-map-root { transition: width 0.25s ease; }
        body.rm-panel-open #red-map-root { width: calc(100% - var(--rm-panel-w) - 10px); }

        .st-key-panel_analisis .analytics-head {
            position: sticky;
            top: 0;
            z-index: 5;
            background: #F8FAFC;
            margin: 0 -16px 0.4rem -16px;
            padding: 0.85rem 16px 0.6rem 16px;
            flex-wrap: nowrap;
            align-items: flex-start;
        }
        .st-key-panel_analisis .analytics-title { font-size: 1.08rem; line-height: 1.25; }
        .st-key-panel_analisis .analytics-meta { font-size: 0.78rem; }
        .analytics-question { font-size: 0.8rem; font-weight: 700; color: #E11D48; letter-spacing: .01em; margin-bottom: 2px; }
        body.rm-page-dark .analytics-question { color: #FB7185; }
        .st-key-panel_analisis .kpi-card { padding: 0.8rem 0.9rem; margin-bottom: 0.7rem; height: calc(100% - 0.7rem); }
        .st-key-panel_analisis .kpi-delta { font-size: 0.8rem; line-height: 1.4; }
        .st-key-panel_analisis .insight-pill { margin: 0.2rem 0 0.8rem 0; line-height: 1.5; }
        .st-key-panel_analisis [data-baseweb="tab-list"] {
            position: sticky; top: 74px; z-index: 4; background: #F8FAFC; gap: 0.3rem;
        }
        .st-key-panel_analisis [data-baseweb="tab"] { font-weight: 700; padding: 0.35rem 0.7rem; }
        .st-key-panel_analisis .sec-title:first-child { margin-top: 0.3rem; }
        .st-key-panel_analisis .kpi-value { font-size: 1.35rem; }
        .st-key-panel_analisis .sec-title { font-size: 0.98rem; margin-top: 0.7rem; }
        .rm-panel-close {
            flex-shrink: 0;
            width: 34px;
            height: 34px;
            border-radius: 10px;
            border: 1px solid #E2E8F0;
            background: #FFFFFF;
            color: #0F172A;
            font-size: 1rem;
            font-weight: 800;
            cursor: pointer;
        }
        .rm-panel-close:hover { background: #FFF1F2; color: #E11D48; border-color: #FECDD3; }

        /* ---------- Modo oscuro de la página (se activa con el mapa base "Oscuro") ---------- */
        body.rm-page-dark, body.rm-page-dark .stApp, body.rm-page-dark [data-testid="stAppViewContainer"],
        body.rm-page-dark [data-testid="stMain"] { background: #0B1120 !important; color: #E2E8F0; }
        body.rm-page-dark .st-key-panel_analisis { background: #0F172A; border-color: #1E293B; }
        body.rm-page-dark [data-testid="stButtonGroup"] button[aria-checked="false"] { background: #1E293B !important; border-color: #334155 !important; }
        body.rm-page-dark [data-testid="stButtonGroup"] button[aria-checked="false"] * { color: #CBD5E1 !important; }
        body.rm-page-dark .st-key-panel_analisis .analytics-head,
        body.rm-page-dark .st-key-panel_analisis [data-baseweb="tab-list"] { background: #0F172A; border-color: #1E293B; }
        body.rm-page-dark .analytics-title, body.rm-page-dark .sec-title,
        body.rm-page-dark .kpi-value { color: #F8FAFC; }
        body.rm-page-dark .analytics-meta, body.rm-page-dark .sec-sub,
        body.rm-page-dark .kpi-label { color: #94A3B8; }
        body.rm-page-dark .kpi-card { background: #111827; border-color: #1F2937; box-shadow: none; }
        body.rm-page-dark .kpi-card.slate { border-top-color: #94A3B8; }
        body.rm-page-dark .kpi-delta, body.rm-page-dark .kpi-delta strong { color: #CBD5E1; }
        body.rm-page-dark .kpi-value span { color: #94A3B8 !important; }
        body.rm-page-dark .kpi-badge-danger { color: #FB7185; }
        body.rm-page-dark .kpi-badge-blue { color: #60A5FA; }
        body.rm-page-dark .insight-pill { background: rgba(225, 29, 72, 0.12); color: #E2E8F0; }
        body.rm-page-dark .insight-pill strong { color: #FDA4AF; }
        body.rm-page-dark .st-key-panel_analisis [data-baseweb="tab"] p { color: #CBD5E1; }
        body.rm-page-dark .st-key-panel_analisis [data-baseweb="tab"][aria-selected="true"] p { color: #FB7185; }
        body.rm-page-dark .st-key-panel_analisis [data-testid="stExpander"] details { background: #111827; border-color: #1F2937; }
        body.rm-page-dark .st-key-panel_analisis [data-testid="stExpander"] summary,
        body.rm-page-dark .st-key-panel_analisis [data-testid="stMarkdownContainer"] { color: #E2E8F0; }
        body.rm-page-dark .st-key-panel_analisis table th, body.rm-page-dark .st-key-panel_analisis table td { border-color: #334155; }
        body.rm-page-dark .rm-panel-close { background: #111827; color: #E2E8F0; border-color: #334155; }
        body.rm-page-dark .st-key-panel_analisis [data-testid="stDownloadButton"] button { background: #111827; color: #E2E8F0; border-color: #334155; }

        /* Pantallas angostas: el panel ocupa toda la pantalla y el mapa no se achica */
        @media (max-width: 760px) {
            :root { --rm-panel-w: 100vw; }
            .st-key-panel_analisis { top: 0; right: 0; bottom: 0; border-radius: 0; }
            body.rm-panel-open #red-map-root { width: 100%; }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def fmt_int(val: float) -> str:
    return f"{round(val):,}".replace(",", ".")


def fmt_dec(val: float, decimals: int = 2) -> str:
    return f"{val:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def slot_to_start(sl: int) -> str:
    return f"{sl // 2:02d}:{'00' if sl % 2 == 0 else '30'}"


def slot_to_range(sl: int) -> str:
    hh = sl // 2
    return f"{hh:02d}:00 – {hh:02d}:29" if sl % 2 == 0 else f"{hh:02d}:30 – {hh:02d}:59"


# ---------------------------------------------------------------------------
# Carga de datos cacheada
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Cargando red de transporte de Santiago...")
def load_datasets() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, list[dict], dict[str, list], dict, dict]:
    df_stops = pd.read_parquet(STOPS_PARQUET)
    df_mh_stops = pd.read_parquet(MH_STOPS_PARQUET)
    df_route_supply = pd.read_parquet(ROUTE_SUPPLY_PARQUET)
    with open(ROUTES_JSON, encoding="utf-8") as f:
        r_data = json.load(f)
    with open(ZONAS_GEOJSON, encoding="utf-8") as f:
        zones_gj = json.load(f)
    with open(FLEET_JSON, encoding="utf-8") as f:
        fleet_all = json.load(f)
    return df_stops, df_mh_stops, df_route_supply, r_data["routes"], r_data["shapes"], zones_gj, fleet_all


@st.cache_data(show_spinner=False)
def build_route_to_stops_map(df_stops: pd.DataFrame) -> dict[str, set[int]]:
    mapping: dict[str, set[int]] = {}
    for s_idx, raw in zip(
        df_stops["stop_idx"].tolist(),
        df_stops["recorridos_todos"].fillna("").astype(str).tolist(),
    ):
        if not raw:
            continue
        for rid in raw.split(","):
            if rid:
                mapping.setdefault(rid, set()).add(int(s_idx))
    return mapping


def get_active_route_supply(
    df_rs: pd.DataFrame,
    tipo_dia: str,
    recorridos: list[str],
) -> dict[str, dict[str, float]] | None:
    if not recorridos:
        return None
    sub = df_rs.loc[
        (df_rs["tipo_dia"] == tipo_dia) & (df_rs["route_id"].isin(recorridos))
    ]
    if sub.empty:
        return {str(sl): {} for sl in range(48)}
    agg = sub.groupby(["slot", "stop_idx"], observed=True, as_index=False)["buses_ruta"].sum()
    out: dict[str, dict[str, float]] = {str(sl): {} for sl in range(48)}
    for sl_val, s_idx, b_val in zip(
        agg["slot"].tolist(), agg["stop_idx"].tolist(), agg["buses_ruta"].tolist()
    ):
        out[str(int(sl_val))][str(int(s_idx))] = round(float(b_val), 2)
    return out


def get_selected_stop_route_freqs(
    df_rs: pd.DataFrame,
    tipo_dia: str,
    slot: int,
    selected_stop_idx: int | None,
) -> dict[str, dict[str, float]]:
    if selected_stop_idx is None:
        return {}
    sub = df_rs.loc[
        (df_rs["tipo_dia"] == tipo_dia)
        & (df_rs["slot"] == int(slot))
        & (df_rs["stop_idx"] == int(selected_stop_idx))
    ]
    out: dict[str, dict[str, float]] = {}
    for rid, b_val in zip(sub["route_id"].astype(str).tolist(), sub["buses_ruta"].tolist()):
        b_f = float(b_val)
        if b_f > 0.03:
            out[rid] = {
                "buses": round(b_f, 2),
                "min": round(min(30.0 / b_f, 180.0), 1),
            }
    return out


@st.cache_data(show_spinner=False)
def load_zone_thresholds() -> dict | None:
    try:
        with open(REPORTE_JSON, encoding="utf-8") as f:
            return json.load(f)["clasificacion"]["umbrales_zona_pasadas"]
    except (OSError, KeyError, ValueError):
        return None


@st.cache_data(show_spinner=False)
def load_stop_thresholds() -> dict:
    with open(REPORTE_JSON, encoding="utf-8") as f:
        cl = json.load(f)["clasificacion"]
    return {
        "equilibrado": cl["umbral_equilibrado_p25"],
        "alta_presion": cl["umbral_alta_presion_p80"],
        "sobrecarga": cl["umbral_deficit_critico_p95"],
    }


def estado_agregado(carga, umbrales: dict) -> np.ndarray:
    """Código de estado (0..3) para cargas agregadas, con los mismos cortes que el mapa."""
    c = np.asarray(carga, dtype=float)
    return np.select(
        [c >= umbrales["sobrecarga"], c >= umbrales["alta_presion"], c >= umbrales["equilibrado"]],
        [3, 2, 1],
        default=0,
    )


ZONE_T = load_zone_thresholds() or {"equilibrado": 0.121, "alta_presion": 0.673, "sobrecarga": 1.028}
STOP_T = load_stop_thresholds()


df_stops, df_mh_stops, df_route_supply, routes_catalog, route_shapes, zones_geojson, fleet_all = load_datasets()
route_to_stops = build_route_to_stops_map(df_stops)

# ---------------------------------------------------------------------------
# Estado sincronizado con el mapa (por defecto: Laboral, 07:00, vista zonas)
# ---------------------------------------------------------------------------
DEFAULT_STATE = {
    "slot": 14,
    "tipo_dia": "Laboral",
    "zona": "Todas",
    "comuna": "Todas",
    "estados": [0, 1, 2, 3],
    "tipo_paradero": "Todos",
    "zona_paga": "Todos",
    "min_demanda": False,
    "busqueda": "",
    "recorridos": [],
    "selected_stop_idx": None,
    "basemap": "light",
}

prev_comp = st.session_state.get("santiago_hero_map")
prev_map_state = prev_comp.get("map_state") if isinstance(prev_comp, dict) else None
active_state = {**DEFAULT_STATE, **(prev_map_state or {})}

pre_recorridos = [str(r) for r in (active_state.get("recorridos") or [])]
pre_selected_stop = active_state.get("selected_stop_idx")
active_route_supply_payload = get_active_route_supply(
    df_route_supply, str(active_state["tipo_dia"]), pre_recorridos
)
selected_stop_freqs_payload = get_selected_stop_route_freqs(
    df_route_supply,
    str(active_state["tipo_dia"]),
    int(active_state["slot"]),
    int(pre_selected_stop) if pre_selected_stop is not None else None,
)

cur_td = str(active_state["tipo_dia"])
fleet_day_payload = {
    "city": fleet_all["city"].get(cur_td, [0] * 48),
    "by_zona": fleet_all["by_zona"].get(cur_td, {}),
    "by_comuna": fleet_all["by_comuna"].get(cur_td, {}),
    "by_route": fleet_all["by_route"].get(cur_td, {}),
}

# ---------------------------------------------------------------------------
# 1. PROTAGONISTA: MAPA EN 2 NIVELES (ZONAS -> PARADEROS)
# ---------------------------------------------------------------------------
map_result = render_santiago_map(
    df_stops=df_stops,
    df_mh_stops=df_mh_stops,
    zona_order=ZONA_ORDER,
    zones_geojson=zones_geojson,
    fleet_day=fleet_day_payload,
    routes_catalog=routes_catalog,
    route_shapes=route_shapes,
    active_route_supply=active_route_supply_payload,
    selected_stop_route_freqs=selected_stop_freqs_payload,
    tipo_dia=active_state["tipo_dia"],
    initial_state=active_state,
    zone_thresholds=load_zone_thresholds(),
)

if map_result and map_result.get("map_state"):
    active_state = {**DEFAULT_STATE, **map_result.get("map_state")}

slot = int(active_state["slot"])
hora = slot // 2
tipo_dia = str(active_state["tipo_dia"])
zona_sel = str(active_state["zona"])
comuna_sel = str(active_state["comuna"])
estados_sel = [int(x) for x in active_state["estados"]]
tipo_paradero_sel = str(active_state["tipo_paradero"])
zona_paga_sel = str(active_state.get("zona_paga", "Todos"))
min_demanda = bool(active_state["min_demanda"])
busqueda = str(active_state["busqueda"]).strip()
recorridos_sel = [str(r) for r in (active_state.get("recorridos") or [])]

route_stop_ids: set[int] | None = None
if recorridos_sel:
    route_stop_ids = set()
    for rid in recorridos_sel:
        route_stop_ids.update(route_to_stops.get(rid, set()))

slot_start_txt = slot_to_start(slot)
hora_txt = slot_to_range(slot)
territorio_txt = (
    comuna_sel
    if comuna_sel != "Todas"
    else (f"Zona {zona_sel}" if zona_sel != "Todas" else "Gran Santiago (5 zonas · 39 comunas)")
)
if recorridos_sel:
    rec_label = ", ".join(recorridos_sel[:5]) + (f" (+{len(recorridos_sel)-5})" if len(recorridos_sel) > 5 else "")
    titulo_alcance = f"Recorrido(s): {rec_label} · {territorio_txt}"
else:
    titulo_alcance = territorio_txt
if zona_paga_sel == "Solo ZP":
    titulo_alcance += " · Solo Zonas Pagas"
elif zona_paga_sel == "Sin ZP":
    titulo_alcance += " · Sin Zonas Pagas"

# Paradero clicado en el mapa: los gráficos pasan a describir ese paradero
stop_info = None
_sel_stop = active_state.get("selected_stop_idx")
if _sel_stop is not None:
    _fila_stop = df_stops.loc[df_stops["stop_idx"] == int(_sel_stop)]
    if not _fila_stop.empty:
        stop_info = _fila_stop.iloc[0]
MODO_PARADERO = stop_info is not None
if MODO_PARADERO:
    stop_lbl = f"{stop_info['nombre_paradero']} ({stop_info['codigo_paradero']})"
    titulo_alcance = f"Paradero {stop_lbl} · {stop_info['comuna']}"
    serie_txt = f"el paradero {stop_lbl}"
else:
    stop_lbl = ""
    serie_txt = territorio_txt

# ---------------------------------------------------------------------------
# Filtrado sincronizado para KPIs y gráficos inferiores
# ---------------------------------------------------------------------------
df_city_sl = df_mh_stops.loc[
    (df_mh_stops["tipo_dia"] == tipo_dia) & (df_mh_stops["slot"] == slot)
]
df_sl = df_city_sl.merge(df_stops, on="stop_idx", how="left")

mask = df_sl["estado_code"].isin(estados_sel)
if route_stop_ids is not None:
    mask &= df_sl["stop_idx"].isin(route_stop_ids)
if zona_sel != "Todas":
    mask &= df_sl["zona"] == zona_sel
if comuna_sel != "Todas":
    mask &= df_sl["comuna"] == comuna_sel
if tipo_paradero_sel != "Todos":
    mask &= df_sl["tipo_paradero"] == tipo_paradero_sel
if zona_paga_sel == "Solo ZP":
    mask &= df_sl["es_zona_paga"]
elif zona_paga_sel == "Sin ZP":
    mask &= ~df_sl["es_zona_paga"]
if min_demanda:
    mask &= df_sl["subidas"] >= 10.0
if busqueda:
    q = busqueda.lower()
    mask &= (
        df_sl["codigo_paradero"].str.lower().str.contains(q, na=False, regex=False)
        | df_sl["nombre_paradero"].str.lower().str.contains(q, na=False, regex=False)
        | df_sl["recorridos_todos"].str.lower().str.contains(q, na=False, regex=False)
    )

df_filt = df_sl.loc[mask].copy()

if recorridos_sel and not df_filt.empty:
    rs_sl = (
        df_route_supply.loc[
            (df_route_supply["tipo_dia"] == tipo_dia)
            & (df_route_supply["slot"] == slot)
            & (df_route_supply["route_id"].isin(recorridos_sel))
        ]
        .groupby("stop_idx", as_index=False)["buses_ruta"]
        .sum()
    )
    df_filt = df_filt.merge(rs_sl, on="stop_idx", how="inner")
    df_filt = df_filt.loc[df_filt["buses_ruta"] > 0.03].copy()
    df_filt["frec_ruta_min"] = np.round(np.minimum(30.0 / df_filt["buses_ruta"], 180.0), 1)
else:
    df_filt["buses_ruta"] = df_filt["buses"]
    df_filt["frec_ruta_min"] = df_filt["frec_media_ruta_min"]

# ---------------------------------------------------------------------------
# PANEL FLOTANTE DE DIAGNÓSTICO (tarjetas + gráficos) SOBRE EL MAPA
# Se abre con "Ver gráficos" en el mapa; la hora y el día se siguen cambiando
# en la isla del mapa sin moverse de la pantalla.
# ---------------------------------------------------------------------------
MODO_OSCURO = str(active_state.get("basemap", "light")) == "dark"


def mostrar_grafico(fig: go.Figure) -> None:
    """Gráficos de lectura: solo detalle al pasar el cursor (sin zoom ni arrastre accidental)."""
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(dragmode=False, hoverlabel=dict(font_size=12))
    if MODO_OSCURO:
        # Mismos datos y colores de estado; solo cambia el fondo, el texto y la grilla
        fig.update_layout(
            paper_bgcolor="#111827", plot_bgcolor="#111827",
            font=dict(color="#CBD5E1"), legend=dict(font=dict(color="#CBD5E1")),
        )
        ejes = dict(
            gridcolor="#1F2937", zerolinecolor="#1F2937", linecolor="#334155",
            tickfont_color="#CBD5E1", title_font_color="#CBD5E1",
        )
        fig.update_xaxes(**ejes)
        fig.update_yaxes(**ejes)
        fig.update_annotations(bgcolor="rgba(17,24,39,0.75)")
        # Lo que estaba en negro (línea de carga, marca de la hora actual) pasa a claro
        for tr in fig.data:
            ln = getattr(tr, "line", None)
            if ln is not None and ln.color == "#0F172A":
                tr.line.color = "#E2E8F0"
        for shp in fig.layout.shapes:
            if shp.line is not None and shp.line.color == "#0F172A":
                shp.line.color = "#E2E8F0"
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "scrollZoom": False})


PANEL = st.container(key="panel_analisis")
with PANEL:
    st.markdown(
        f"""
        <div class="analytics-head">
            <div>
                <div class="analytics-question">¿Dónde y cuándo sobran o faltan buses en el Sistema Red de Santiago?</div>
                <h2 class="analytics-title">Diagnóstico · {titulo_alcance}</h2>
                <span class="analytics-meta">Día {tipo_dia} · {hora_txt} · DTPM Datos Abiertos (abril 2026)</span>
            </div>
            <button class="rm-panel-close" type="button" title="Cerrar (Esc)">✕</button>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_res, tab_cuando, tab_donde, tab_par = st.tabs(
        ["Resumen", "¿Cuándo?", "¿Dónde?", "Paraderos"]
    )

    if df_filt.empty:
        st.info(
            "No hay paraderos que cumplan los filtros activos en este tramo. "
            "Puedes volver a la vista general de Santiago o ajustar los filtros en el botón inferior derecho."
        )
        st.stop()

    # Base diaria sincronizada para gráficos temporales y matriz horaria
    df_day_scope = df_mh_stops.loc[df_mh_stops["tipo_dia"] == tipo_dia].merge(
        df_stops[["stop_idx", "zona", "comuna", "tipo_paradero", "es_zona_paga"]],
        on="stop_idx",
        how="left",
    )
    if route_stop_ids is not None:
        df_day_scope = df_day_scope.loc[df_day_scope["stop_idx"].isin(route_stop_ids)]
    if zona_sel != "Todas":
        df_day_scope = df_day_scope.loc[df_day_scope["zona"] == zona_sel]
    if comuna_sel != "Todas":
        df_day_scope = df_day_scope.loc[df_day_scope["comuna"] == comuna_sel]
    if tipo_paradero_sel != "Todos":
        df_day_scope = df_day_scope.loc[df_day_scope["tipo_paradero"] == tipo_paradero_sel]
    if zona_paga_sel == "Solo ZP":
        df_day_scope = df_day_scope.loc[df_day_scope["es_zona_paga"]]
    elif zona_paga_sel == "Sin ZP":
        df_day_scope = df_day_scope.loc[~df_day_scope["es_zona_paga"]]
    df_day_all = None
    if MODO_PARADERO:
        df_day_all = df_mh_stops.loc[df_mh_stops["tipo_dia"] == tipo_dia].merge(
            df_stops[["stop_idx", "zona", "comuna"]], on="stop_idx", how="left"
        )
        df_day_scope = df_day_all.loc[df_day_all["stop_idx"] == int(stop_info["stop_idx"])]


    # Serie diaria del alcance filtrado (alimenta la tarjeta "¿Cuándo?" y el gráfico 1)
    ts_agg = (
        df_day_scope.groupby("slot", as_index=False)
        .agg(subidas=("subidas", "sum"), buses=("buses", "sum"))
        .sort_values("slot")
    )
    ts_agg["x_lbl"] = ts_agg["slot"].map(lambda s_: slot_to_start(int(s_)))
    ts_agg["pax_bus"] = np.where(ts_agg["buses"] > 0, ts_agg["subidas"] / ts_agg["buses"], 0.0)
    ts_agg["estado"] = estado_agregado(ts_agg["pax_bus"], ZONE_T)
    T_SERIE = STOP_T if MODO_PARADERO else ZONE_T
    if MODO_PARADERO:
        # Un paradero usa su propio estado (umbrales de paradero + mínimo de subidas)
        ts_agg["estado"] = (
            df_day_scope.set_index("slot")["estado_code"].reindex(ts_agg["slot"]).fillna(0).astype(int).to_numpy()
        )
        ts_agg["pax_bus"] = df_day_scope.set_index("slot")["pasajeros_por_bus"].reindex(ts_agg["slot"]).fillna(0).to_numpy()

    if MODO_PARADERO:
        fila = df_day_scope.loc[df_day_scope["slot"] == slot]
        sub_now = float(fila["subidas"].sum())
        bus_now = float(fila["buses"].sum())
        est_now = int(fila["estado_code"].iloc[0]) if not fila.empty else 0
        carga_now = float(fila["pasajeros_por_bus"].iloc[0]) if not fila.empty else 0.0
        espera = float(fila["intervalo_espera_min"].iloc[0]) if not fila.empty else float("nan")
        est_lbl = ESTADO_CODE_TO_LABEL[est_now]
        clase_est = {3: "red", 2: "amber", 1: "slate", 0: "blue"}[est_now]

        ts_valid = ts_agg.loc[ts_agg["subidas"] > 0]
        if not ts_valid.empty:
            peak = ts_valid.sort_values("pax_bus", ascending=False).iloc[0]
            peak_txt, peak_carga = slot_to_range(int(peak["slot"])), float(peak["pax_bus"])
        else:
            peak_txt, peak_carga = "—", 0.0
        horas_faltan = float((ts_agg["estado"] == 3).sum()) / 2.0

        com_sl = df_day_all.loc[(df_day_all["comuna"] == stop_info["comuna"]) & (df_day_all["slot"] == slot)]
        carga_com = float(com_sl["subidas"].sum()) / max(float(com_sl["buses"].sum()), 1.0)
        ratio_com = carga_now / carga_com if carga_com > 0 else float("nan")
        com_act = com_sl.loc[com_sl["subidas"] > 0].sort_values("pasajeros_por_bus", ascending=False)
        pos = com_act["stop_idx"].tolist()
        puesto = (pos.index(int(stop_info["stop_idx"])) + 1) if int(stop_info["stop_idx"]) in pos else None

        k1, k2 = tab_res.columns(2, gap="small")
        k3, k4 = tab_res.columns(2, gap="small")
        with k1:
            st.markdown(
                f"""
                <div class="kpi-card {clase_est}">
                    <div class="kpi-label">Estado en {hora_txt}</div>
                    <div class="kpi-value">{est_lbl}</div>
                    <div class="kpi-delta">Suben <strong>{fmt_int(sub_now)}</strong> personas y pasan <strong>{fmt_dec(bus_now, 1)}</strong> buses · <strong>{fmt_dec(carga_now, 2)} {METRICA_TXT}</strong></div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k2:
            espera_txt = f"{fmt_dec(espera, 0)} min" if np.isfinite(espera) and espera < 180 else "Sin buses"
            st.markdown(
                f"""
                <div class="kpi-card slate">
                    <div class="kpi-label">Espera estimada entre buses</div>
                    <div class="kpi-value">{espera_txt}</div>
                    <div class="kpi-delta">Recorridos: <em>{stop_info['recorridos_principales']}</em></div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k3:
            cuando_txt = (
                f"faltan buses durante <strong>{fmt_dec(horas_faltan, 1)} h</strong> del día {tipo_dia.lower()}"
                if horas_faltan > 0 else f"en ningún momento del día {tipo_dia.lower()} llegan a faltar buses"
            )
            st.markdown(
                f"""
                <div class="kpi-card red">
                    <div class="kpi-label">¿Cuándo? Media hora más crítica</div>
                    <div class="kpi-value">{peak_txt}</div>
                    <div class="kpi-delta"><strong>{fmt_dec(peak_carga, 2)} {METRICA_TXT}</strong> · {cuando_txt}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k4:
            ratio_txt = f"{fmt_dec(ratio_com, 1)}×" if np.isfinite(ratio_com) else "—"
            puesto_txt = f" · puesto {puesto} de {len(pos)} paraderos con subidas" if puesto else ""
            st.markdown(
                f"""
                <div class="kpi-card amber">
                    <div class="kpi-label">Comparado con {stop_info['comuna']}</div>
                    <div class="kpi-value">{ratio_txt}</div>
                    <div class="kpi-delta">la carga de su comuna ({fmt_dec(carga_com, 2)} {METRICA_TXT}){puesto_txt}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        tab_res.markdown(
            f'<div class="insight-pill"><strong>Viendo un paradero:</strong> {stop_lbl}, {stop_info["comuna"]} '
            f'(Zona {stop_info["zona"]}). Las pestañas ¿Cuándo? y Resumen describen este paradero; '
            f'cierra su ficha en el mapa para volver a {territorio_txt}.</div>',
            unsafe_allow_html=True,
        )
    else:
        # 4 KPIs = las 4 respuestas cortas a la pregunta: cuántos faltan, cuántos sobran, cuándo y dónde
        total_sub = float(df_filt["subidas"].sum())
        total_bus = float(df_filt["buses"].sum())
        n_stops = len(df_filt)

        n_crit = int((df_filt["estado_code"] == 3).sum())
        n_pres = int((df_filt["estado_code"] == 2).sum())
        n_sobre = int((df_filt["estado_code"] == 0).sum())

        sub_presion = float(df_filt.loc[df_filt["estado_code"].isin([2, 3]), "subidas"].sum())
        pct_sub_presion = (sub_presion / total_sub * 100.0) if total_sub > 0 else 0.0

        bus_sobre = float(df_filt.loc[df_filt["estado_code"] == 0, "buses"].sum())
        pct_bus_sobre = (bus_sobre / total_bus * 100.0) if total_bus > 0 else 0.0
        pct_paraderos_sobre = (n_sobre / n_stops * 100.0) if n_stops > 0 else 0.0

        # Sector más tensionado (Zona si estamos en vista Santiago; Comuna si entramos a una Zona)
        group_col = "zona" if zona_sel == "Todas" else "comuna"
        sec_agg = (
            df_filt.groupby(group_col, observed=True, as_index=False)
            .agg(subidas=("subidas", "sum"), buses=("buses", "sum"), paraderos=("stop_idx", "nunique"))
        )
        sec_agg["pax_bus"] = np.where(sec_agg["buses"] > 0, sec_agg["subidas"] / sec_agg["buses"], 0.0)
        top_sec = sec_agg.sort_values("pax_bus", ascending=False).iloc[0]
        top_sec_estado = ESTADO_CODE_TO_LABEL[int(estado_agregado([top_sec["pax_bus"]], ZONE_T)[0])]

        # Media hora más crítica del día en el alcance filtrado
        ts_valid = ts_agg.loc[ts_agg["subidas"] > 0]
        if not ts_valid.empty:
            peak = ts_valid.sort_values("pax_bus", ascending=False).iloc[0]
            peak_txt = slot_to_range(int(peak["slot"]))
            peak_carga = float(peak["pax_bus"])
            horas_faltan = float((ts_valid["estado"] == 3).sum()) / 2.0
        else:
            peak_txt, peak_carga, horas_faltan = "—", 0.0, 0.0

        k1, k2 = tab_res.columns(2, gap="small")
        k3, k4 = tab_res.columns(2, gap="small")
        with k1:
            st.markdown(
                f"""
                <div class="kpi-card red">
                    <div class="kpi-label">Paraderos donde faltan buses</div>
                    <div class="kpi-value">{fmt_int(n_crit)} <span style="font-size:0.95rem;font-weight:600;color:#64748B;">+ {fmt_int(n_pres)} en presión</span></div>
                    <div class="kpi-delta"><span class="kpi-badge-danger">{fmt_dec(pct_sub_presion, 0)}%</span> de las subidas de este tramo ocurren en esos paraderos</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k2:
            st.markdown(
                f"""
                <div class="kpi-card blue">
                    <div class="kpi-label">Paraderos donde sobran buses</div>
                    <div class="kpi-value">{fmt_int(n_sobre)} <span style="font-size:0.95rem;font-weight:600;color:#64748B;">({fmt_dec(pct_paraderos_sobre, 0)}% del total)</span></div>
                    <div class="kpi-delta"><span class="kpi-badge-blue">{fmt_dec(pct_bus_sobre, 0)}%</span> de las pasadas de bus son por paraderos con poca demanda</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k3:
            cuando_txt = (
                f"en total faltan buses durante <strong>{fmt_dec(horas_faltan, 1)} h</strong> del día {tipo_dia.lower()}"
                if horas_faltan > 0
                else "en el total del territorio nunca llegan a faltar buses: el déficit está en paraderos puntuales"
            )
            st.markdown(
                f"""
                <div class="kpi-card slate">
                    <div class="kpi-label">¿Cuándo? Media hora más crítica</div>
                    <div class="kpi-value">{peak_txt}</div>
                    <div class="kpi-delta"><strong>{fmt_dec(peak_carga, 2)} {METRICA_TXT}</strong> · {cuando_txt}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k4:
            sec_lbl = "¿Dónde? Zona más tensionada" if group_col == "zona" else "¿Dónde? Comuna más tensionada"
            st.markdown(
                f"""
                <div class="kpi-card amber">
                    <div class="kpi-label">{sec_lbl}</div>
                    <div class="kpi-value">{top_sec[group_col]}</div>
                    <div class="kpi-delta"><strong>{fmt_dec(top_sec['pax_bus'], 2)} {METRICA_TXT}</strong> ({top_sec_estado.lower()}) · {fmt_int(top_sec['subidas'])} subidas en {fmt_int(top_sec['paraderos'])} paraderos</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


        # Hallazgo automático del tramo activo
        cand_worst = df_filt.loc[df_filt["subidas"] >= 9.0]
        if cand_worst.empty:
            cand_worst = df_filt
        worst = cand_worst.sort_values("pasajeros_por_bus", ascending=False).iloc[0]
        tab_res.markdown(
            f"""
            <div class="insight-pill">
                <strong>Foco crítico en {hora_txt} ({tipo_dia}):</strong>
                en <strong>{worst['nombre_paradero']} ({worst['codigo_paradero']})</strong>, {worst['comuna']} (Zona {worst['zona']}),
                suben <strong>{fmt_int(worst['subidas'])} personas</strong> y pasan solo <strong>{fmt_dec(worst['buses'], 1)} buses</strong>:
                <strong>{fmt_dec(worst['pasajeros_por_bus'], 0)} {METRICA_TXT}</strong> · recorridos: <em>{worst['recorridos_principales']}</em>.
            </div>
            """,
            unsafe_allow_html=True,
        )

    with tab_res.expander("¿Cómo leer los estados y las «subidas por bus»?"):
        st.markdown(
            f"""
            {METRICA_AYUDA}

            | Estado | Paradero (30 min) | Zona o comuna |
            |---|---|---|
            | 🟥 Faltan buses | ≥ {fmt_dec(STOP_T['sobrecarga'], 2)} y ≥ 9 subidas | ≥ {fmt_dec(ZONE_T['sobrecarga'], 2)} |
            | 🟧 Presión | ≥ {fmt_dec(STOP_T['alta_presion'], 2)} y ≥ 4 subidas | ≥ {fmt_dec(ZONE_T['alta_presion'], 2)} |
            | ⬜ Equilibrio | ≥ {fmt_dec(STOP_T['equilibrado'], 2)} | ≥ {fmt_dec(ZONE_T['equilibrado'], 2)} |
            | 🟦 Sobran buses | menos que eso | menos que eso |

            Los cortes son los percentiles p95, p80 y p25 de toda la semana (abril 2026).
            Usa las pestañas de arriba para ver **cuándo** y **dónde** ocurre, y la lista de **paraderos**.
            """
        )

    # ---------------------------------------------------------------------------
    # FILA 1: ¿CUÁNDO? (Evolución 30 min) + ¿DÓNDE SOBRAN VS FALTAN? (Barras 100%)
    # ---------------------------------------------------------------------------
    c_left, c_right = tab_cuando.container(), tab_donde.container()

    with c_left:
        st.markdown(
            '<div class="sec-title">1. ¿Cuándo faltan buses? (cada 30 min)</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="sec-sub">Arriba: {METRICA_TXT} en {serie_txt}; el color de fondo indica el estado. '
            f'Abajo: cuántas personas suben en cada media hora, según el estado de su paradero '
            f'(<span style="color:#E11D48;font-weight:700">rojo = suben donde faltan buses</span>). '
            f'Línea vertical en <strong>{slot_start_txt}</strong>.</div>',
            unsafe_allow_html=True,
        )

        if not ts_agg.empty:
            fig_ts = make_subplots(
                rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.07, row_heights=[0.64, 0.36],
            )
            y_top = max(float(ts_agg["pax_bus"].max()) * 1.12, T_SERIE["sobrecarga"] * 1.25)
            bandas = [
                (0.0, T_SERIE["equilibrado"], "Sobran buses"),
                (T_SERIE["equilibrado"], T_SERIE["alta_presion"], "Equilibrio"),
                (T_SERIE["alta_presion"], T_SERIE["sobrecarga"], "Presión"),
                (T_SERIE["sobrecarga"], y_top, "Faltan buses"),
            ]
            for y0, y1, nombre in bandas:
                fig_ts.add_hrect(
                    y0=y0, y1=y1, row=1, col=1, line_width=0, layer="below",
                    fillcolor=ESTADO_COLORS[nombre], opacity=0.13,
                )
                fig_ts.add_annotation(
                    x=1.0, xref="x domain", xanchor="right", y=(y0 + y1) / 2, yref="y",
                    text=nombre, showarrow=False, font=dict(size=10, color=ESTADO_COLORS[nombre]),
                    bgcolor="rgba(255,255,255,0.7)",
                )
            fig_ts.add_trace(
                go.Scatter(
                    x=ts_agg["x_lbl"], y=ts_agg["pax_bus"],
                    name=METRICA_TXT.capitalize(), mode="lines+markers",
                    line=dict(color="#0F172A", width=2),
                    marker=dict(
                        size=6,
                        color=[ESTADO_COLORS[ESTADO_CODE_TO_LABEL[int(e)]] for e in ts_agg["estado"]],
                        line=dict(color="#FFFFFF", width=0.8),
                    ),
                    customdata=[ESTADO_CODE_TO_LABEL[int(e)] for e in ts_agg["estado"]],
                    hovertemplate="<b>%{x}</b><br>%{y:.2f} " + METRICA_TXT + " · <b>%{customdata}</b><extra></extra>",
                    showlegend=False,
                ),
                row=1, col=1,
            )
            # Subidas de cada media hora repartidas según el estado de su paradero (apiladas).
            # A diferencia de comparar curvas normalizadas (casi iguales en todas las zonas),
            # esto muestra a cuánta gente afecta la falta de buses en cada territorio y hora.
            est_slot = (
                df_day_scope.groupby(["slot", "estado_code"], observed=True)["subidas"].sum()
                .unstack(fill_value=0.0)
                .reindex(index=ts_agg["slot"], columns=[3, 2, 1, 0], fill_value=0.0)
            )
            for code in [3, 2, 1, 0]:
                nombre = ESTADO_CODE_TO_LABEL[code]
                fig_ts.add_trace(
                    go.Scatter(
                        x=ts_agg["x_lbl"], y=est_slot[code].values,
                        name=nombre, mode="lines", stackgroup="estado",
                        line=dict(width=0.6, color=ESTADO_COLORS[nombre]),
                        fillcolor=ESTADO_COLORS[nombre],
                        hovertemplate=f"{nombre}: %{{y:,.0f}} subidas<extra></extra>",
                    ),
                    row=2, col=1,
                )
            if slot_start_txt in set(ts_agg["x_lbl"]):
                fig_ts.add_vline(x=slot_start_txt, line_color="#0F172A", line_width=1.5, line_dash="dash")

            fig_ts.update_layout(
                height=330,
                margin=dict(l=8, r=8, t=26, b=8),
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                hovermode="x unified",
                showlegend=False,
            )
            # Etiqueta directa de la capa roja en su punto más alto
            if est_slot[3].max() > 0:
                i_pk = int(np.argmax(est_slot[3].values))
                fig_ts.add_annotation(
                    x=ts_agg["x_lbl"].iloc[i_pk], y=float(est_slot[3].values[i_pk]), xref="x2", yref="y2",
                    text=f"<b>{fmt_int(est_slot[3].values[i_pk])} suben donde faltan buses</b>",
                    showarrow=True, arrowhead=0, ax=40, ay=-22, font=dict(size=10, color="#E11D48"),
                    bgcolor="rgba(255,255,255,0.8)",
                )
            tick_vals = ["00:00", "03:00", "06:00", "09:00", "12:00", "15:00", "18:00", "21:00", "23:30"]
            fig_ts.update_xaxes(tickmode="array", tickvals=tick_vals, showgrid=True, gridcolor="#F1F5F9")
            fig_ts.update_yaxes(
                title_text=METRICA_TXT.capitalize(), range=[0, y_top], showgrid=False, zeroline=False, row=1, col=1,
            )
            fig_ts.update_yaxes(
                title_text="Subidas", rangemode="tozero", nticks=4,
                showgrid=True, gridcolor="#F1F5F9", row=2, col=1,
            )
            mostrar_grafico(fig_ts)

    with c_right:
        if MODO_PARADERO:
            st.markdown(
                f'<div class="insight-pill">Esta pestaña muestra {territorio_txt} como contexto. '
                f'El paradero {stop_lbl} está en <strong>{stop_info["comuna"]}</strong> (Zona {stop_info["zona"]}).</div>',
                unsafe_allow_html=True,
            )
        dim_title = "por zona" if zona_sel == "Todas" else f"por comuna de la Zona {zona_sel}"
        st.markdown(
            f'<div class="sec-title">4. ¿Dónde faltan y dónde sobran buses? ({dim_title})</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="sec-sub">Reparto de los paraderos según su estado en <strong>{hora_txt}</strong>. '
            f'Ordenadas de más a menos {METRICA_TXT} (valor entre paréntesis).</div>',
            unsafe_allow_html=True,
        )

        dim_col = "zona" if zona_sel == "Todas" else "comuna"
        df_bal = df_filt.copy()
        df_bal["estado_lbl"] = df_bal["estado_code"].map(ESTADO_CODE_TO_LABEL)

        ct = (
            df_bal.groupby([dim_col, "estado_lbl"], observed=True)
            .size()
            .unstack(fill_value=0)
        )
        for col_e in ESTADO_ORDER:
            if col_e not in ct.columns:
                ct[col_e] = 0
        totals_ct = ct.sum(axis=1).replace(0, 1)
        ct_pct = ct.div(totals_ct, axis=0) * 100.0
        # Mismo orden que el mapa y la tarjeta "¿Dónde?": por subidas por bus del territorio
        carga_dim = df_filt.groupby(dim_col, observed=True).agg(sub=("subidas", "sum"), bus=("buses", "sum"))
        ct_pct["tension_sort"] = (carga_dim["sub"] / carga_dim["bus"].replace(0, np.nan)).reindex(ct_pct.index).fillna(0)
        ct_pct = ct_pct.sort_values("tension_sort", ascending=True).tail(14)
        ct_pct.index = [
            f"{i}  ({fmt_dec(v, 2)})" for i, v in zip(ct_pct.index, ct_pct["tension_sort"])
        ]
        ct = ct.reindex([i.split("  (")[0] for i in ct_pct.index])
        ct.index = ct_pct.index

        fig_bal = go.Figure()
        for est_name in ESTADO_ORDER:
            vals = ct_pct[est_name]
            counts = ct.loc[ct_pct.index, est_name]
            fig_bal.add_trace(
                go.Bar(
                    y=ct_pct.index.tolist(),
                    x=vals,
                    name=est_name,
                    orientation="h",
                    marker_color=ESTADO_COLORS[est_name],
                    customdata=counts,
                    text=[f"{v:.0f}%" if v >= 8 else "" for v in vals],
                    textposition="inside",
                    insidetextanchor="middle",
                    textfont=dict(size=11, color=ESTADO_TEXT_COLORS[est_name]),
                    hovertemplate=(
                        "<b>%{y}</b><br>"
                        f"{est_name}: <b>%{{x:.1f}}%</b> (%{{customdata}} paraderos)<extra></extra>"
                    ),
                )
            )

        fig_bal.update_layout(
            barmode="stack",
            height=330,
            margin=dict(l=8, r=12, t=28, b=8),
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            xaxis=dict(
                title="% de paraderos con subidas o buses en el tramo", range=[0, 100],
                tickvals=[0, 25, 50, 75, 100], ticksuffix="%", showgrid=True, gridcolor="#F1F5F9",
            ),
            yaxis=dict(title="", automargin=True, tickfont=dict(size=12)),
            legend=dict(
                orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=11), traceorder="normal",
            ),
        )
        mostrar_grafico(fig_bal)

    # ---------------------------------------------------------------------------
    # FILA 2: MATRIZ ¿DÓNDE × CUÁNDO? (Heatmap) + DISPERSIÓN DEMANDA vs. OFERTA
    # ---------------------------------------------------------------------------
    c_hm, c_sc = tab_cuando.container(), tab_donde.container()

    # Escala discreta de 4 estados para Plotly (mismos colores que el mapa)
    ESTADO_COLORSCALE = []
    for i_e, nombre_e in enumerate(["Sobran buses", "Equilibrio", "Presión", "Faltan buses"]):
        ESTADO_COLORSCALE += [[i_e / 4, ESTADO_COLORS[nombre_e]], [(i_e + 1) / 4, ESTADO_COLORS[nombre_e]]]

    with c_hm:
        hm_dim = "zona" if zona_sel == "Todas" else "comuna"
        hm_lbl = "zona × hora" if hm_dim == "zona" else f"comunas de la Zona {zona_sel} × hora"
        if MODO_PARADERO:
            hm_lbl = "el paradero frente a su comuna, zona y Santiago"
        st.markdown(
            f'<div class="sec-title">2. ¿Dónde y cuándo? ({hm_lbl}, día {tipo_dia.lower()})</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="sec-sub">Cada celda es una hora en un territorio, coloreada con los mismos estados del mapa. '
            f'Pasa el cursor para ver las {METRICA_TXT}.</div>',
            unsafe_allow_html=True,
        )

        if MODO_PARADERO:
            z_p, c_p = str(stop_info["zona"]), str(stop_info["comuna"])
            niv_stop = f"Paradero {stop_info['codigo_paradero']}"
            cols_hm = ["slot", "subidas", "buses"]
            df_hm_src = pd.concat([
                df_day_scope[cols_hm].assign(nivel=niv_stop),
                df_day_all.loc[df_day_all["comuna"] == c_p, cols_hm].assign(nivel=c_p),
                df_day_all.loc[df_day_all["zona"] == z_p, cols_hm].assign(nivel=f"Zona {z_p}"),
                df_day_all[cols_hm].assign(nivel="Gran Santiago"),
            ], ignore_index=True)
            hm_dim = "nivel"
        else:
            df_hm_src = df_day_scope
        df_hm_src = df_hm_src.assign(hora=(df_hm_src["slot"] // 2).astype(np.uint8))
        hm_agg = (
            df_hm_src.groupby([hm_dim, "hora"], observed=True, as_index=False)
            .agg(subidas=("subidas", "sum"), buses=("buses", "sum"))
        )
        hm_agg["pax_bus"] = np.where(hm_agg["buses"] > 0, hm_agg["subidas"] / hm_agg["buses"], 0.0)

        if hm_dim == "nivel":
            row_order = [niv_stop, c_p, f"Zona {z_p}", "Gran Santiago"]
        elif hm_dim == "zona":
            row_order = [z for z in ZONA_ORDER if z in hm_agg["zona"].unique()]
        else:
            row_order = (
                hm_agg.groupby("comuna", observed=True)["pax_bus"]
                .mean()
                .sort_values(ascending=False)
                .index.tolist()
            )

        piv = (
            hm_agg.pivot(index=hm_dim, columns="hora", values="pax_bus")
            .reindex(index=row_order, columns=list(range(24)))
            .fillna(0.0)
        )
        piv_estado = estado_agregado(piv.values, ZONE_T)
        if MODO_PARADERO:
            # Fila del paradero: su propio estado (el peor de las dos medias horas)
            est_h = (
                df_day_scope.assign(hora=df_day_scope["slot"] // 2)
                .groupby("hora")["estado_code"].max().reindex(range(24), fill_value=0)
            )
            piv_estado[0] = est_h.to_numpy()
        hover_lbl = np.vectorize(lambda e: ESTADO_CODE_TO_LABEL[int(e)])(piv_estado)

        fig_hm = go.Figure(
            data=go.Heatmap(
                z=piv_estado + 0.5,
                x=list(range(24)),
                y=piv.index.tolist(),
                customdata=np.dstack([piv.values, hover_lbl]),
                colorscale=ESTADO_COLORSCALE,
                zmin=0.0,
                zmax=4.0,
                xgap=1,
                ygap=2,
                showscale=False,
                hovertemplate=(
                    "<b>%{y}</b> · %{x}:00–%{x}:59<br>"
                    "<b>%{customdata[1]}</b> · %{customdata[0]:.2f} " + METRICA_TXT + "<extra></extra>"
                ),
            )
        )
        # Leyenda con palabras (no una barra numérica): mismo orden que el gráfico 2
        for est_name in ESTADO_ORDER:
            fig_hm.add_trace(
                go.Scatter(
                    x=[None], y=[None], mode="markers", name=est_name,
                    marker=dict(size=11, symbol="square", color=ESTADO_COLORS[est_name]),
                )
            )
        fig_hm.add_vline(x=hora, line_color="#0F172A", line_width=2, line_dash="dot")
        fig_hm.update_layout(
            height=330,
            margin=dict(l=8, r=8, t=28, b=8),
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=11), traceorder="normal"),
            xaxis=dict(
                tickmode="array",
                tickvals=list(range(0, 24, 3)),
                ticktext=[f"{h:02d}:00" for h in range(0, 24, 3)],
                tickfont=dict(size=11),
                range=[-0.5, 23.5],
                showgrid=False,
                zeroline=False,
            ),
            yaxis=dict(autorange="reversed", tickfont=dict(size=12), showgrid=False, zeroline=False),
        )
        mostrar_grafico(fig_hm)

        # --- 3. Demanda real vs. oferta programada a lo largo del día (un territorio a la vez) ---
        mt_dim = "zona" if zona_sel == "Todas" else "comuna"
        if MODO_PARADERO:
            mt_fuentes = {
                f"Paradero {stop_info['codigo_paradero']}": df_day_scope,
                str(stop_info["comuna"]): df_day_all.loc[df_day_all["comuna"] == stop_info["comuna"]],
                f"Zona {stop_info['zona']}": df_day_all.loc[df_day_all["zona"] == stop_info["zona"]],
            }
            mt_orden = [k for k, v in mt_fuentes.items() if float(v["subidas"].sum()) > 0]
        else:
            mt_fuentes = None
            mt_tot = df_day_scope.groupby(mt_dim, observed=True)["subidas"].sum().sort_values(ascending=False)
            mt_orden = [str(t) for t in mt_tot[mt_tot > 0].index]
        st.markdown(
            f'<div class="sec-title">3. ¿Los buses llegan cuando llega la gente? (día {tipo_dia.lower()})</div>',
            unsafe_allow_html=True,
        )
        if not mt_orden:
            st.info("No hay subidas en este alcance para comparar.")
        else:
            mt_key = "g3_terr_paradero" if MODO_PARADERO else f"g3_terr_{zona_sel}"
            if MODO_PARADERO and st.session_state.get("g3_ult_stop") != int(stop_info["stop_idx"]):
                st.session_state[mt_key] = mt_orden[0]  # al elegir otro paradero, se parte por él
                st.session_state["g3_ult_stop"] = int(stop_info["stop_idx"])
            if comuna_sel in mt_orden and st.session_state.get(f"{mt_key}_ult_comuna") != comuna_sel:
                st.session_state[mt_key] = comuna_sel  # el clic en el mapa manda
                st.session_state[f"{mt_key}_ult_comuna"] = comuna_sel
            if st.session_state.get(mt_key) not in mt_orden:
                st.session_state[mt_key] = mt_orden[0]
            terr = st.pills(
                "Compara el paradero con su comuna y su zona" if MODO_PARADERO else
                "Elige " + ("una zona" if mt_dim == "zona" else f"una comuna de la Zona {zona_sel}") + " (ordenadas por subidas)",
                mt_orden, key=mt_key, selection_mode="single",
            ) or mt_orden[0]

            g = (
                (mt_fuentes[terr] if MODO_PARADERO else df_day_scope.loc[df_day_scope[mt_dim] == terr])
                .groupby("slot", observed=True)[["subidas", "buses"]].sum()
                .reindex(range(48), fill_value=0.0)
            )
            d = g["subidas"].to_numpy() / max(float(g["subidas"].sum()), 1.0) * 100.0
            o = g["buses"].to_numpy() / max(float(g["buses"].sum()), 1.0) * 100.0
            gap = d - o
            k_f, k_s = int(gap.argmax()), int(gap.argmin())
            pk_d, pk_o = int(d.argmax()), int(o.argmax())
            c_f, c_s = ESTADO_COLORS["Faltan buses"], ESTADO_COLORS["Sobran buses"]
            c_pax = "#E2E8F0" if MODO_OSCURO else "#0F172A"
            c_bus_k = "#C4B5FD" if MODO_OSCURO else "#6D28D9"
            st.markdown(
                f"""
                <div class="g3-key">
                    <span class="g3-item"><svg width="26" height="10"><line x1="1" y1="5" x2="25" y2="5" stroke="{c_pax}" stroke-width="3"/></svg><b>Pasajeros</b> que suben</span>
                    <span class="g3-item"><svg width="26" height="10"><line x1="1" y1="5" x2="25" y2="5" stroke="{c_bus_k}" stroke-width="3" stroke-dasharray="2 3"/></svg><b style="color:{c_bus_k}">Buses</b> programados</span>
                    <span class="g3-item"><i class="g3-sw" style="background:{c_f}"></i>Faltan buses</span>
                    <span class="g3-item"><i class="g3-sw" style="background:{c_s}"></i>Sobran buses</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            t0 = pd.Timestamp("2026-04-13")  # fecha ficticia: solo se usa la hora
            x_h = t0 + pd.to_timedelta(np.arange(48) * 30, unit="min")  # inicio de cada media hora
            rango = [slot_to_range(k) for k in range(48)]
            c_tinta = "#E2E8F0" if MODO_OSCURO else "#0F172A"
            c_bus = "#C4B5FD" if MODO_OSCURO else "#6D28D9"
            alto = np.maximum(d, o)
            fig_mt = go.Figure()
            # Bandas entre las dos curvas: rojo donde la gente supera a los buses, azul al revés
            fig_mt.add_trace(go.Scatter(x=x_h, y=o, mode="lines", line=dict(width=0), hoverinfo="skip", showlegend=False))
            fig_mt.add_trace(go.Scatter(x=x_h, y=alto, mode="lines", line=dict(width=0), fill="tonexty",
                                        fillcolor="rgba(225,29,72,0.30)", hoverinfo="skip", showlegend=False))
            fig_mt.add_trace(go.Scatter(x=x_h, y=d, mode="lines", line=dict(width=0), hoverinfo="skip", showlegend=False))
            fig_mt.add_trace(go.Scatter(x=x_h, y=alto, mode="lines", line=dict(width=0), fill="tonexty",
                                        fillcolor="rgba(37,99,235,0.25)", hoverinfo="skip", showlegend=False))
            fig_mt.add_trace(go.Scatter(
                x=x_h, y=o, mode="lines", name="Buses", line=dict(color=c_bus, width=3, dash="dot"),
                customdata=np.column_stack([g["buses"].to_numpy(), rango]),
                hovertemplate="Buses: %{y:.1f}% del día (%{customdata[0]:,.0f} pasadas)<extra></extra>",
            ))
            fig_mt.add_trace(go.Scatter(
                x=x_h, y=d, mode="lines", name="Pasajeros", line=dict(color=c_tinta, width=3),
                customdata=np.column_stack([g["subidas"].to_numpy(), rango, gap]),
                hovertemplate="Pasajeros: %{y:.1f}% del día (%{customdata[0]:,.0f} subidas)"
                              "<br>Diferencia: %{customdata[2]:+.1f} puntos<extra></extra>",
            ))
            # Rótulos directos (sin leyenda): nombre de cada curva junto a su pico
            c_caja = "rgba(17,24,39,0.85)" if MODO_OSCURO else "rgba(255,255,255,0.85)"
            fig_mt.add_annotation(x=x_h[pk_d], y=d[pk_d], text=f"<b>Pasajeros</b> · punta {slot_to_start(pk_d)}",
                                  showarrow=True, arrowhead=0, arrowcolor=c_tinta, ax=-58, ay=-14,
                                  bgcolor=c_caja, font=dict(size=12, color=c_tinta))
            fig_mt.add_annotation(x=x_h[pk_o], y=o[pk_o], text=f"<b>Buses</b> · punta {slot_to_start(pk_o)}",
                                  showarrow=True, arrowhead=0, arrowcolor=c_bus, ax=40, ay=34,
                                  bgcolor=c_caja, font=dict(size=12, color=c_bus))
            if gap[k_f] > 0.3:
                fig_mt.add_annotation(x=x_h[k_f], y=(d[k_f] + o[k_f]) / 2, text="faltan", showarrow=False,
                                      xanchor="right", xshift=-6, font=dict(size=11, color=c_f))
            if gap[k_s] < -0.3:
                fig_mt.add_annotation(x=x_h[k_s], y=(d[k_s] + o[k_s]) / 2, text="sobran", showarrow=False,
                                      xanchor="left", xshift=6, font=dict(size=11, color=c_s))
            fig_mt.add_vline(x=x_h[slot], line=dict(color="#0F172A", width=1, dash="dash"))
            fig_mt.update_layout(
                height=340,
                margin=dict(l=8, r=12, t=30, b=8),
                plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF",
                showlegend=False,
                hovermode="x unified",
                xaxis=dict(
                    range=[t0, t0 + pd.Timedelta(hours=24)], tickformat="%H:%M", hoverformat="%H:%M",
                    dtick=3 * 3600 * 1000, showgrid=True, gridcolor="#F1F5F9", title="Hora del día",
                ),
                yaxis=dict(title="% del total del día", ticksuffix="%", rangemode="tozero",
                           range=[0, float(max(d.max(), o.max())) * 1.2], showgrid=True, gridcolor="#F1F5F9"),
            )
            mostrar_grafico(fig_mt)

    with c_sc:
        por_paradero = comuna_sel != "Todas"
        sc_unidad = "paradero" if por_paradero else "comuna"
        sc_umbrales = STOP_T if por_paradero else ZONE_T
        st.markdown(
            f'<div class="sec-title">5. Demanda vs. oferta por {sc_unidad} ({slot_start_txt})</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="sec-sub">'
            + ("Cada punto es un paradero (escala logarítmica). " if por_paradero
               else "Cada punto es una comuna con al menos 50 subidas en el tramo. ")
            + 'Sobre la línea roja faltan buses; bajo la línea azul sobran.</div>',
            unsafe_allow_html=True,
        )

        if por_paradero:
            sc_df = df_filt.loc[(df_filt["subidas"] > 0) & (df_filt["buses"] > 0)].copy()
            sc_df["etiqueta"] = sc_df["nombre_paradero"]
            sc_df["pax_bus"] = sc_df["pasajeros_por_bus"]
            sc_df["estado_lbl"] = sc_df["estado_code"].map(ESTADO_CODE_TO_LABEL)
            sc_df["extra"] = sc_df["codigo_paradero"]
        else:
            sc_df = (
                df_filt.groupby(["zona", "comuna"], observed=True, as_index=False)
                .agg(subidas=("subidas", "sum"), buses=("buses", "sum"), paraderos=("stop_idx", "nunique"))
            )
            sc_df = sc_df.loc[(sc_df["buses"] > 0) & (sc_df["subidas"] >= 50)].copy()
            sc_df["pax_bus"] = sc_df["subidas"] / sc_df["buses"]
            sc_df["estado_lbl"] = [ESTADO_CODE_TO_LABEL[int(e)] for e in estado_agregado(sc_df["pax_bus"], ZONE_T)]
            sc_df["etiqueta"] = sc_df["comuna"]
            sc_df["extra"] = "Zona " + sc_df["zona"].astype(str) + " · " + sc_df["paraderos"].astype(str) + " paraderos"

        if not sc_df.empty:
            fig_sc = go.Figure()
            es_log = por_paradero
            if es_log:
                x_min = max(float(sc_df["buses"].min()) * 0.7, 0.5)
                x_max = float(sc_df["buses"].max()) * 1.4
                xs = np.geomspace(x_min, x_max, 40)
            else:
                x_min, x_max = 0.0, float(sc_df["buses"].max()) * 1.08
                xs = np.linspace(0.0, x_max, 40)
            y_max_lin = float(sc_df["subidas"].max()) * 1.12
            ax_pos = (lambda v: np.log10(v)) if es_log else (lambda v: v)
            guias = [
                (sc_umbrales["sobrecarga"], "Faltan buses", "solid"),
                (sc_umbrales["equilibrado"], "Sobran buses", "solid"),
            ]
            for k_val, nombre, dash in guias:
                fig_sc.add_trace(
                    go.Scatter(
                        x=xs, y=xs * k_val, mode="lines", hoverinfo="skip", showlegend=False,
                        line=dict(color=ESTADO_COLORS[nombre], width=1.4, dash=dash),
                    )
                )
                x_lab = xs[-1] if (es_log or xs[-1] * k_val <= y_max_lin) else y_max_lin / k_val
                if not es_log:
                    x_lab *= 0.62  # a mitad de la línea, lejos de las etiquetas de comunas extremas
                fig_sc.add_annotation(
                    x=ax_pos(x_lab), y=ax_pos(x_lab * k_val), xanchor="right", yanchor="bottom",
                    text=f"{nombre}: ≥ {fmt_dec(k_val, 2)}" if nombre == "Faltan buses" else f"{nombre}: < {fmt_dec(k_val, 2)}",
                    showarrow=False, font=dict(size=10, color=ESTADO_COLORS[nombre]), bgcolor="rgba(255,255,255,0.75)",
                )
            for est_name in ESTADO_ORDER:
                d = sc_df.loc[sc_df["estado_lbl"] == est_name]
                if d.empty:
                    continue
                fig_sc.add_trace(
                    go.Scatter(
                        x=d["buses"], y=d["subidas"], mode="markers", name=est_name,
                        marker=dict(
                            size=9 if not por_paradero else 7,
                            color=ESTADO_COLORS[est_name],
                            opacity=0.85,
                            line=dict(color="#FFFFFF", width=0.8),
                        ),
                        customdata=np.stack([d["etiqueta"], d["pax_bus"], d["extra"]], axis=-1),
                        hovertemplate=(
                            "<b>%{customdata[0]}</b> · %{customdata[2]}<br>"
                            "%{y:,.0f} subidas · %{x:,.1f} buses que pasan<br>"
                            "<b>%{customdata[1]:.2f} " + METRICA_TXT + "</b> · " + est_name + "<extra></extra>"
                        ),
                    )
                )
            # Etiquetas directas solo en los casos más extremos (moderación en el etiquetado)
            extremos = pd.concat([
                sc_df.nlargest(3, "pax_bus"),
                sc_df.loc[sc_df["subidas"] >= sc_df["subidas"].median()].nsmallest(2, "pax_bus"),
            ]).drop_duplicates(subset=["etiqueta"])
            for _, r in extremos.iterrows():
                fig_sc.add_annotation(
                    x=ax_pos(r["buses"]), y=ax_pos(r["subidas"]), text=str(r["etiqueta"])[:22],
                    showarrow=True, arrowhead=0, arrowwidth=0.8, arrowcolor="#94A3B8", ax=0, ay=-18,
                    font=dict(size=10, color="#334155"), bgcolor="rgba(255,255,255,0.8)",
                )
            fig_sc.update_layout(
                height=330,
                margin=dict(l=8, r=8, t=28, b=8),
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=11), traceorder="normal"),
                xaxis=dict(
                    title="Buses que pasan (oferta, 30 min)", type="log" if es_log else "linear",
                    showgrid=True, gridcolor="#F1F5F9",
                    range=[np.log10(x_min), np.log10(x_max)] if es_log else [0, x_max],
                ),
                yaxis=dict(
                    title="Subidas (demanda, 30 min)", type="log" if es_log else "linear",
                    showgrid=True, gridcolor="#F1F5F9", range=None if es_log else [0, y_max_lin],
                ),
            )
            mostrar_grafico(fig_sc)
        else:
            st.info("No hay datos con subidas y buses para este filtro.")

    # ---------------------------------------------------------------------------
    # TABLA OPERATIVA DE PARADEROS CRÍTICOS
    # ---------------------------------------------------------------------------
    tab_par.markdown(
        f'<div class="sec-title">6. ¿Qué paraderos necesitan buses? ({tipo_dia} · {hora_txt})</div>',
        unsafe_allow_html=True,
    )
    df_tbl_src = df_filt.copy()
    if not recorridos_sel and zona_paga_sel == "Todos" and len(df_tbl_src.loc[df_tbl_src["subidas"] >= 9.0]) > 0:
        df_tbl_src = df_tbl_src.loc[df_tbl_src["subidas"] >= 9.0]

    mask_col_day = {"Laboral": "zp_mask_laboral", "Sábado": "zp_mask_sabado", "Domingo": "zp_mask_domingo"}[tipo_dia]
    hor_col_day = {"Laboral": "zp_horario_laboral", "Sábado": "zp_horario_sabado", "Domingo": "zp_horario_domingo"}[tipo_dia]


    def fmt_zp_cell(es_zp_val: bool, mask_val: int, hor_val: str) -> str:
        if not es_zp_val:
            return "No"
        if (int(mask_val) >> hora) & 1:
            return f"Activa ({hor_val})" if hor_val else "Activa"
        return f"Inactiva ({hor_val})" if hor_val else "Sin serv. hoy"


    df_tbl_src["Zona Paga"] = [
        fmt_zp_cell(bool(ez), int(m), str(h_str or ""))
        for ez, m, h_str in zip(
            df_tbl_src["es_zona_paga"].tolist(),
            df_tbl_src[mask_col_day].tolist(),
            df_tbl_src[hor_col_day].tolist(),
        )
    ]
    df_tbl_src["Estado"] = df_tbl_src["estado_code"].map(ESTADO_CODE_TO_LABEL)

    if recorridos_sel:
        bus_col_name = f"Buses {recorridos_sel[0]}" if len(recorridos_sel) == 1 else "Buses Ruta"
        frec_col_name = f"Frec. {recorridos_sel[0]} (min)" if len(recorridos_sel) == 1 else "Frec. Ruta (min)"
        df_table = (
            df_tbl_src.sort_values(["pasajeros_por_bus", "subidas"], ascending=[False, False])
            .head(40)[
                [
                    "codigo_paradero",
                    "nombre_paradero",
                    "comuna",
                    "zona",
                    "Zona Paga",
                    "Estado",
                    "subidas",
                    "buses_ruta",
                    "frec_ruta_min",
                    "buses",
                    "pasajeros_por_bus",
                    "recorridos_principales",
                ]
            ]
            .rename(
                columns={
                    "codigo_paradero": "Código",
                    "nombre_paradero": "Paradero",
                    "comuna": "Comuna",
                    "zona": "Zona",
                    "subidas": "Subidas Paradero",
                    "buses_ruta": bus_col_name,
                    "frec_ruta_min": frec_col_name,
                    "buses": "Buses que pasan (30 min)",
                    "pasajeros_por_bus": "Subidas por bus",
                    "recorridos_principales": "Recorridos",
                }
            )
        )
        tbl_col_cfg = {
            "Subidas Paradero": st.column_config.NumberColumn(format="%.0f"),
            bus_col_name: st.column_config.NumberColumn(format="%.1f"),
            frec_col_name: st.column_config.NumberColumn(format="cada %.1f min"),
            "Buses que pasan (30 min)": st.column_config.NumberColumn(format="%.1f"),
            "Subidas por bus": st.column_config.ProgressColumn(
                format="%.2f",
                min_value=0.0,
                max_value=float(max(10.0, df_table["Subidas por bus"].quantile(0.95))),
            ),
        }
    else:
        df_table = (
            df_tbl_src.sort_values(["pasajeros_por_bus", "subidas"], ascending=[False, False])
            .head(40)[
                [
                    "codigo_paradero",
                    "nombre_paradero",
                    "comuna",
                    "zona",
                    "Zona Paga",
                    "Estado",
                    "subidas",
                    "buses",
                    "pasajeros_por_bus",
                    "frec_media_ruta_min",
                    "recorridos_principales",
                ]
            ]
            .rename(
                columns={
                    "codigo_paradero": "Código",
                    "nombre_paradero": "Paradero",
                    "comuna": "Comuna",
                    "zona": "Zona",
                    "subidas": "Subidas",
                    "buses": "Buses que pasan (30 min)",
                    "pasajeros_por_bus": "Subidas por bus",
                    "frec_media_ruta_min": "Frec. / Ruta (min)",
                    "recorridos_principales": "Recorridos",
                }
            )
        )
        tbl_col_cfg = {
            "Subidas": st.column_config.NumberColumn(format="%.0f"),
            "Buses que pasan (30 min)": st.column_config.NumberColumn(format="%.1f"),
            "Subidas por bus": st.column_config.ProgressColumn(
                format="%.2f",
                min_value=0.0,
                max_value=float(max(10.0, df_table["Subidas por bus"].quantile(0.95))),
            ),
            "Frec. / Ruta (min)": st.column_config.NumberColumn(format="cada %.1f min"),
        }

    tab_par.dataframe(
        df_table,
        width="stretch",
        hide_index=True,
        column_config=tbl_col_cfg,
    )

    rec_slug = ("_" + "-".join(recorridos_sel[:3])) if recorridos_sel else ""
    tab_par.download_button(
        label="Descargar paraderos filtrados (CSV)",
        data=df_table.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"red_santiago_{tipo_dia.lower()}_{slot_start_txt.replace(':', '')}{rec_slug}.csv",
        mime="text/csv",
    )
