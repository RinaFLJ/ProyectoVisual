#!/usr/bin/env python3
"""
Enriquece datos_limpios/red_paraderos_catalogo.parquet con la base oficial de
Zonas Pagas del DTPM (Base_Dato_ZP_31-07-2025_L436.xlsx):
  - es_zona_paga (bool)
  - zp_horario_laboral / zp_horario_sabado / zp_horario_domingo (str legible, ej. "16:00–21:00")
  - zp_mask_laboral / zp_mask_sabado / zp_mask_domingo (uint32 bitmask 24 bits: bit h = activa en hora h)
"""

from __future__ import annotations

import os
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict

import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raíz del proyecto
ZP_XLSX = os.path.join(BASE_DIR, "datos_raw", "Base_Dato_ZP_31-07-2025_L436.xlsx")
STOPS_PARQUET = os.path.join(BASE_DIR, "datos_limpios", "red_paraderos_catalogo.parquet")


def parse_time_mins(raw: str) -> int | None:
    s = (raw or "").strip()
    if not s or s in ("-", "0", "00:00:00", "0:00:00"):
        return None
    if ":" in s:
        parts = s.split(":")
        try:
            hh = int(parts[0])
            mm = int(parts[1])
            return hh * 60 + mm
        except ValueError:
            return None
    try:
        frac = float(s)
        if frac <= 0:
            return None
        return int(round(frac * 1440.0))
    except ValueError:
        return None


def fmt_hm(mins: int) -> str:
    h = (mins // 60) % 24
    m = mins % 60
    return f"{h:02d}:{m:02d}"


def interval_to_hour_mask(start_m: int, end_m: int) -> int:
    """Devuelve bitmask de 24 bits donde bit h=1 si [start_m, end_m) traslapa la hora [h*60, (h+1)*60)."""
    if end_m <= start_m:
        end_m += 1440
    mask = 0
    for h in range(24):
        h0, h1 = h * 60, (h + 1) * 60
        if (start_m < h1 and end_m > h0) or (start_m < h1 + 1440 and end_m > h0 + 1440):
            mask |= (1 << h)
    return mask


def load_zonas_pagas() -> dict[str, dict]:
    zp_by_stop: dict[str, dict] = defaultdict(
        lambda: {
            "L_iv": [],
            "S_iv": [],
            "D_iv": [],
            "L_mask": 0,
            "S_mask": 0,
            "D_mask": 0,
        }
    )

    with zipfile.ZipFile(ZP_XLSX) as z:
        ss: list[str] = []
        if "xl/sharedStrings.xml" in z.namelist():
            for _, el in ET.iterparse(z.open("xl/sharedStrings.xml"), events=("end",)):
                if el.tag.endswith("}si"):
                    ss.append("".join(el.itertext()))
                    el.clear()

        with z.open("xl/worksheets/sheet1.xml") as sf:
            for _, el in ET.iterparse(sf, events=("end",)):
                if not el.tag.endswith("}row"):
                    continue
                if el.attrib.get("r") == "1":
                    el.clear()
                    continue
                d: dict[str, str] = {}
                for c in el:
                    col = "".join(ch for ch in c.attrib.get("r", "") if ch.isalpha())
                    t = c.attrib.get("t")
                    v = c.find("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}v")
                    d[col] = (
                        ss[int(v.text)]
                        if (t == "s" and v is not None and v.text is not None)
                        else (v.text if (v is not None and v.text is not None) else "")
                    )
                el.clear()

                estado = d.get("A", "").strip().upper()
                if estado != "OPERATIVA":
                    continue

                codes = []
                for col in ("G", "H"):
                    code = d.get(col, "").strip().upper()
                    if code and code not in ("NO", "-", "N/A"):
                        codes.append(code)
                if not codes:
                    continue

                day_pairs = [
                    ("L", [("U", "V"), ("W", "X")]),
                    ("S", [("Z", "AA"), ("AB", "AC")]),
                    ("D", [("AE", "AF"), ("AG", "AH")]),
                ]

                for code in codes:
                    entry = zp_by_stop[code]
                    for day_k, pairs in day_pairs:
                        for c_ini, c_fin in pairs:
                            m0 = parse_time_mins(d.get(c_ini, ""))
                            m1 = parse_time_mins(d.get(c_fin, ""))
                            if m0 is not None and m1 is not None and m0 != m1:
                                lbl = f"{fmt_hm(m0)}–{fmt_hm(m1)}"
                                if lbl not in entry[f"{day_k}_iv"]:
                                    entry[f"{day_k}_iv"].append(lbl)
                                entry[f"{day_k}_mask"] |= interval_to_hour_mask(m0, m1)

    return zp_by_stop


def main() -> None:
    df = pd.read_parquet(STOPS_PARQUET)
    zp_map = load_zonas_pagas()

    es_zp = []
    hor_l, hor_s, hor_d = [], [], []
    msk_l, msk_s, msk_d = [], [], []

    for code in df["codigo_paradero"].astype(str).str.upper().tolist():
        info = zp_map.get(code)
        if info is not None:
            es_zp.append(True)
            hor_l.append(" · ".join(sorted(info["L_iv"])))
            hor_s.append(" · ".join(sorted(info["S_iv"])))
            hor_d.append(" · ".join(sorted(info["D_iv"])))
            msk_l.append(info["L_mask"])
            msk_s.append(info["S_mask"])
            msk_d.append(info["D_mask"])
        else:
            es_zp.append(False)
            hor_l.append("")
            hor_s.append("")
            hor_d.append("")
            msk_l.append(0)
            msk_s.append(0)
            msk_d.append(0)

    df["es_zona_paga"] = np.array(es_zp, dtype=bool)
    df["zp_horario_laboral"] = hor_l
    df["zp_horario_sabado"] = hor_s
    df["zp_horario_domingo"] = hor_d
    df["zp_mask_laboral"] = np.array(msk_l, dtype=np.uint32)
    df["zp_mask_sabado"] = np.array(msk_s, dtype=np.uint32)
    df["zp_mask_domingo"] = np.array(msk_d, dtype=np.uint32)

    df.to_parquet(STOPS_PARQUET, index=False)

    matched = int(df["es_zona_paga"].sum())
    print(f"OK! Zonas Pagas operativas cruzadas en catálogo: {matched} de {len(df):,} paraderos.")
    pg = df[df["codigo_paradero"] == "PG1745"]
    if not pg.empty:
        r = pg.iloc[0]
        hrs_l = [h for h in range(24) if (int(r["zp_mask_laboral"]) >> h) & 1]
        print(
            f"PG1745 -> es_zona_paga={r['es_zona_paga']}, horario_L='{r['zp_horario_laboral']}', "
            f"horas_activas_L={hrs_l}"
        )


if __name__ == "__main__":
    main()
