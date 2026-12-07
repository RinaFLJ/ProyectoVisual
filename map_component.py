from __future__ import annotations

import base64
import numpy as np
import pandas as pd
import streamlit as st

COMPONENT_CSS = """
#red-map-root {
    position: relative;
    width: 100%;
    height: calc(100dvh - 30px);
    min-height: min(620px, calc(100dvh - 30px));
    max-height: 980px;
    border-radius: 16px;
    overflow: hidden;
    background: #E2E8F0;
    box-shadow: 0 10px 30px rgba(15, 23, 42, 0.12);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    user-select: none;
    touch-action: none;
    /* los ajustes responsivos dependen del ancho del mapa (se angosta al abrir el panel de gráficos) */
    container-type: inline-size;
    container-name: rmroot;
}

#red-map-canvas {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
}

/* Superficies glassmorphism flotantes */
.rm-glass {
    background: rgba(255, 255, 255, 0.90);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border: 1px solid rgba(15, 23, 42, 0.09);
    box-shadow: 0 10px 28px rgba(15, 23, 42, 0.14);
    color: #0F172A;
}

#red-map-root.rm-dark .rm-glass {
    background: rgba(15, 23, 42, 0.86);
    border: 1px solid rgba(248, 250, 252, 0.12);
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.44);
    color: #F8FAFC;
}

/* Columna flotante superior izquierda */
.rm-left-stack {
    position: absolute;
    top: 16px;
    left: 16px;
    z-index: 14;
    display: flex;
    flex-direction: column;
    gap: 8px;
    width: 332px;
    max-width: calc(100% - 32px);
    max-height: calc(100% - 175px);
    pointer-events: none;
}
.rm-left-stack > * {
    pointer-events: auto;
}

/* Chip de identidad superior izquierdo */
.rm-brand {
    border-radius: 14px;
    padding: 10px 13px;
}
.rm-brand-top {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 8px;
}
.rm-brand-row {
    display: flex;
    align-items: center;
    gap: 8px;
    min-width: 0;
}
.rm-pulse {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: #E11D48;
    box-shadow: 0 0 0 4px rgba(225, 29, 72, 0.22);
    flex-shrink: 0;
}
.rm-brand-title {
    font-size: 0.94rem;
    font-weight: 800;
    letter-spacing: -0.01em;
    line-height: 1.15;
}
.rm-brand-question {
    font-size: 0.74rem;
    font-weight: 600;
    opacity: 0.82;
    margin-top: 2px;
    line-height: 1.25;
}
.rm-brand-sub {
    font-size: 0.72rem;
    opacity: 0.68;
    margin-top: 2px;
}
.rm-search-help {
    font-size: 0.68rem;
    opacity: 0.7;
    line-height: 1.3;
}
.rm-rs-results:empty { display: none; }
.rm-route-trigger {
    border: 1px solid rgba(148, 163, 184, 0.35);
    background: rgba(148, 163, 184, 0.12);
    color: inherit;
    border-radius: 9px;
    padding: 4px 8px;
    font-size: 0.72rem;
    font-weight: 700;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    flex-shrink: 0;
    transition: all 0.12s ease;
}
.rm-route-trigger:hover,
.rm-route-trigger.open {
    background: #E11D48;
    color: #FFFFFF;
    border-color: #E11D48;
}

/* Barra de retorno a vista general de zonas */
.rm-zone-bar {
    display: none;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-top: 8px;
    padding-top: 7px;
    border-top: 1px solid rgba(148, 163, 184, 0.24);
}
.rm-zone-bar.show {
    display: flex;
}
.rm-back-btn {
    border: 1px solid rgba(15, 23, 42, 0.18);
    background: #0F172A;
    color: #FFFFFF;
    border-radius: 8px;
    padding: 4px 9px;
    font-size: 0.73rem;
    font-weight: 700;
    cursor: pointer;
    transition: background 0.12s ease;
}
.rm-back-btn:hover {
    background: #E11D48;
    border-color: #E11D48;
}
#red-map-root.rm-dark .rm-back-btn {
    background: #F8FAFC;
    color: #0F172A;
}
#red-map-root.rm-dark .rm-back-btn:hover {
    background: #E11D48;
    color: #FFFFFF;
}
.rm-zone-pill {
    font-size: 0.75rem;
    font-weight: 800;
    color: #E11D48;
}
#red-map-root.rm-dark .rm-zone-pill {
    color: #FDA4AF;
}

.rm-legend-mini {
    display: flex;
    flex-wrap: wrap;
    gap: 9px;
    margin-top: 7px;
    padding-top: 7px;
    border-top: 1px solid rgba(148, 163, 184, 0.24);
    font-size: 0.71rem;
    font-weight: 600;
}
.rm-leg-item {
    display: inline-flex;
    align-items: center;
    gap: 4px;
}
.rm-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    display: inline-block;
    flex-shrink: 0;
}

/* Píldoras de recorridos activos */
.rm-active-routes {
    display: none;
    flex-wrap: wrap;
    align-items: center;
    gap: 5px;
    margin-top: 8px;
    padding-top: 7px;
    border-top: 1px solid rgba(148, 163, 184, 0.24);
}
.rm-active-routes.show {
    display: flex;
}
.rm-ar-pill {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 2px 7px;
    border-radius: 999px;
    color: #FFFFFF;
    font-size: 0.72rem;
    font-weight: 800;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.18);
}
.rm-ar-pill button {
    border: none;
    background: rgba(255, 255, 255, 0.24);
    color: #FFFFFF;
    width: 15px;
    height: 15px;
    border-radius: 50%;
    font-size: 0.65rem;
    line-height: 1;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding: 0;
}
.rm-ar-pill button:hover {
    background: rgba(255, 255, 255, 0.42);
}
.rm-ar-clear {
    border: none;
    background: transparent;
    color: #E11D48;
    font-size: 0.71rem;
    font-weight: 700;
    cursor: pointer;
    padding: 2px 4px;
    text-decoration: underline;
}
#red-map-root.rm-dark .rm-ar-clear {
    color: #FDA4AF;
}

/* Buscador flotante de recorridos */
.rm-route-search-box {
    display: none;
    flex-direction: column;
    gap: 6px;
    border-radius: 14px;
    padding: 10px 12px;
}
.rm-route-search-box.open {
    display: flex;
    animation: rmFadeDown 0.14s ease-out;
}
@keyframes rmFadeDown {
    from { opacity: 0; transform: translateY(-6px); }
    to { opacity: 1; transform: translateY(0); }
}
.rm-rs-results {
    max-height: 210px;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 3px;
}
.rm-rs-item {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    width: 100%;
    text-align: left;
    border: 1px solid transparent;
    background: rgba(148, 163, 184, 0.08);
    color: inherit;
    padding: 5px 8px;
    border-radius: 9px;
    cursor: pointer;
    font-size: 0.76rem;
    transition: background 0.1s ease, border-color 0.1s ease;
}
.rm-rs-item:hover {
    background: rgba(148, 163, 184, 0.18);
}
.rm-rs-item.selected {
    background: rgba(225, 29, 72, 0.11);
    border-color: rgba(225, 29, 72, 0.42);
}
.rm-rs-left {
    display: flex;
    align-items: center;
    gap: 7px;
    min-width: 0;
}
.rm-rs-code {
    padding: 2px 6px;
    border-radius: 6px;
    color: #FFFFFF;
    font-weight: 800;
    font-size: 0.72rem;
    min-width: 34px;
    text-align: center;
    flex-shrink: 0;
}
.rm-rs-name {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    opacity: 0.84;
    font-size: 0.74rem;
}
.rm-rs-check {
    font-size: 0.75rem;
    font-weight: 800;
    color: #E11D48;
    flex-shrink: 0;
}

/* Inspector interactivo de paradero */
.rm-stop-card {
    display: none;
    flex-direction: column;
    gap: 8px;
    border-radius: 14px;
    padding: 12px 13px;
    overflow-y: auto;
    max-height: 410px;
}
.rm-stop-card.open {
    display: flex;
    animation: rmFadeDown 0.15s ease-out;
}
.rm-sc-head {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 8px;
}
.rm-sc-title {
    font-size: 0.88rem;
    font-weight: 800;
    line-height: 1.2;
}
.rm-sc-code {
    display: inline-block;
    font-size: 0.69rem;
    font-weight: 700;
    background: rgba(148, 163, 184, 0.2);
    padding: 1px 6px;
    border-radius: 6px;
    margin-left: 4px;
    vertical-align: middle;
}
.rm-sc-meta {
    font-size: 0.74rem;
    opacity: 0.75;
    margin-top: 2px;
}
.rm-sc-metrics {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 6px;
    padding: 7px 0;
    border-top: 1px solid rgba(148, 163, 184, 0.22);
    border-bottom: 1px solid rgba(148, 163, 184, 0.22);
}
.rm-sc-m {
    display: flex;
    flex-direction: column;
}
.rm-sc-mk {
    font-size: 0.64rem;
    text-transform: uppercase;
    font-weight: 700;
    opacity: 0.65;
}
.rm-sc-mv {
    font-size: 0.86rem;
    font-weight: 800;
    font-variant-numeric: tabular-nums;
}
.rm-sc-routes-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
}
.rm-sc-routes-lbl {
    font-size: 0.72rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    opacity: 0.75;
}
.rm-sc-actions {
    display: flex;
    gap: 6px;
}
.rm-sc-act-btn {
    border: 1px solid rgba(148, 163, 184, 0.35);
    background: rgba(148, 163, 184, 0.12);
    color: inherit;
    border-radius: 7px;
    padding: 2px 7px;
    font-size: 0.69rem;
    font-weight: 700;
    cursor: pointer;
}
.rm-sc-act-btn:hover {
    border-color: #E11D48;
    color: #E11D48;
}
.rm-sc-hint {
    font-size: 0.71rem;
    opacity: 0.7;
    line-height: 1.3;
}
.rm-sc-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
}
.rm-rpill {
    border-radius: 8px;
    padding: 4px 8px;
    font-size: 0.74rem;
    font-weight: 800;
    cursor: pointer;
    border: 1.5px solid transparent;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    transition: transform 0.1s ease, opacity 0.12s ease, box-shadow 0.12s ease;
}
.rm-rpill:hover {
    transform: translateY(-1px);
}
.rm-rpill.on {
    color: #FFFFFF;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.18);
}
.rm-rpill.off {
    background: transparent !important;
    opacity: 0.48;
    color: inherit;
}
.rm-rpill.off:hover {
    opacity: 0.85;
}

/* Tira flotante KPI superior derecha */
.rm-kpis {
    position: absolute;
    top: 16px;
    right: 16px;
    z-index: 10;
    border-radius: 14px;
    padding: 8px 14px;
    display: flex;
    align-items: center;
    gap: 16px;
}
.rm-kpi {
    display: flex;
    flex-direction: column;
    min-width: 68px;
}
.rm-kpi-lbl {
    font-size: 0.66rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    opacity: 0.65;
    line-height: 1.1;
}
.rm-kpi-val {
    font-size: 1.05rem;
    font-weight: 800;
    line-height: 1.2;
    font-variant-numeric: tabular-nums;
}
.rm-kpi-val.danger {
    color: #E11D48;
}
#red-map-root.rm-dark .rm-kpi-val.danger {
    color: #FB7185;
}
.rm-kpi-sep {
    width: 1px;
    height: 26px;
    background: rgba(148, 163, 184, 0.3);
}

/* Isla flotante central inferior: deslizador cada 30 min */
.rm-time-island {
    position: absolute;
    bottom: 20px;
    left: 50%;
    transform: translateX(-50%);
    z-index: 12;
    border-radius: 18px;
    padding: 10px 18px 10px 12px;
    display: flex;
    align-items: center;
    gap: 14px;
    /* deja libres el zoom (izquierda) y los botones Gráficos + filtros (derecha) */
    width: min(800px, calc(100% - 420px));
}
/* Selector de tipo de día dentro de la isla de horas (sincronizado con el panel de filtros) */
.rm-island-day {
    flex-shrink: 0;
    width: 222px;
}
.rm-island-day .rm-seg-btn {
    padding: 8px 6px;
    font-size: 0.78rem;
}
.rm-play-btn {
    width: 40px;
    height: 40px;
    border-radius: 12px;
    border: none;
    background: #E11D48;
    color: #FFFFFF;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    flex-shrink: 0;
    box-shadow: 0 4px 12px rgba(225, 29, 72, 0.32);
    transition: transform 0.12s ease, background 0.15s ease;
}
.rm-play-btn:hover {
    background: #BE123C;
    transform: scale(1.04);
}
.rm-play-btn:active {
    transform: scale(0.97);
}
.rm-hour-readout {
    display: flex;
    flex-direction: column;
    min-width: 96px;
    flex-shrink: 0;
}
.rm-hour-big {
    font-size: 1.24rem;
    font-weight: 800;
    line-height: 1.05;
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.02em;
}
.rm-hour-tag {
    font-size: 0.7rem;
    font-weight: 700;
    color: #E11D48;
    margin-top: 2px;
}
#red-map-root.rm-dark .rm-hour-tag {
    color: #FDA4AF;
}
.rm-slider-wrap {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 0;
}
.rm-slider {
    -webkit-appearance: none;
    appearance: none;
    width: 100%;
    height: 6px;
    border-radius: 999px;
    background: linear-gradient(90deg, #CBD5E1 0%, #E11D48 33%, #94A3B8 55%, #F59E0B 78%, #CBD5E1 100%);
    outline: none;
    cursor: pointer;
}
.rm-slider::-webkit-slider-thumb {
    -webkit-appearance: none;
    appearance: none;
    width: 18px;
    height: 18px;
    border-radius: 50%;
    background: #FFFFFF;
    border: 3px solid #E11D48;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.25);
    cursor: grab;
    transition: transform 0.1s ease;
}
.rm-slider::-webkit-slider-thumb:hover {
    transform: scale(1.15);
}
.rm-slider::-moz-range-thumb {
    width: 18px;
    height: 18px;
    border-radius: 50%;
    background: #FFFFFF;
    border: 3px solid #E11D48;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.25);
    cursor: grab;
}
.rm-ticks {
    display: flex;
    justify-content: space-between;
    font-size: 0.67rem;
    font-weight: 600;
    opacity: 0.62;
    font-variant-numeric: tabular-nums;
    padding: 0 2px;
}

/* Cuadradito flotante abajo a la derecha (activar/desactivar filtros) */
.rm-filter-fab {
    position: absolute;
    bottom: 20px;
    right: 20px;
    z-index: 15;
    width: 48px;
    height: 48px;
    border-radius: 14px;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: transform 0.14s ease, border-color 0.15s ease, background 0.15s ease;
}
.rm-filter-fab:hover {
    transform: translateY(-1px);
    border-color: rgba(225, 29, 72, 0.45);
}
.rm-filter-fab.open {
    background: #E11D48 !important;
    color: #FFFFFF !important;
    border-color: #E11D48 !important;
}
.rm-fab-badge {
    position: absolute;
    top: -5px;
    right: -5px;
    min-width: 18px;
    height: 18px;
    border-radius: 999px;
    background: #E11D48;
    color: #FFFFFF;
    font-size: 0.68rem;
    font-weight: 800;
    display: none;
    align-items: center;
    justify-content: center;
    padding: 0 4px;
    box-shadow: 0 2px 6px rgba(225, 29, 72, 0.45);
}
.rm-fab-badge.show {
    display: flex;
}

/* Panel flotante de filtros (oculto por defecto) */
.rm-filter-panel {
    position: absolute;
    bottom: 74px;
    right: 20px;
    z-index: 15;
    width: 316px;
    max-height: calc(100% - 104px);
    overflow-y: auto;
    border-radius: 16px;
    padding: 11px 13px;
    display: none;
    flex-direction: column;
    gap: 8px;
}
.rm-filter-panel.open {
    display: flex;
    animation: rmFadeUp 0.16s ease-out;
}
@keyframes rmFadeUp {
    from { opacity: 0; transform: translateY(8px) scale(0.98); }
    to { opacity: 1; transform: translateY(0) scale(1); }
}
.rm-fp-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-bottom: 6px;
    border-bottom: 1px solid rgba(148, 163, 184, 0.25);
}
.rm-fp-title {
    font-size: 0.88rem;
    font-weight: 800;
}
.rm-fp-close {
    border: none;
    background: transparent;
    color: inherit;
    opacity: 0.65;
    cursor: pointer;
    font-size: 1rem;
    padding: 2px 6px;
    border-radius: 6px;
}
.rm-fp-close:hover {
    opacity: 1;
    background: rgba(148, 163, 184, 0.18);
}
.rm-field {
    display: flex;
    flex-direction: column;
    gap: 4px;
}
.rm-field-lbl {
    font-size: 0.71rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    opacity: 0.7;
}
.rm-seg {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 4px;
    background: rgba(148, 163, 184, 0.16);
    padding: 3px;
    border-radius: 10px;
}
.rm-seg.two {
    grid-template-columns: repeat(2, 1fr);
}
.rm-seg-btn {
    border: none;
    background: transparent;
    color: inherit;
    font-size: 0.75rem;
    font-weight: 600;
    padding: 5px 6px;
    border-radius: 8px;
    cursor: pointer;
    transition: all 0.12s ease;
}
.rm-seg-btn.active {
    background: #FFFFFF;
    color: #0F172A;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.12);
    font-weight: 700;
}
#red-map-root.rm-dark .rm-seg-btn.active {
    background: #E11D48;
    color: #FFFFFF;
}
.rm-select, .rm-input {
    width: 100%;
    padding: 6px 9px;
    border-radius: 9px;
    border: 1px solid rgba(148, 163, 184, 0.35);
    background: rgba(255, 255, 255, 0.78);
    color: #0F172A;
    font-size: 0.79rem;
    outline: none;
    box-sizing: border-box;
}
#red-map-root.rm-dark .rm-select,
#red-map-root.rm-dark .rm-input {
    background: rgba(30, 41, 59, 0.9);
    color: #F8FAFC;
    border-color: rgba(148, 163, 184, 0.25);
}
.rm-select:focus, .rm-input:focus {
    border-color: #E11D48;
}
.rm-chips {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 5px;
}
.rm-chip {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 5px 8px;
    border-radius: 9px;
    border: 1px solid rgba(148, 163, 184, 0.32);
    background: transparent;
    color: inherit;
    font-size: 0.74rem;
    font-weight: 600;
    cursor: pointer;
    opacity: 0.42;
    transition: all 0.12s ease;
}
.rm-chip.active {
    opacity: 1;
    background: rgba(148, 163, 184, 0.12);
    border-color: rgba(15, 23, 42, 0.22);
}
#red-map-root.rm-dark .rm-chip.active {
    border-color: rgba(248, 250, 252, 0.3);
}
.rm-toggle-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 0.77rem;
    font-weight: 600;
    cursor: pointer;
    padding: 2px 0;
}
.rm-reset-btn {
    width: 100%;
    padding: 7px 10px;
    border-radius: 9px;
    border: 1px solid rgba(225, 29, 72, 0.32);
    background: rgba(225, 29, 72, 0.08);
    color: #BE123C;
    font-size: 0.76rem;
    font-weight: 700;
    cursor: pointer;
    transition: background 0.12s ease;
}
.rm-reset-btn:hover {
    background: rgba(225, 29, 72, 0.16);
}
#red-map-root.rm-dark .rm-reset-btn {
    color: #FDA4AF;
}

/* Botón rápido para volver a centrar Santiago */
.rm-home-btn {
    position: absolute;
    bottom: 132px;
    left: 18px;
    z-index: 10;
    width: 30px;
    height: 30px;
    border-radius: 8px;
    border: 1px solid rgba(15, 23, 42, 0.12);
    background: rgba(255, 255, 255, 0.92);
    color: #0F172A;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.12);
    transition: background 0.12s ease, transform 0.12s ease;
}
.rm-home-btn:hover {
    background: #FFFFFF;
    color: #E11D48;
    transform: scale(1.05);
}
#red-map-root.rm-dark .rm-home-btn {
    background: rgba(15, 23, 42, 0.88);
    color: #F8FAFC;
    border-color: rgba(248, 250, 252, 0.15);
}

/* Botón que abre/cierra el panel flotante de gráficos (a la izquierda del botón de filtros) */
.rm-scroll-hint {
    position: absolute;
    bottom: 20px;
    right: 78px;
    z-index: 15;
    height: 48px;
    border-radius: 14px;
    padding: 0 16px;
    display: flex;
    align-items: center;
    gap: 8px;
    white-space: nowrap;
    font-size: 0.84rem;
    font-weight: 800;
    cursor: pointer;
    background: #0F172A !important;
    color: #FFFFFF !important;
    border: none !important;
    box-shadow: 0 8px 20px rgba(15, 23, 42, 0.28) !important;
    transition: transform 0.12s ease, background 0.15s ease;
}
.rm-scroll-hint:hover {
    background: #1E293B !important;
    transform: translateY(-1px);
}
body.rm-panel-open .rm-scroll-hint {
    background: #E11D48 !important;
}

/* Popup hover MapLibre */
.maplibregl-popup-content {
    border-radius: 12px !important;
    padding: 9px 11px !important;
    box-shadow: 0 12px 28px rgba(15, 23, 42, 0.22) !important;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif !important;
    color: #0F172A !important;
    min-width: 225px;
}
.rm-pop-head {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 8px;
    margin-bottom: 4px;
}
.rm-pop-title {
    font-weight: 800;
    font-size: 0.84rem;
    line-height: 1.2;
}
.rm-pop-code {
    font-size: 0.69rem;
    font-weight: 700;
    color: #64748B;
    background: #F1F5F9;
    padding: 2px 6px;
    border-radius: 6px;
    flex-shrink: 0;
}
.rm-pop-meta {
    font-size: 0.73rem;
    color: #475569;
    margin-bottom: 5px;
}
.rm-pop-badge {
    display: inline-block;
    font-size: 0.69rem;
    font-weight: 700;
    color: #FFFFFF;
    padding: 2px 8px;
    border-radius: 999px;
    margin-bottom: 6px;
}
.rm-zp-badge {
    display: inline-block;
    font-size: 0.68rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 999px;
    margin-left: 4px;
    margin-bottom: 6px;
    vertical-align: middle;
}
.rm-zp-badge.active {
    background: #1E293B;
    color: #F8FAFC;
}
#red-map-root.rm-dark .rm-zp-badge.active {
    background: #E2E8F0;
    color: #0F172A;
}
.rm-zp-badge.inactive {
    background: rgba(148, 163, 184, 0.22);
    color: #475569;
}
#red-map-root.rm-dark .rm-zp-badge.inactive {
    background: rgba(148, 163, 184, 0.22);
    color: #CBD5E1;
}
.rm-pop-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 5px 10px;
    font-size: 0.74rem;
    border-top: 1px solid #E2E8F0;
    padding-top: 6px;
}
.rm-pop-k {
    color: #64748B;
    font-size: 0.67rem;
}
.rm-pop-v {
    font-weight: 800;
    color: #0F172A;
}
.rm-pop-routes {
    margin-top: 5px;
    padding-top: 5px;
    border-top: 1px solid #E2E8F0;
    font-size: 0.71rem;
    color: #334155;
}
.rm-pop-cta {
    margin-top: 6px;
    font-size: 0.7rem;
    font-weight: 700;
    color: #E11D48;
}

@container rmroot (max-width: 960px) {
    /* mapa angosto: el botón de gráficos sube sobre el de filtros */
    .rm-scroll-hint { bottom: 84px; right: 20px; height: 42px; }
    .rm-left-stack { width: 280px; }
    .rm-kpis {
        padding: 6px 10px;
        gap: 10px;
    }
    .rm-kpi { min-width: 52px; }
    .rm-kpi-val { font-size: 0.9rem; }
    .rm-time-island {
        width: calc(100% - 92px);
        left: 14px;
        transform: none;
        padding: 8px 12px 8px 10px;
        gap: 10px;
    }
}

@container rmroot (max-width: 720px) {
    .rm-scroll-hint { bottom: 140px; }
    .rm-time-island { flex-wrap: wrap; row-gap: 8px; }
    .rm-island-day { order: 3; width: 100%; }
    .rm-hour-readout { min-width: 0; }
    .rm-ticks span:nth-child(2), .rm-ticks span:nth-child(4) { display: none; }
}

@container rmroot (max-width: 640px) {
    .rm-kpis { display: none; }
    .rm-left-stack { width: 268px; }
}
"""

COMPONENT_HTML = """
<div id="red-map-root">
    <div id="red-map-canvas"></div>

    <!-- Columna superior izquierda -->
    <div class="rm-left-stack">
        <div class="rm-brand rm-glass">
            <div class="rm-brand-top">
                <div class="rm-brand-row">
                    <span class="rm-pulse"></span>
                    <div>
                        <div class="rm-brand-title">Sistema Red · Distribución de Buses</div>
                        <div class="rm-brand-sub" id="rm-brand-sub">Laboral · 07:00 – 07:29 · Haz clic en una zona</div>
                    </div>
                </div>
            </div>

            <!-- Barra de navegación cuando entras a una zona -->
            <div class="rm-zone-bar" id="rm-zone-bar">
                <button class="rm-back-btn" id="rm-back-btn">← Volver a Santiago</button>
                <span class="rm-zone-pill" id="rm-zone-pill">Zona Oriente</span>
            </div>

            <div class="rm-legend-mini">
                <span class="rm-leg-item"><span class="rm-dot" style="background:#E11D48"></span>Faltan</span>
                <span class="rm-leg-item"><span class="rm-dot" style="background:#F59E0B"></span>Presión</span>
                <span class="rm-leg-item"><span class="rm-dot" style="background:#94A3B8"></span>Equilibrio</span>
                <span class="rm-leg-item"><span class="rm-dot" style="background:#2563EB"></span>Sobran</span>
            </div>
            <div class="rm-active-routes" id="rm-active-routes"></div>
        </div>

        <!-- Inspector interactivo de paradero -->
        <div class="rm-stop-card rm-glass" id="rm-stop-card">
            <div class="rm-sc-head">
                <div>
                    <div class="rm-sc-title" id="rm-sc-title">Paradero</div>
                    <div class="rm-sc-meta" id="rm-sc-meta">Comuna · Zona</div>
                </div>
                <button class="rm-fp-close" id="rm-sc-close" title="Cerrar paradero">✕</button>
            </div>
            <div id="rm-sc-badge-wrap"></div>
            <div class="rm-sc-metrics">
                <div class="rm-sc-m"><span class="rm-sc-mk" id="rm-sc-sub-lbl" title="El DTPM publica las subidas por paradero, no por recorrido">Subidas</span><span class="rm-sc-mv" id="rm-sc-sub">—</span></div>
                <div class="rm-sc-m" title="Validaciones acumuladas en este paradero desde las 00:00 hasta este tramo"><span class="rm-sc-mk">Acum. día</span><span class="rm-sc-mv" id="rm-sc-cum">—</span></div>
                <div class="rm-sc-m"><span class="rm-sc-mk" id="rm-sc-bus-lbl">Buses</span><span class="rm-sc-mv" id="rm-sc-bus">—</span></div>
                <div class="rm-sc-m"><span class="rm-sc-mk" id="rm-sc-esp-lbl">Frec./ruta</span><span class="rm-sc-mv" id="rm-sc-esp">—</span></div>
            </div>
            <div class="rm-sc-routes-head">
                <span class="rm-sc-routes-lbl" id="rm-sc-routes-lbl">Recorridos disponibles</span>
                <div class="rm-sc-actions">
                    <button class="rm-sc-act-btn" id="rm-sc-only-stop" title="Dejar activos solo los recorridos de este paradero">Solo estos</button>
                    <button class="rm-sc-act-btn" id="rm-sc-show-all" title="Volver a mostrar todos los recorridos">Todos</button>
                </div>
            </div>
            <div class="rm-sc-hint">Haz clic en un recorrido para aislarlo o activar/desactivar los que quieras ver en el mapa y gráficos.</div>
            <div class="rm-sc-pills" id="rm-sc-pills"></div>
        </div>
    </div>

    <!-- KPIs compactos flotantes arriba derecha -->
    <div class="rm-kpis rm-glass">
        <div class="rm-kpi">
            <span class="rm-kpi-lbl" id="rm-kpi-sub-lbl" title="El DTPM publica las subidas por paradero, no por recorrido">Subidas</span>
            <span class="rm-kpi-val" id="rm-kpi-sub">—</span>
        </div>
        <div class="rm-kpi-sep"></div>
        <div class="rm-kpi" title="Total de subidas acumuladas desde las 00:00 hasta el tramo seleccionado">
            <span class="rm-kpi-lbl">Acum. día</span>
            <span class="rm-kpi-val" id="rm-kpi-cum">—</span>
        </div>
        <div class="rm-kpi-sep"></div>
        <div class="rm-kpi" title="Buses físicos estimados circulando simultáneamente en calle según el GTFS (Ley de Little: tiempo de viaje / frecuencia)">
            <span class="rm-kpi-lbl" id="rm-kpi-bus-lbl">Buses en calle</span>
            <span class="rm-kpi-val" id="rm-kpi-bus">—</span>
        </div>
        <div class="rm-kpi-sep"></div>
        <div class="rm-kpi" title="Frecuencia promedio por recorrido calculada sobre todos los paraderos visibles en este tramo de 30 min">
            <span class="rm-kpi-lbl" id="rm-kpi-frec-lbl">Frec. prom.</span>
            <span class="rm-kpi-val" id="rm-kpi-frec">—</span>
        </div>
    </div>

    <!-- Botón rápido para recentrar Santiago -->
    <button class="rm-home-btn" id="rm-home-btn" title="Volver a vista general de Santiago">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="12" cy="12" r="3"></circle>
            <path d="M12 2v4M12 18v4M2 12h4M18 12h4"></path>
        </svg>
    </button>

    <!-- Abre/cierra el panel flotante con tarjetas y gráficos -->
    <button class="rm-scroll-hint rm-glass" id="rm-scroll-hint" type="button" title="Abrir el diagnóstico con tarjetas y gráficos">
        <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><line x1="5" y1="20" x2="5" y2="12"/><line x1="12" y1="20" x2="12" y2="5"/><line x1="19" y1="20" x2="19" y2="9"/></svg><span id="rm-hint-lbl">Ver gráficos</span>
    </button>

    <!-- Isla flotante central inferior: deslizador cada 30 min -->
    <div class="rm-time-island rm-glass">
        <button class="rm-play-btn" id="rm-play-btn" title="Reproducir evolución de 24 horas">
            <svg id="rm-play-icon" width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                <path d="M8 5v14l11-7z"/>
            </svg>
        </button>
        <div class="rm-hour-readout">
            <span class="rm-hour-big" id="rm-hour-label">07:00</span>
            <span class="rm-hour-tag" id="rm-hour-tag">Punta Mañana</span>
        </div>
        <div class="rm-slider-wrap">
            <input type="range" min="0" max="47" step="1" value="14" class="rm-slider" id="rm-hour-slider" />
            <div class="rm-ticks">
                <span>00:00</span><span>06:00</span><span>12:00</span><span>18:00</span><span>23:30</span>
            </div>
        </div>
        <div class="rm-seg rm-day-seg rm-island-day" id="rm-day-seg-island" role="group" aria-label="Tipo de día">
            <button class="rm-seg-btn active" data-val="Laboral">Laboral</button>
            <button class="rm-seg-btn" data-val="Sábado">Sábado</button>
            <button class="rm-seg-btn" data-val="Domingo">Domingo</button>
        </div>
    </div>

    <!-- Panel flotante de filtros (inicia desactivado / cerrado) -->
    <div class="rm-filter-panel rm-glass" id="rm-filter-panel">
        <div class="rm-fp-header">
            <span class="rm-fp-title">Buscar y filtrar</span>
            <button class="rm-fp-close" id="rm-fp-close" title="Cerrar filtros">✕</button>
        </div>

        <div class="rm-field">
            <span class="rm-field-lbl">Buscar paradero o recorrido</span>
            <input type="text" class="rm-input" id="rm-search-input" placeholder="Ej: 210, Escuela Militar, PG1745..." />
            <span class="rm-search-help" id="rm-search-help">Filtra los paraderos del mapa. Para ver el trazado de un recorrido, elígelo en la lista.</span>
            <div class="rm-rs-results" id="rm-rs-results"></div>
        </div>

        <div class="rm-field">
            <span class="rm-field-lbl">Tipo de día</span>
            <div class="rm-seg rm-day-seg" id="rm-day-seg">
                <button class="rm-seg-btn active" data-val="Laboral">Laboral</button>
                <button class="rm-seg-btn" data-val="Sábado">Sábado</button>
                <button class="rm-seg-btn" data-val="Domingo">Domingo</button>
            </div>
        </div>

        <div class="rm-field">
            <span class="rm-field-lbl">Visualización (dentro de zona)</span>
            <div class="rm-seg two" id="rm-mode-seg">
                <button class="rm-seg-btn active" data-val="points">Paraderos</button>
                <button class="rm-seg-btn" data-val="heat">Mapa de calor</button>
            </div>
        </div>

        <div class="rm-field">
            <span class="rm-field-lbl">Mapa base</span>
            <div class="rm-seg" id="rm-style-seg">
                <button class="rm-seg-btn active" data-val="light">Claro</button>
                <button class="rm-seg-btn" data-val="dark">Oscuro</button>
                <button class="rm-seg-btn" data-val="osm">Calles</button>
            </div>
        </div>

        <div class="rm-field">
            <span class="rm-field-lbl">Zona de Santiago</span>
            <select class="rm-select" id="rm-mz-select">
                <option value="Todas">Vista por zonas (Gran Santiago)</option>
            </select>
        </div>

        <div class="rm-field">
            <span class="rm-field-lbl">Comuna</span>
            <select class="rm-select" id="rm-com-select">
                <option value="Todas">Todas las comunas</option>
            </select>
        </div>

        <div class="rm-field">
            <span class="rm-field-lbl">Estado de distribución</span>
            <div class="rm-chips" id="rm-state-chips">
                <button class="rm-chip active" data-code="3"><span class="rm-dot" style="background:#E11D48"></span>Faltan buses</button>
                <button class="rm-chip active" data-code="2"><span class="rm-dot" style="background:#F59E0B"></span>Presión</button>
                <button class="rm-chip active" data-code="1"><span class="rm-dot" style="background:#94A3B8"></span>Equilibrio</button>
                <button class="rm-chip active" data-code="0"><span class="rm-dot" style="background:#2563EB"></span>Sobran buses</button>
            </div>
        </div>

        <div class="rm-field">
            <span class="rm-field-lbl">Tipo de paradero</span>
            <div class="rm-seg" id="rm-tipo-seg">
                <button class="rm-seg-btn active" data-val="Todos">Todos</button>
                <button class="rm-seg-btn" data-val="Nodo Mayor / Intermodal">Intermodal</button>
                <button class="rm-seg-btn" data-val="Paradero Regular">Regular</button>
            </div>
        </div>

        <div class="rm-field">
            <span class="rm-field-lbl">Zona Paga</span>
            <div class="rm-seg" id="rm-zp-seg">
                <button class="rm-seg-btn active" data-val="Todos">Todos</button>
                <button class="rm-seg-btn" data-val="Solo ZP">Solo ZP</button>
                <button class="rm-seg-btn" data-val="Sin ZP">Sin ZP</button>
            </div>
        </div>

        <label class="rm-toggle-row">
            <span>Solo alta actividad (≥ 10 sub/30m)</span>
            <input type="checkbox" id="rm-min-dem-chk" />
        </label>

        <button class="rm-reset-btn" id="rm-reset-btn">Restablecer filtros</button>
    </div>

    <!-- Cuadradito flotante abajo a la derecha -->
    <button class="rm-filter-fab rm-glass" id="rm-filter-fab" title="Activar o desactivar filtros">
        <span class="rm-fab-badge" id="rm-fab-badge">0</span>
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <line x1="4" y1="6" x2="20" y2="6"></line>
            <line x1="4" y1="12" x2="20" y2="12"></line>
            <line x1="4" y1="18" x2="20" y2="18"></line>
            <circle cx="9" cy="6" r="2.2" fill="currentColor"></circle>
            <circle cx="15" cy="12" r="2.2" fill="currentColor"></circle>
            <circle cx="10" cy="18" r="2.2" fill="currentColor"></circle>
        </svg>
    </button>
</div>
"""

COMPONENT_JS = r"""
function loadMapLibre() {
    if (window.maplibregl) return Promise.resolve(window.maplibregl);
    if (window.__maplibreLoadingPromise) return window.__maplibreLoadingPromise;

    window.__maplibreLoadingPromise = new Promise((resolve, reject) => {
        if (!document.getElementById('maplibre-gl-css-link')) {
            const link = document.createElement('link');
            link.id = 'maplibre-gl-css-link';
            link.rel = 'stylesheet';
            link.href = 'https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css';
            document.head.appendChild(link);
        }
        const tryLoad = (url, fallbackUrl) => {
            const s = document.createElement('script');
            s.src = url;
            s.async = true;
            s.onload = () => resolve(window.maplibregl);
            s.onerror = () => {
                if (fallbackUrl) tryLoad(fallbackUrl, null);
                else reject(new Error('No se pudo cargar MapLibre GL JS'));
            };
            document.head.appendChild(s);
        };
        tryLoad(
            'https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js',
            'https://cdn.jsdelivr.net/npm/maplibre-gl@4.7.1/dist/maplibre-gl.js'
        );
    });
    return window.__maplibreLoadingPromise;
}

function decodeBase64ToUint16(b64) {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return new Uint16Array(bytes.buffer);
}

function decodeBase64ToFloat32(b64) {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return new Float32Array(bytes.buffer);
}

function fmtInt(n) {
    return Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.');
}

function fmtRoundRatio(n) {
    if (n <= 0) return '0';
    if (n < 0.5) return '<1';
    return fmtInt(n);
}

function hourTag(h) {
    if (h < 6) return 'Madrugada';
    if (h < 9) return 'Punta Mañana';
    if (h < 12) return 'Fuera de Punta AM';
    if (h < 17) return 'Valle / Mediodía';
    if (h < 21) return 'Punta Tarde';
    return 'Nocturno';
}

function slotToStart(sl) {
    const hh = String(Math.floor(sl / 2)).padStart(2, '0');
    const mm = (sl % 2 === 0) ? '00' : '30';
    return `${hh}:${mm}`;
}

function slotToRange(sl) {
    const hh = String(Math.floor(sl / 2)).padStart(2, '0');
    return (sl % 2 === 0) ? `${hh}:00 – ${hh}:29` : `${hh}:30 – ${hh}:59`;
}

const ESTADO_LABELS = [
    'Sobran buses',
    'Equilibrio',
    'Presión',
    'Faltan buses'
];
const ESTADO_COLORS = ['#2563EB', '#94A3B8', '#F59E0B', '#E11D48'];

// Umbrales de zona (subidas / pasadas de bus) = percentiles p25/p80/p95 calculados en
// generar_datos_horarios.py; llegan desde Python en data.zone_thresholds.
let ZONE_T = { equilibrado: 0.45, alta_presion: 0.95, sobrecarga: 1.35 };

function zoneDiagnosis(carga) {
    if (carga >= ZONE_T.sobrecarga) return { label: 'Faltan buses', color: '#E11D48' };
    if (carga >= ZONE_T.alta_presion) return { label: 'Presión', color: '#F59E0B' };
    if (carga >= ZONE_T.equilibrado) return { label: 'Equilibrio', color: '#94A3B8' };
    return { label: 'Sobran buses', color: '#2563EB' };
}

const BASEMAP_STYLES = {
    light: 'https://tiles.openfreemap.org/styles/positron',
    dark: 'https://tiles.openfreemap.org/styles/dark',
    osm: 'https://tiles.openfreemap.org/styles/bright'
};

function makeStyle(basemapKey) {
    return BASEMAP_STYLES[basemapKey] || BASEMAP_STYLES.light;
}

export default function(component) {
    const { data, setStateValue, parentElement } = component;
    if (data && data.zone_thresholds) ZONE_T = data.zone_thresholds;
    const root = parentElement.querySelector('#red-map-root');
    if (!root) return;

    if (root.__ctrl) {
        root.__ctrl.updateFromPython(data, setStateValue);
        return () => {
            queueMicrotask(() => {
                if (!root.isConnected && root.__ctrl) {
                    root.__ctrl.destroy();
                    root.__ctrl = null;
                }
            });
        };
    }

    // El catálogo pesado (coordenadas y datos por media hora, ~9 MB) se envía una sola vez por sesión.
    // Si el mapa se vuelve a crear sin él, se pide de nuevo a Python.
    if (!data || !data.coords_b64 || !data.hours_b64) {
        setStateValue('need_full', Date.now());
        return;
    }

    const routesCatalog = data.routes_catalog || [];
    const routeById = {};
    routesCatalog.forEach(r => { routeById[r.id] = r; });

    const zonesGeojson = data.zones_geojson || { type: 'FeatureCollection', features: [] };
    const zoneBboxByName = {};
    const zoneMetaByName = {};
    zonesGeojson.features.forEach(ft => {
        zoneBboxByName[ft.properties.zona] = ft.properties.bbox;
        zoneMetaByName[ft.properties.zona] = ft.properties;
    });

    const ctrl = {
        setStateValue,
        map: null,
        mapReady: false,
        popup: null,
        hoveredZoneId: null,
        playTimer: null,
        searchTimer: null,

        coords: decodeBase64ToFloat32(data.coords_b64),
        codigos: data.codigos,
        nombres: data.nombres,
        comunas: data.comunas,
        zonas: data.zonas,
        comunaIdx: data.comuna_idx,
        zonaIdx: data.zona_idx,
        tipoIdx: data.tipo_idx,
        recorridos: data.recorridos,
        recorridosTodos: data.recorridos_todos,
        esZp: data.es_zp || [],
        zpHorarios: data.zp_horarios || { Laboral: [], 'Sábado': [], Domingo: [] },
        zpMasks: data.zp_masks || { Laboral: [], 'Sábado': [], Domingo: [] },
        comunasByZona: data.comunas_by_zona,
        routesCatalog,
        routeById,
        zonesGeojson,
        zoneBboxByName,
        zoneMetaByName,
        zoneLiveStats: {},

        activeRouteShapes: data.active_route_shapes || {},
        activeRouteSupply: data.active_route_supply || null,
        selectedStopRouteFreqs: data.selected_stop_route_freqs || {},

        hourlyCache: {},
        stopCumCache: {},
        fleetCache: {},
        cumSubidasKey: '',
        cumSubidasArr: null,
        currentDay: data.tipo_dia,
        selectedStopIdx: data.initial_selected_stop_idx ?? null,
        lastStopStats: {},

        state: {
            slot: data.initial_slot ?? 14,
            tipo_dia: data.tipo_dia || 'Laboral',
            zona: data.initial_zona || 'Todas',
            comuna: data.initial_comuna || 'Todas',
            estados: data.initial_estados || [0, 1, 2, 3],
            tipo_paradero: data.initial_tipo || 'Todos',
            zona_paga: data.initial_zona_paga || 'Todos',
            min_demanda: Boolean(data.initial_min_demanda),
            busqueda: data.initial_busqueda || '',
            recorridos: Array.isArray(data.initial_recorridos) ? [...data.initial_recorridos] : [],
            modo: 'points',
            basemap: data.initial_basemap || 'light',
            filtersOpen: false,
            routeSearchOpen: false
        },

        isOverviewMode() {
            // Nivel 1 (solo zonas) cuando no hemos entrado a una zona/comuna ni hay recorrido/búsqueda/ZP filtrado
            return this.state.zona === 'Todas'
                && this.state.comuna === 'Todas'
                && this.state.recorridos.length === 0
                && this.state.busqueda.trim() === ''
                && this.state.zona_paga === 'Todos';
        },

        cacheDayData(d) {
            if (!d || !d.hours_b64) return;
            const dayArrs = d.hours_b64.map(b64 => decodeBase64ToUint16(b64));
            this.hourlyCache[d.tipo_dia] = dayArrs;
            if (d.fleet_day) this.fleetCache[d.tipo_dia] = d.fleet_day;

            // Precalcular acumulado del día por paradero (O(1) al hacer hover o clic)
            const nStops = this.codigos.length;
            const cumFlat = new Float32Array(48 * nStops);
            for (let s = 0; s < 48; s++) {
                const offset = s * nStops;
                if (s > 0) {
                    cumFlat.set(cumFlat.subarray((s - 1) * nStops, s * nStops), offset);
                }
                const arr = dayArrs[s];
                if (arr) {
                    for (let i = 0; i < arr.length; i += 5) {
                        cumFlat[offset + arr[i]] += arr[i + 1] / 10.0;
                    }
                }
            }
            this.stopCumCache[d.tipo_dia] = cumFlat;
            this.currentDay = d.tipo_dia;
        },

        getStopCum(sIdx, sl) {
            const flat = this.stopCumCache[this.state.tipo_dia];
            if (!flat) return 0;
            return flat[sl * this.codigos.length + sIdx] || 0;
        },

        computeCumulativeSubidas() {
            const key = JSON.stringify([
                this.state.tipo_dia,
                this.state.zona,
                this.state.comuna,
                this.state.estados,
                this.state.tipo_paradero,
                this.state.zona_paga,
                this.state.min_demanda,
                this.state.busqueda.trim().toLowerCase(),
                this.state.recorridos,
                Boolean(this.activeRouteSupply)
            ]);
            if (key === this.cumSubidasKey && this.cumSubidasArr) return this.cumSubidasArr;

            const dayArrs = this.hourlyCache[this.state.tipo_dia];
            const cum = new Float64Array(48);
            if (!dayArrs) return cum;

            const allowedEstados = new Set(this.state.estados);
            const routeFilterSet = this.state.recorridos.length > 0 ? new Set(this.state.recorridos) : null;
            const zonaFilterIdx = this.state.zona === 'Todas' ? -1 : this.zonas.indexOf(this.state.zona);
            const comFilterIdx = this.state.comuna === 'Todas' ? -1 : this.comunas.indexOf(this.state.comuna);
            const tipoFilter = this.state.tipo_paradero === 'Todos'
                ? -1
                : (this.state.tipo_paradero === 'Nodo Mayor / Intermodal' ? 1 : 0);
            const q = this.state.busqueda.trim().toLowerCase();
            const minDem = this.state.min_demanda ? 10 : 0;

            let running = 0;
            for (let s = 0; s < 48; s++) {
                const arr = dayArrs[s];
                if (arr) {
                    const routeMap = (routeFilterSet && this.activeRouteSupply && this.activeRouteSupply[String(s)])
                        ? this.activeRouteSupply[String(s)]
                        : null;
                    for (let i = 0; i < arr.length; i += 5) {
                        const sIdx = arr[i];
                        const sub = arr[i + 1] / 10.0;
                        const est = arr[i + 3];
                        if (!allowedEstados.has(est)) continue;
                        if (sub < minDem) continue;
                        if (zonaFilterIdx !== -1 && this.zonaIdx[sIdx] !== zonaFilterIdx) continue;
                        if (comFilterIdx !== -1 && this.comunaIdx[sIdx] !== comFilterIdx) continue;
                        if (tipoFilter !== -1 && this.tipoIdx[sIdx] !== tipoFilter) continue;
                        if (this.state.zona_paga === 'Solo ZP' && !this.esZp[sIdx]) continue;
                        if (this.state.zona_paga === 'Sin ZP' && this.esZp[sIdx]) continue;
                        if (routeFilterSet) {
                            if (routeMap) {
                                const rb = routeMap[String(sIdx)] ?? 0;
                                if (rb <= 0.03) continue;
                            } else {
                                const sRoutes = this.recorridosTodos[sIdx];
                                let ok = false;
                                for (let r = 0; r < sRoutes.length; r++) {
                                    if (routeFilterSet.has(sRoutes[r])) { ok = true; break; }
                                }
                                if (!ok) continue;
                            }
                        }
                        if (q) {
                            const hit = this.codigos[sIdx].toLowerCase().includes(q)
                                || this.nombres[sIdx].toLowerCase().includes(q)
                                || this.recorridos[sIdx].toLowerCase().includes(q);
                            if (!hit) continue;
                        }
                        running += sub;
                    }
                }
                cum[s] = running;
            }
            this.cumSubidasKey = key;
            this.cumSubidasArr = cum;
            return cum;
        },

        getFleetInStreet(sl) {
            const fd = this.fleetCache[this.state.tipo_dia];
            if (!fd) return null;
            if (this.state.recorridos.length > 0) {
                let tot = 0;
                this.state.recorridos.forEach(rid => {
                    const arr = fd.by_route && fd.by_route[rid];
                    if (arr && arr[sl] !== undefined) tot += arr[sl];
                });
                return tot;
            }
            if (this.state.comuna !== 'Todas') {
                const arr = fd.by_comuna && fd.by_comuna[this.state.comuna];
                return (arr && arr[sl] !== undefined) ? arr[sl] : 0;
            }
            if (this.state.zona !== 'Todas') {
                const arr = fd.by_zona && fd.by_zona[this.state.zona];
                return (arr && arr[sl] !== undefined) ? arr[sl] : 0;
            }
            return (fd.city && fd.city[sl] !== undefined) ? fd.city[sl] : 0;
        },

        updateFromPython(newData, newSetStateValue) {
            this.setStateValue = newSetStateValue;
            if (newData && newData.hours_b64 && !this.hourlyCache[newData.tipo_dia]) {
                this.cacheDayData(newData);
            }
            if (newData && newData.tipo_dia && !newData.hours_b64 && !this.hourlyCache[newData.tipo_dia]) {
                // Python cree que ya mandó este día pero aquí no está: pedirlo otra vez
                this.setStateValue('need_full', Date.now());
            }
            let needRender = false;
            if (newData && newData.active_route_shapes !== undefined) {
                this.activeRouteShapes = newData.active_route_shapes || {};
                this.renderRouteLines();
            }
            if (newData && newData.active_route_supply !== undefined) {
                this.activeRouteSupply = newData.active_route_supply;
                needRender = true;
            }
            if (newData && newData.selected_stop_route_freqs !== undefined) {
                this.selectedStopRouteFreqs = newData.selected_stop_route_freqs || {};
                if (this.selectedStopIdx !== null) this.renderStopInspector();
            }
            if (newData && newData.tipo_dia && newData.tipo_dia !== this.currentDay && this.hourlyCache[newData.tipo_dia]) {
                this.currentDay = newData.tipo_dia;
                this.state.tipo_dia = newData.tipo_dia;
                this.syncSeg('.rm-day-seg', this.state.tipo_dia);
                needRender = true;
            }
            if (needRender) {
                this.renderHour(false);
            }
        },

        syncToPython() {
            if (!this.setStateValue) return;
            this.setStateValue('map_state', {
                slot: this.state.slot,
                tipo_dia: this.state.tipo_dia,
                zona: this.state.zona,
                comuna: this.state.comuna,
                estados: [...this.state.estados].sort(),
                tipo_paradero: this.state.tipo_paradero,
                zona_paga: this.state.zona_paga,
                min_demanda: this.state.min_demanda,
                busqueda: this.state.busqueda,
                recorridos: [...this.state.recorridos],
                selected_stop_idx: this.selectedStopIdx,
                basemap: this.state.basemap
            });
        },

        syncSeg(selector, val) {
            root.querySelectorAll(selector).forEach(container => {
                container.querySelectorAll('.rm-seg-btn').forEach(btn => {
                    btn.classList.toggle('active', btn.dataset.val === val);
                });
            });
        },

        enterZone(zonaName) {
            this.state.zona = zonaName;
            this.state.comuna = 'Todas';
            this.closeStopInspector();
            root.querySelector('#rm-mz-select').value = zonaName;
            this.populateComunas();
            this.popup.remove();
            this.renderHour(false);
            const bbox = this.zoneBboxByName[zonaName];
            if (this.map && bbox) {
                this.map.fitBounds(bbox, {
                    padding: { top: 88, bottom: 105, left: 350, right: 65 },
                    maxZoom: 12.6,
                    duration: 750
                });
            }
            this.syncToPython();
        },

        exitToOverview() {
            this.state.zona = 'Todas';
            this.state.comuna = 'Todas';
            this.state.recorridos = [];
            this.state.busqueda = '';
            this.state.zona_paga = 'Todos';
            this.activeRouteShapes = {};
            this.activeRouteSupply = null;
            this.closeStopInspector();
            root.querySelector('#rm-mz-select').value = 'Todas';
            this.populateComunas();
            root.querySelector('#rm-search-input').value = '';
            this.syncSeg('#rm-zp-seg', 'Todos');
            this.renderActiveRoutesBar();
            this.renderRouteSearchResults();
            this.renderRouteLines();
            this.renderHour(false);
            if (this.map) {
                this.map.flyTo({ center: [-70.64, -33.46], zoom: 9.75, bearing: 0, pitch: 0, duration: 700 });
            }
            this.syncToPython();
        },

        updateFilterBadge() {
            let activeCount = 0;
            if (this.state.tipo_dia !== 'Laboral') activeCount++;
            if (this.state.zona !== 'Todas') activeCount++;
            if (this.state.comuna !== 'Todas') activeCount++;
            if (this.state.estados.length < 4) activeCount++;
            if (this.state.tipo_paradero !== 'Todos') activeCount++;
            if (this.state.zona_paga !== 'Todos') activeCount++;
            if (this.state.min_demanda) activeCount++;
            if (this.state.busqueda.trim() !== '') activeCount++;
            if (this.state.modo !== 'points') activeCount++;
            if (this.state.recorridos.length > 0) activeCount++;
            const badge = root.querySelector('#rm-fab-badge');
            badge.textContent = String(activeCount);
            badge.classList.toggle('show', activeCount > 0);
        },

        renderActiveRoutesBar() {
            const box = root.querySelector('#rm-active-routes');
            const active = this.state.recorridos;
            if (!active || active.length === 0) {
                box.classList.remove('show');
                box.innerHTML = '';
                return;
            }
            box.classList.add('show');
            const pillsHtml = active.map(rid => {
                const info = this.routeById[rid] || { id: rid, name: rid, color: '#E11D48' };
                return `<span class="rm-ar-pill" style="background:${info.color}" title="${info.name}">${rid}<button data-remove-route="${rid}" title="Quitar recorrido ${rid}">×</button></span>`;
            }).join('');
            box.innerHTML = `${pillsHtml}<button class="rm-ar-clear" id="rm-ar-clear-btn">Ver todos</button>`;
        },

        renderRouteSearchResults() {
            const box = root.querySelector('#rm-rs-results');
            const q = (root.querySelector('#rm-search-input').value || '').trim().toLowerCase();
            const activeSet = new Set(this.state.recorridos);
            // Sin texto: solo se listan los recorridos ya activos (para quitarlos rápido)
            if (!q && activeSet.size === 0) { box.innerHTML = ''; return; }

            let list = this.routesCatalog;
            if (q) {
                list = list.filter(r =>
                    r.id.toLowerCase().includes(q) || r.name.toLowerCase().includes(q)
                );
                list = [...list].sort((a, b) => {
                    const aStart = a.id.toLowerCase().startsWith(q) ? 0 : 1;
                    const bStart = b.id.toLowerCase().startsWith(q) ? 0 : 1;
                    return aStart - bStart;
                });
            } else {
                list = list.filter(r => activeSet.has(r.id));
            }

            const slice = list.slice(0, 30);
            if (slice.length === 0) {
                box.innerHTML = '<div style="font-size:0.72rem;opacity:0.65;padding:4px 2px;">Ningún recorrido coincide; se buscan solo paraderos.</div>';
                return;
            }
            const head = `<div class="rm-search-help" style="font-weight:700;opacity:0.8;">Recorridos (${list.length}${list.length > slice.length ? ', primeros ' + slice.length : ''})</div>`;
            box.innerHTML = head + slice.map(r => {
                const isSel = activeSet.has(r.id);
                return `
                    <button class="rm-rs-item ${isSel ? 'selected' : ''}" data-pick-route="${r.id}">
                        <span class="rm-rs-left">
                            <span class="rm-rs-code" style="background:${r.color}">${r.id}</span>
                            <span class="rm-rs-name">${r.name}</span>
                        </span>
                        <span class="rm-rs-check">${isSel ? '✓' : '+'}</span>
                    </button>
                `;
            }).join('');
        },

        toggleRoute(rid, isolateIfEmpty = false) {
            const idx = this.state.recorridos.indexOf(rid);
            if (idx >= 0) {
                this.state.recorridos.splice(idx, 1);
            } else {
                if (isolateIfEmpty && this.state.recorridos.length === 0) {
                    this.state.recorridos = [rid];
                } else {
                    this.state.recorridos.push(rid);
                }
            }
            this.activeRouteSupply = null;
            this.renderActiveRoutesBar();
            this.renderRouteSearchResults();
            this.renderStopInspector();
            this.renderRouteLines();
            this.renderHour(true);
            this.syncToPython();
        },

        setRoutes(newRoutes) {
            this.state.recorridos = [...newRoutes];
            this.activeRouteSupply = null;
            this.renderActiveRoutesBar();
            this.renderRouteSearchResults();
            this.renderStopInspector();
            this.renderRouteLines();
            this.renderHour(true);
            this.syncToPython();
        },

        renderRouteLines() {
            if (!this.map || !this.mapReady) return;
            const src = this.map.getSource('route-lines');
            if (!src) return;
            const feats = [];
            this.state.recorridos.forEach(rid => {
                const lines = this.activeRouteShapes[rid];
                if (!lines) return;
                const info = this.routeById[rid] || { color: '#E11D48' };
                lines.forEach(coords => {
                    feats.push({
                        type: 'Feature',
                        geometry: { type: 'LineString', coordinates: coords },
                        properties: { route_id: rid, color: info.color }
                    });
                });
            });
            src.setData({ type: 'FeatureCollection', features: feats });
        },

        renderSelectedStopRing() {
            if (!this.map || !this.mapReady) return;
            const src = this.map.getSource('selected-stop');
            if (!src) return;
            if (this.selectedStopIdx === null) {
                src.setData({ type: 'FeatureCollection', features: [] });
                return;
            }
            const lon = this.coords[this.selectedStopIdx * 2];
            const lat = this.coords[this.selectedStopIdx * 2 + 1];
            src.setData({
                type: 'FeatureCollection',
                features: [{ type: 'Feature', geometry: { type: 'Point', coordinates: [lon, lat] }, properties: {} }]
            });
        },

        openStopInspector(sIdx) {
            this.selectedStopIdx = sIdx;
            this.selectedStopRouteFreqs = {};
            this.renderSelectedStopRing();
            this.renderStopInspector();
            this.syncToPython();
        },

        closeStopInspector(sync = false) {
            if (this.selectedStopIdx === null) return;
            this.selectedStopIdx = null;
            this.selectedStopRouteFreqs = {};
            root.querySelector('#rm-stop-card').classList.remove('open');
            this.renderSelectedStopRing();
            if (sync) this.syncToPython();  // los gráficos vuelven al territorio
        },

        zpBadgeHtml(sIdx, noBottomMargin = false) {
            if (!this.esZp[sIdx]) return '';
            const day = this.state.tipo_dia;
            const h = Math.floor(this.state.slot / 2);
            const maskArr = this.zpMasks[day] || [];
            const horArr = this.zpHorarios[day] || [];
            const mask = maskArr[sIdx] || 0;
            const horario = horArr[sIdx] || '';
            const isActiveNow = Boolean((mask >> h) & 1);
            const mb = noBottomMargin ? 'margin-bottom:0;' : '';
            if (isActiveNow) {
                const txt = horario ? `Zona Paga activa · ${horario}` : 'Zona Paga activa';
                return `<span class="rm-zp-badge active" style="${mb}">${txt}</span>`;
            }
            const txt = horario ? `Zona Paga · inactiva (${horario})` : 'Zona Paga · sin servicio hoy';
            return `<span class="rm-zp-badge inactive" style="${mb}">${txt}</span>`;
        },

        renderStopInspector() {
            const card = root.querySelector('#rm-stop-card');
            if (this.selectedStopIdx === null) {
                card.classList.remove('open');
                return;
            }
            const sIdx = this.selectedStopIdx;
            const stats = this.lastStopStats[sIdx] || { sub: 0, bus: 0, nRoutes: 1, routeBus: null, est: 0 };
            const hasFilter = this.state.recorridos.length > 0;

            let dispBusTxt = fmtRoundRatio(stats.bus);
            let dispWaitTxt = stats.bus > 0
                ? `${fmtInt(Math.min(30.0 / (stats.bus / Math.max(stats.nRoutes, 1)), 180.0))} min`
                : 'Sin serv.';
            let busLbl = 'Buses';
            let waitLbl = 'Frec./ruta';

            const freqs = this.selectedStopRouteFreqs || {};
            if (hasFilter) {
                busLbl = this.state.recorridos.length === 1 ? `Buses ${this.state.recorridos[0]}` : 'Buses sel.';
                waitLbl = this.state.recorridos.length === 1 ? `Frec. ${this.state.recorridos[0]}` : 'Frec. sel.';
                const hasSupplyLoaded = Boolean(this.activeRouteSupply && this.activeRouteSupply[String(this.state.slot)]);
                if (hasSupplyLoaded) {
                    const rBus = stats.routeBus ?? 0;
                    if (rBus > 0.03) {
                        dispBusTxt = fmtRoundRatio(rBus);
                        dispWaitTxt = `${fmtInt(Math.min(30.0 / rBus, 180.0))} min`;
                    } else {
                        dispBusTxt = '0';
                        dispWaitTxt = 'Sin serv.';
                    }
                } else {
                    let rBusLocal = 0;
                    this.state.recorridos.forEach(rid => {
                        if (freqs[rid] && freqs[rid].buses) rBusLocal += freqs[rid].buses;
                    });
                    if (rBusLocal > 0.03) {
                        dispBusTxt = fmtRoundRatio(rBusLocal);
                        dispWaitTxt = `${fmtInt(Math.min(30.0 / rBusLocal, 180.0))} min`;
                    } else {
                        dispBusTxt = '…';
                        dispWaitTxt = '…';
                    }
                }
            }

            root.querySelector('#rm-sc-title').innerHTML =
                `${this.nombres[sIdx]} <span class="rm-sc-code">${this.codigos[sIdx]}</span>`;
            const tipo = this.tipoIdx[sIdx] === 1 ? 'Nodo Mayor / Intermodal' : 'Paradero Regular';
            root.querySelector('#rm-sc-meta').textContent =
                `${this.comunas[this.comunaIdx[sIdx]]} · Zona ${this.zonas[this.zonaIdx[sIdx]]} · ${tipo}`;
            root.querySelector('#rm-sc-badge-wrap').innerHTML =
                `<span class="rm-pop-badge" style="background:${ESTADO_COLORS[stats.est]};margin-bottom:0;">${ESTADO_LABELS[stats.est]}</span>${this.zpBadgeHtml(sIdx, true)}`;

            root.querySelector('#rm-sc-bus-lbl').textContent = busLbl;
            root.querySelector('#rm-sc-esp-lbl').textContent = waitLbl;
            root.querySelector('#rm-sc-sub-lbl').textContent = hasFilter ? 'Subidas paradero' : 'Subidas';
            root.querySelector('#rm-sc-sub').textContent = fmtInt(stats.sub);
            root.querySelector('#rm-sc-cum').textContent = fmtInt(this.getStopCum(sIdx, this.state.slot));
            root.querySelector('#rm-sc-bus').textContent = dispBusTxt;
            root.querySelector('#rm-sc-esp').textContent = dispWaitTxt;

            const stopRoutes = this.recorridosTodos[sIdx] || [];
            root.querySelector('#rm-sc-routes-lbl').textContent = `Recorridos (${stopRoutes.length})`;

            const activeSet = new Set(this.state.recorridos);
            root.querySelector('#rm-sc-show-all').style.display = hasFilter ? 'inline-block' : 'none';

            const pillsBox = root.querySelector('#rm-sc-pills');
            if (stopRoutes.length === 0) {
                pillsBox.innerHTML = '<span style="font-size:0.74rem;opacity:0.65;">Sin recorridos vigentes en GTFS.</span>';
            } else {
                pillsBox.innerHTML = stopRoutes.map(rid => {
                    const info = this.routeById[rid] || { id: rid, name: rid, color: '#E11D48' };
                    const isOn = !hasFilter || activeSet.has(rid);
                    const cls = isOn ? 'on' : 'off';
                    const style = isOn
                        ? `background:${info.color};border-color:${info.color};`
                        : `border-color:${info.color};`;
                    const mark = hasFilter && isOn ? '✓ ' : '';
                    return `<button class="rm-rpill ${cls}" style="${style}" data-stop-route="${rid}" title="${rid}: ${info.name}">${mark}${rid}</button>`;
                }).join('');
            }
            card.classList.add('open');
        },

        populateSelects() {
            const zSel = root.querySelector('#rm-mz-select');
            zSel.innerHTML = '<option value="Todas">Vista por zonas (Gran Santiago)</option>';
            this.zonas.forEach(z => {
                const opt = document.createElement('option');
                opt.value = z;
                opt.textContent = `Zona ${z}`;
                zSel.appendChild(opt);
            });
            zSel.value = this.state.zona;
            this.populateComunas();
        },

        populateComunas() {
            const comSel = root.querySelector('#rm-com-select');
            const list = this.state.zona === 'Todas'
                ? this.comunas
                : (this.comunasByZona[this.state.zona] || []);
            comSel.innerHTML = `<option value="Todas">Todas (${list.length} comunas)</option>`;
            list.forEach(c => {
                const opt = document.createElement('option');
                opt.value = c;
                opt.textContent = c;
                comSel.appendChild(opt);
            });
            if (!list.includes(this.state.comuna)) {
                this.state.comuna = 'Todas';
            }
            comSel.value = this.state.comuna;
        },

        ensureDataLayers() {
            if (!this.map) return;

            // Capa de polígonos de las 5 zonas de Santiago
            if (!this.map.getSource('zones')) {
                this.map.addSource('zones', {
                    type: 'geojson',
                    data: this.zonesGeojson
                });
            }
            if (!this.map.getLayer('zones-fill')) {
                this.map.addLayer({
                    id: 'zones-fill',
                    type: 'fill',
                    source: 'zones',
                    paint: {
                        'fill-color': ['coalesce', ['get', 'fill_color'], '#94A3B8'],
                        'fill-opacity': [
                            'case',
                            ['boolean', ['feature-state', 'hover'], false], 0.44,
                            0.22
                        ]
                    }
                });
            }
            if (!this.map.getLayer('zones-line')) {
                this.map.addLayer({
                    id: 'zones-line',
                    type: 'line',
                    source: 'zones',
                    paint: {
                        'line-color': [
                            'case',
                            ['boolean', ['feature-state', 'hover'], false], '#0F172A',
                            ['coalesce', ['get', 'fill_color'], '#475569']
                        ],
                        'line-width': [
                            'case',
                            ['boolean', ['feature-state', 'hover'], false], 3.2,
                            1.6
                        ],
                        'line-opacity': 0.85
                    }
                });
            }
            if (!this.map.getSource('zones-labels-src')) {
                this.map.addSource('zones-labels-src', {
                    type: 'geojson',
                    data: { type: 'FeatureCollection', features: [] }
                });
            }
            if (!this.map.getLayer('zones-labels')) {
                this.map.addLayer({
                    id: 'zones-labels',
                    type: 'symbol',
                    source: 'zones-labels-src',
                    layout: {
                        'text-field': ['get', 'label'],
                        'text-font': ['Noto Sans Bold'],
                        'text-size': 13,
                        'text-letter-spacing': 0.06,
                        'text-anchor': 'center',
                        'text-allow-overlap': true
                    },
                    paint: {
                        'text-color': '#0F172A',
                        'text-halo-color': 'rgba(255,255,255,0.92)',
                        'text-halo-width': 2.2
                    }
                });
            }

            // Capa de trazados de recorridos
            if (!this.map.getSource('route-lines')) {
                this.map.addSource('route-lines', {
                    type: 'geojson',
                    data: { type: 'FeatureCollection', features: [] }
                });
            }
            if (!this.map.getLayer('route-lines-casing')) {
                this.map.addLayer({
                    id: 'route-lines-casing',
                    type: 'line',
                    source: 'route-lines',
                    layout: { 'line-join': 'round', 'line-cap': 'round' },
                    paint: {
                        'line-color': 'rgba(255,255,255,0.88)',
                        'line-width': ['interpolate', ['linear'], ['zoom'], 10, 5.2, 14, 8.5],
                        'line-opacity': 0.9
                    }
                });
            }
            if (!this.map.getLayer('route-lines-main')) {
                this.map.addLayer({
                    id: 'route-lines-main',
                    type: 'line',
                    source: 'route-lines',
                    layout: { 'line-join': 'round', 'line-cap': 'round' },
                    paint: {
                        'line-color': ['get', 'color'],
                        'line-width': ['interpolate', ['linear'], ['zoom'], 10, 2.8, 14, 5.0],
                        'line-opacity': 0.92
                    }
                });
            }

            // Capa de paraderos (solo visible al entrar a una zona o filtrar)
            if (!this.map.getSource('stops')) {
                this.map.addSource('stops', {
                    type: 'geojson',
                    data: { type: 'FeatureCollection', features: [] }
                });
            }
            if (!this.map.getLayer('stops-heat')) {
                this.map.addLayer({
                    id: 'stops-heat',
                    type: 'heatmap',
                    source: 'stops',
                    layout: { visibility: 'none' },
                    paint: {
                        'heatmap-weight': ['interpolate', ['linear'], ['get', 'sub'], 0, 0, 80, 0.55, 400, 1],
                        'heatmap-intensity': ['interpolate', ['linear'], ['zoom'], 9, 0.9, 14, 1.8],
                        'heatmap-color': [
                            'interpolate', ['linear'], ['heatmap-density'],
                            0, 'rgba(56,189,248,0)',
                            0.18, 'rgba(56,189,248,0.45)',
                            0.42, 'rgba(16,185,129,0.68)',
                            0.68, 'rgba(245,158,11,0.82)',
                            0.88, 'rgba(225,29,72,0.92)',
                            1.0, 'rgba(136,19,55,0.98)'
                        ],
                        'heatmap-radius': ['interpolate', ['linear'], ['zoom'], 9, 10, 12, 20, 15, 34],
                        'heatmap-opacity': 0.85
                    }
                });
            }
            if (!this.map.getLayer('stops-halo')) {
                this.map.addLayer({
                    id: 'stops-halo',
                    type: 'circle',
                    source: 'stops',
                    filter: ['==', ['get', 'est'], 3],
                    layout: { visibility: 'none' },
                    paint: {
                        'circle-radius': ['interpolate', ['linear'], ['zoom'], 9, 9, 12, 16, 15, 24],
                        'circle-color': '#E11D48',
                        'circle-blur': 0.75,
                        'circle-opacity': 0.34
                    }
                });
            }
            if (!this.map.getLayer('stops-circles')) {
                this.map.addLayer({
                    id: 'stops-circles',
                    type: 'circle',
                    source: 'stops',
                    layout: {
                        visibility: 'none',
                        'circle-sort-key': ['get', 'sort']
                    },
                    paint: {
                        'circle-color': [
                            'match', ['get', 'est'],
                            3, '#E11D48',
                            2, '#F59E0B',
                            1, '#94A3B8',
                            '#2563EB'
                        ],
                        'circle-radius': [
                            'interpolate', ['linear'], ['zoom'],
                            9.5, [
                                'match', ['get', 'est'],
                                3, ['interpolate', ['linear'], ['get', 'sub'], 10, 4.8, 180, 8.2, 700, 11.5],
                                2, ['interpolate', ['linear'], ['get', 'sub'], 5, 3.6, 120, 6.2, 500, 8.5],
                                1, ['interpolate', ['linear'], ['get', 'sub'], 0, 2.5, 80, 4.5],
                                2.0
                            ],
                            13, [
                                'match', ['get', 'est'],
                                3, ['interpolate', ['linear'], ['get', 'sub'], 10, 7.5, 180, 12.0, 700, 17.0],
                                2, ['interpolate', ['linear'], ['get', 'sub'], 5, 5.8, 120, 9.2, 500, 12.5],
                                1, ['interpolate', ['linear'], ['get', 'sub'], 0, 4.2, 80, 7.0],
                                3.4
                            ]
                        ],
                        'circle-opacity': [
                            'match', ['get', 'est'],
                            3, 0.96,
                            2, 0.88,
                            1, 0.70,
                            0.45
                        ],
                        'circle-stroke-width': [
                            'match', ['get', 'est'],
                            3, 1.5,
                            2, 0.9,
                            0
                        ],
                        'circle-stroke-color': 'rgba(255,255,255,0.92)'
                    }
                });
            }
            if (!this.map.getSource('selected-stop')) {
                this.map.addSource('selected-stop', {
                    type: 'geojson',
                    data: { type: 'FeatureCollection', features: [] }
                });
            }
            if (!this.map.getLayer('selected-stop-ring')) {
                this.map.addLayer({
                    id: 'selected-stop-ring',
                    type: 'circle',
                    source: 'selected-stop',
                    paint: {
                        'circle-radius': 13,
                        'circle-color': 'rgba(15, 23, 42, 0.12)',
                        'circle-stroke-width': 3,
                        'circle-stroke-color': '#0F172A'
                    }
                });
            }
        },

        updateLayerVisibility() {
            if (!this.map || !this.mapReady) return;
            const overview = this.isOverviewMode();
            const showPts = (!overview && this.state.modo === 'points') ? 'visible' : 'none';
            const showHeat = (!overview && this.state.modo === 'heat') ? 'visible' : 'none';

            if (this.map.getLayer('zones-fill')) {
                this.map.setLayoutProperty('zones-fill', 'visibility', overview ? 'visible' : 'none');
            }
            if (this.map.getLayer('zones-labels')) {
                this.map.setLayoutProperty('zones-labels', 'visibility', overview ? 'visible' : 'none');
            }
            if (this.map.getLayer('zones-line')) {
                if (overview) {
                    this.map.setFilter('zones-line', null);
                    this.map.setLayoutProperty('zones-line', 'visibility', 'visible');
                } else if (this.state.zona !== 'Todas') {
                    this.map.setFilter('zones-line', ['==', ['get', 'zona'], this.state.zona]);
                    this.map.setLayoutProperty('zones-line', 'visibility', 'visible');
                } else {
                    this.map.setLayoutProperty('zones-line', 'visibility', 'none');
                }
            }
            if (this.map.getLayer('stops-circles')) this.map.setLayoutProperty('stops-circles', 'visibility', showPts);
            if (this.map.getLayer('stops-halo')) this.map.setLayoutProperty('stops-halo', 'visibility', showPts);
            if (this.map.getLayer('stops-heat')) this.map.setLayoutProperty('stops-heat', 'visibility', showHeat);
        },

        renderHour(shouldFitBounds = false) {
            const sl = this.state.slot;
            const h = Math.floor(sl / 2);
            const overview = this.isOverviewMode();

            root.querySelector('#rm-hour-label').textContent = slotToStart(sl);
            root.querySelector('#rm-hour-tag').textContent = hourTag(h);
            root.querySelector('#rm-hour-slider').value = String(sl);

            // Barra de retorno a vista general
            const zBar = root.querySelector('#rm-zone-bar');
            const zPill = root.querySelector('#rm-zone-pill');
            if (!overview) {
                zBar.classList.add('show');
                if (this.state.comuna !== 'Todas') zPill.textContent = this.state.comuna;
                else if (this.state.zona !== 'Todas') zPill.textContent = `Zona ${this.state.zona}`;
                else if (this.state.recorridos.length > 0) zPill.textContent = `Recorrido ${this.state.recorridos.join(', ')}`;
                else if (this.state.zona_paga !== 'Todos') zPill.textContent = this.state.zona_paga;
                else zPill.textContent = 'Vista detallada';
            } else {
                zBar.classList.remove('show');
            }

            const territory = overview
                ? 'Haz clic en una zona para ver paraderos'
                : (this.state.comuna !== 'Todas'
                    ? this.state.comuna
                    : (this.state.zona !== 'Todas' ? `Zona ${this.state.zona}` : 'Gran Santiago'));
            root.querySelector('#rm-brand-sub').textContent =
                `${this.state.tipo_dia} · ${slotToRange(sl)} · ${territory}`;

            this.updateFilterBadge();

            const dayArrs = this.hourlyCache[this.state.tipo_dia];
            if (!dayArrs || !dayArrs[sl]) return;
            const arr = dayArrs[sl];

            const allowedEstados = new Set(this.state.estados);
            const routeFilterSet = this.state.recorridos.length > 0 ? new Set(this.state.recorridos) : null;
            const zonaFilterIdx = this.state.zona === 'Todas' ? -1 : this.zonas.indexOf(this.state.zona);
            const comFilterIdx = this.state.comuna === 'Todas' ? -1 : this.comunas.indexOf(this.state.comuna);
            const tipoFilter = this.state.tipo_paradero === 'Todos'
                ? -1
                : (this.state.tipo_paradero === 'Nodo Mayor / Intermodal' ? 1 : 0);
            const q = this.state.busqueda.trim().toLowerCase();
            const minDem = this.state.min_demanda ? 10 : 0;

            const features = [];
            const statsMap = {};
            const routeHourMap = (routeFilterSet && this.activeRouteSupply && this.activeRouteSupply[String(sl)])
                ? this.activeRouteSupply[String(sl)]
                : null;

            // Acumuladores por zona para colorear y dar tooltip vivo a las 5 zonas en Nivel 1
            const zAgg = {};
            this.zonas.forEach(z => {
                zAgg[z] = { sub: 0, bus: 0, nStops: 0, nCrit: 0, nPres: 0, nSobre: 0 };
            });

            let sumSub = 0;
            let sumBus = 0;
            let sumRouteBus = 0;
            let sumBusPerRoute = 0;
            let countCrit = 0;
            let activeStopsCount = 0;
            let minLon = 999, maxLon = -999, minLat = 999, maxLat = -999;

            for (let i = 0; i < arr.length; i += 5) {
                const sIdx = arr[i];
                const sub = arr[i + 1] / 10.0;
                const bus = arr[i + 2] / 100.0;
                const est = arr[i + 3];
                const nRoutes = Math.max(arr[i + 4], 1);
                const rBus = routeHourMap ? (routeHourMap[String(sIdx)] ?? 0) : null;
                statsMap[sIdx] = { sub, bus, nRoutes, routeBus: rBus, est };

                const zName = this.zonas[this.zonaIdx[sIdx]];
                if (zAgg[zName]) {
                    zAgg[zName].sub += sub;
                    zAgg[zName].bus += bus;
                    zAgg[zName].nStops += 1;
                    if (est === 3) zAgg[zName].nCrit += 1;
                    else if (est === 2) zAgg[zName].nPres += 1;
                    else if (est === 0) zAgg[zName].nSobre += 1;
                }

                if (!allowedEstados.has(est)) continue;
                if (sub < minDem) continue;
                if (zonaFilterIdx !== -1 && this.zonaIdx[sIdx] !== zonaFilterIdx) continue;
                if (comFilterIdx !== -1 && this.comunaIdx[sIdx] !== comFilterIdx) continue;
                if (tipoFilter !== -1 && this.tipoIdx[sIdx] !== tipoFilter) continue;
                if (this.state.zona_paga === 'Solo ZP' && !this.esZp[sIdx]) continue;
                if (this.state.zona_paga === 'Sin ZP' && this.esZp[sIdx]) continue;

                if (routeFilterSet) {
                    if (routeHourMap) {
                        if (!rBus || rBus <= 0.03) continue;
                    } else {
                        const sRoutes = this.recorridosTodos[sIdx];
                        let matchRoute = false;
                        for (let r = 0; r < sRoutes.length; r++) {
                            if (routeFilterSet.has(sRoutes[r])) {
                                matchRoute = true;
                                break;
                            }
                        }
                        if (!matchRoute) continue;
                    }
                }

                if (q) {
                    const hit = this.codigos[sIdx].toLowerCase().includes(q)
                        || this.nombres[sIdx].toLowerCase().includes(q)
                        || this.recorridos[sIdx].toLowerCase().includes(q);
                    if (!hit) continue;
                }

                sumSub += sub;
                sumBus += bus;
                sumBusPerRoute += (bus / nRoutes);
                if (rBus !== null) sumRouteBus += rBus;
                if (est === 3) countCrit++;
                activeStopsCount++;

                // En Nivel 1 no construimos 11.900 puntos GeoJSON (mantiene la vista ultra limpia y veloz)
                if (!overview) {
                    const lon = this.coords[sIdx * 2];
                    const lat = this.coords[sIdx * 2 + 1];
                    if (lon < minLon) minLon = lon;
                    if (lon > maxLon) maxLon = lon;
                    if (lat < minLat) minLat = lat;
                    if (lat > maxLat) maxLat = lat;

                    features.push({
                        type: 'Feature',
                        geometry: { type: 'Point', coordinates: [lon, lat] },
                        properties: {
                            sIdx,
                            sub,
                            bus,
                            nRoutes,
                            rBus: rBus !== null ? rBus : -1,
                            est,
                            sort: est * 100000 + sub
                        }
                    });
                }
            }

            this.lastStopStats = statsMap;
            this.zoneLiveStats = zAgg;
            if (this.selectedStopIdx !== null) {
                this.renderStopInspector();
            }

            // Actualizar colores y etiquetas de las 5 zonas en tiempo real
            const updatedZoneFeats = this.zonesGeojson.features.map(ft => {
                const zn = ft.properties.zona;
                const st = zAgg[zn] || { sub: 0, bus: 0, nStops: 1, nCrit: 0, nPres: 0, nSobre: 0 };
                const cargaZ = st.bus > 0 ? st.sub / st.bus : 0;
                const diag = zoneDiagnosis(cargaZ);
                return {
                    ...ft,
                    properties: {
                        ...ft.properties,
                        fill_color: diag.color,
                        diag_label: diag.label
                    }
                };
            });

            const labelFeats = updatedZoneFeats.map(ft => {
                const p = ft.properties;
                return {
                    type: 'Feature',
                    geometry: { type: 'Point', coordinates: [p.label_lon, p.label_lat] },
                    properties: {
                        label: `${p.zona.toUpperCase()}\n${p.diag_label}`
                    }
                };
            });

            // Actualizar KPIs flotantes superiores (con flota física simultánea y acumulado del día)
            const fleetVal = this.getFleetInStreet(sl);
            const cumArr = this.computeCumulativeSubidas();
            root.querySelector('#rm-kpi-sub-lbl').textContent = this.state.recorridos.length > 0 ? 'Subidas paradero' : 'Subidas';
            root.querySelector('#rm-kpi-sub').textContent = fmtInt(sumSub);
            root.querySelector('#rm-kpi-cum').textContent = fmtInt(cumArr[sl] || 0);
            if (routeFilterSet && routeHourMap && activeStopsCount > 0) {
                const avgRBus = sumRouteBus / activeStopsCount;
                const avgFreq = avgRBus > 0 ? Math.min(30.0 / avgRBus, 180.0) : 180.0;
                root.querySelector('#rm-kpi-bus-lbl').textContent =
                    this.state.recorridos.length === 1 ? `Buses ${this.state.recorridos[0]}` : 'Buses ruta';
                root.querySelector('#rm-kpi-bus').textContent = fleetVal !== null ? fmtRoundRatio(fleetVal) : fmtInt(sumRouteBus);
                root.querySelector('#rm-kpi-frec-lbl').textContent = 'Frec. ruta';
                root.querySelector('#rm-kpi-frec').textContent = `${fmtInt(avgFreq)} min`;
            } else {
                const avgBusPerRoute = activeStopsCount > 0 ? (sumBusPerRoute / activeStopsCount) : 0;
                const avgFreqAll = avgBusPerRoute > 0 ? Math.min(30.0 / avgBusPerRoute, 180.0) : 0;
                root.querySelector('#rm-kpi-bus-lbl').textContent = 'Buses en calle';
                root.querySelector('#rm-kpi-bus').textContent = fleetVal !== null ? fmtInt(fleetVal) : fmtInt(sumBus);
                root.querySelector('#rm-kpi-frec-lbl').textContent = 'Frec. prom.';
                root.querySelector('#rm-kpi-frec').textContent = avgFreqAll > 0 ? `${fmtInt(avgFreqAll)} min` : '—';
            }

            if (this.map && this.mapReady) {
                const zSrc = this.map.getSource('zones');
                if (zSrc) zSrc.setData({ type: 'FeatureCollection', features: updatedZoneFeats });
                const lSrc = this.map.getSource('zones-labels-src');
                if (lSrc) lSrc.setData({ type: 'FeatureCollection', features: labelFeats });
                const sSrc = this.map.getSource('stops');
                if (sSrc) sSrc.setData({ type: 'FeatureCollection', features });

                this.updateLayerVisibility();

                if (shouldFitBounds) {
                    if (overview) {
                        this.map.flyTo({ center: [-70.64, -33.46], zoom: 9.75, duration: 700 });
                    } else if (features.length > 0 && minLon < 999) {
                        if (Math.abs(maxLon - minLon) < 0.002 && Math.abs(maxLat - minLat) < 0.002) {
                            this.map.flyTo({ center: [minLon, minLat], zoom: 14.5, duration: 750 });
                        } else {
                            this.map.fitBounds(
                                [[minLon, minLat], [maxLon, maxLat]],
                                { padding: { top: 90, bottom: 110, left: 350, right: 80 }, maxZoom: 14.0, duration: 750 }
                            );
                        }
                    }
                }
            }
        },

        togglePlay() {
            const btnIcon = root.querySelector('#rm-play-icon');
            if (this.playTimer) {
                clearInterval(this.playTimer);
                this.playTimer = null;
                btnIcon.innerHTML = '<path d="M8 5v14l11-7z"/>';
                this.syncToPython();
            } else {
                btnIcon.innerHTML = '<rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/>';
                this.playTimer = setInterval(() => {
                    this.state.slot = (this.state.slot + 1) % 48;
                    this.renderHour(false);
                    // Con el panel de gráficos abierto, cada paso también actualiza tarjetas y gráficos
                    if (document.body.classList.contains('rm-panel-open')) this.syncToPython();
                }, 1600);
            }
        },

        setMapMode(mode) {
            this.state.modo = mode;
            this.syncSeg('#rm-mode-seg', mode);
            this.updateFilterBadge();
            this.updateLayerVisibility();
        },

        setBasemap(key) {
            if (this.state.basemap === key) return;
            this.state.basemap = key;
            this.syncSeg('#rm-style-seg', key);
            root.classList.toggle('rm-dark', key === 'dark');
            // El modo oscuro también cambia la página de Streamlit (panel de gráficos)
            document.body.classList.toggle('rm-page-dark', key === 'dark');
            this.syncToPython();
            if (!this.map) return;
            this.mapReady = false;
            // diff:false fuerza una carga completa del estilo nuevo. Con el diff por defecto MapLibre
            // borra nuestras capas (zonas, paraderos, recorridos) y no siempre emite 'style.load',
            // así que se reponen en el primer 'styledata' con el estilo ya cargado.
            const restore = () => {
                if (this.mapReady || !this.map) return;
                try {
                    this.ensureDataLayers();
                } catch (err) {
                    console.warn('Reponiendo capas tras cambiar mapa base:', err);
                    return; // se reintenta en el siguiente evento
                }
                this.mapReady = true;
                this.updateLayerVisibility();
                this.renderRouteLines();
                this.renderSelectedStopRing();
                this.renderHour(false);
            };
            this.map.once('style.load', restore);
            this.map.once('idle', restore);
            this.map.setStyle(makeStyle(key), { diff: false });
        },

        bindUI() {
            const slider = root.querySelector('#rm-hour-slider');
            slider.addEventListener('input', (e) => {
                if (this.playTimer) this.togglePlay();
                this.state.slot = parseInt(e.target.value, 10);
                this.renderHour(false);
            });
            slider.addEventListener('change', () => {
                this.syncToPython();
            });

            root.querySelector('#rm-play-btn').addEventListener('click', () => this.togglePlay());
            root.querySelector('#rm-back-btn').addEventListener('click', () => this.exitToOverview());

            // Lista de recorridos del buscador único (panel "Buscar y filtrar")
            root.querySelector('#rm-rs-results').addEventListener('click', (e) => {
                const btn = e.target.closest('[data-pick-route]');
                if (!btn) return;
                // Al fijar un recorrido se limpia el texto: el mapa pasa a mostrar su trazado y paraderos
                const inp = root.querySelector('#rm-search-input');
                if (inp.value) {
                    inp.value = '';
                    this.state.busqueda = '';
                }
                this.toggleRoute(btn.dataset.pickRoute, false);
                this.renderRouteSearchResults();
            });

            root.querySelector('#rm-active-routes').addEventListener('click', (e) => {
                const rmBtn = e.target.closest('[data-remove-route]');
                if (rmBtn) {
                    this.toggleRoute(rmBtn.dataset.removeRoute, false);
                    return;
                }
                if (e.target.closest('#rm-ar-clear-btn')) {
                    this.setRoutes([]);
                }
            });

            // Inspector de paradero
            root.querySelector('#rm-sc-close').addEventListener('click', () => this.closeStopInspector(true));
            root.querySelector('#rm-sc-only-stop').addEventListener('click', () => {
                if (this.selectedStopIdx === null) return;
                const stopRoutes = this.recorridosTodos[this.selectedStopIdx] || [];
                if (stopRoutes.length > 0) this.setRoutes(stopRoutes);
            });
            root.querySelector('#rm-sc-show-all').addEventListener('click', () => this.setRoutes([]));
            root.querySelector('#rm-sc-pills').addEventListener('click', (e) => {
                const pill = e.target.closest('[data-stop-route]');
                if (!pill) return;
                this.toggleRoute(pill.dataset.stopRoute, true);
            });

            // Cuadradito de filtros
            const fab = root.querySelector('#rm-filter-fab');
            const panel = root.querySelector('#rm-filter-panel');
            const setOpen = (open) => {
                this.state.filtersOpen = open;
                fab.classList.toggle('open', open);
                panel.classList.toggle('open', open);
            };
            fab.addEventListener('click', () => setOpen(!this.state.filtersOpen));
            root.querySelector('#rm-fp-close').addEventListener('click', () => setOpen(false));

            root.querySelector('#rm-home-btn').addEventListener('click', () => {
                if (!this.isOverviewMode()) {
                    this.exitToOverview();
                } else if (this.map) {
                    this.map.flyTo({ center: [-70.64, -33.46], zoom: 9.75, bearing: 0, pitch: 0, duration: 650 });
                }
            });

            // Panel flotante de gráficos: vive en la página de Streamlit (.st-key-panel_analisis)
            // y se muestra con una clase en <body>, que sobrevive a cada recarga de Streamlit.
            const hint = root.querySelector('#rm-scroll-hint');
            const syncHint = () => {
                const open = document.body.classList.contains('rm-panel-open');
                root.querySelector('#rm-hint-lbl').textContent = open ? 'Ocultar gráficos' : 'Ver gráficos';
            };
            const setPanel = (open) => {
                const w0 = root.getBoundingClientRect().width;
                document.body.classList.toggle('rm-panel-open', open);
                syncHint();
                // En la vista general, recentrar Santiago solo si el mapa cambió de ancho
                // (en celular el panel cubre la pantalla y el mapa no se toca)
                setTimeout(() => {
                    const changed = Math.abs(root.getBoundingClientRect().width - w0) > 40;
                    if (changed && this.map && this.isOverviewMode()) {
                        this.map.fitBounds([[-70.93, -33.68], [-70.45, -33.27]], { padding: 50, duration: 450 });
                    }
                }, 300);
            };
            hint.addEventListener('click', () => setPanel(!document.body.classList.contains('rm-panel-open')));
            syncHint();
            if (!window.__rmPanelBound) {
                window.__rmPanelBound = true;
                document.addEventListener('click', (e) => {
                    if (e.target.closest && e.target.closest('.rm-panel-close')) {
                        document.body.classList.remove('rm-panel-open');
                        const h = document.getElementById('rm-hint-lbl');
                        if (h) h.textContent = 'Ver gráficos';
                    }
                });
                document.addEventListener('keydown', (e) => {
                    if (e.key === 'Escape' && document.body.classList.contains('rm-panel-open')) {
                        document.body.classList.remove('rm-panel-open');
                        const h = document.getElementById('rm-hint-lbl');
                        if (h) h.textContent = 'Ver gráficos';
                    }
                });
            }

            root.querySelectorAll('.rm-day-seg').forEach(seg => seg.addEventListener('click', (e) => {
                const btn = e.target.closest('.rm-seg-btn');
                if (!btn) return;
                const val = btn.dataset.val;
                if (val === this.state.tipo_dia) return;
                this.state.tipo_dia = val;
                this.syncSeg('.rm-day-seg', val);
                if (this.hourlyCache[val]) this.renderHour(false);
                this.syncToPython();
            }));

            root.querySelector('#rm-mode-seg').addEventListener('click', (e) => {
                const btn = e.target.closest('.rm-seg-btn');
                if (!btn) return;
                this.setMapMode(btn.dataset.val);
            });

            root.querySelector('#rm-style-seg').addEventListener('click', (e) => {
                const btn = e.target.closest('.rm-seg-btn');
                if (!btn) return;
                this.setBasemap(btn.dataset.val);
            });

            root.querySelector('#rm-mz-select').addEventListener('change', (e) => {
                const val = e.target.value;
                if (val === 'Todas') {
                    this.state.zona = 'Todas';
                    this.state.comuna = 'Todas';
                    this.populateComunas();
                    this.renderHour(true);
                    this.syncToPython();
                } else {
                    this.enterZone(val);
                }
            });

            root.querySelector('#rm-com-select').addEventListener('change', (e) => {
                this.state.comuna = e.target.value;
                this.renderHour(true);
                this.syncToPython();
            });

            root.querySelector('#rm-state-chips').addEventListener('click', (e) => {
                const chip = e.target.closest('.rm-chip');
                if (!chip) return;
                const code = parseInt(chip.dataset.code, 10);
                const idx = this.state.estados.indexOf(code);
                if (idx >= 0) {
                    if (this.state.estados.length === 1) return;
                    this.state.estados.splice(idx, 1);
                    chip.classList.remove('active');
                } else {
                    this.state.estados.push(code);
                    chip.classList.add('active');
                }
                this.renderHour(false);
                this.syncToPython();
            });

            root.querySelector('#rm-tipo-seg').addEventListener('click', (e) => {
                const btn = e.target.closest('.rm-seg-btn');
                if (!btn) return;
                this.state.tipo_paradero = btn.dataset.val;
                this.syncSeg('#rm-tipo-seg', btn.dataset.val);
                this.renderHour(false);
                this.syncToPython();
            });

            root.querySelector('#rm-zp-seg').addEventListener('click', (e) => {
                const btn = e.target.closest('.rm-seg-btn');
                if (!btn) return;
                this.state.zona_paga = btn.dataset.val;
                this.syncSeg('#rm-zp-seg', btn.dataset.val);
                this.renderHour(false);
                this.syncToPython();
            });

            root.querySelector('#rm-min-dem-chk').addEventListener('change', (e) => {
                this.state.min_demanda = e.target.checked;
                this.renderHour(false);
                this.syncToPython();
            });

            root.querySelector('#rm-search-input').addEventListener('input', (e) => {
                this.state.busqueda = e.target.value;
                this.renderRouteSearchResults();
                this.renderHour(false);
                clearTimeout(this.searchTimer);
                this.searchTimer = setTimeout(() => {
                    this.renderHour(true);
                    this.syncToPython();
                }, 420);
            });

            root.querySelector('#rm-reset-btn').addEventListener('click', () => {
                if (this.playTimer) this.togglePlay();
                this.state.tipo_dia = 'Laboral';
                this.state.zona = 'Todas';
                this.state.comuna = 'Todas';
                this.state.estados = [0, 1, 2, 3];
                this.state.tipo_paradero = 'Todos';
                this.state.zona_paga = 'Todos';
                this.state.min_demanda = false;
                this.state.busqueda = '';
                this.state.recorridos = [];
                this.activeRouteShapes = {};
                this.activeRouteSupply = null;
                this.closeStopInspector();
                this.setMapMode('points');
                this.syncSeg('.rm-day-seg', 'Laboral');
                this.syncSeg('#rm-tipo-seg', 'Todos');
                this.syncSeg('#rm-zp-seg', 'Todos');
                root.querySelector('#rm-mz-select').value = 'Todas';
                this.populateComunas();
                root.querySelectorAll('#rm-state-chips .rm-chip').forEach(c => c.classList.add('active'));
                root.querySelector('#rm-min-dem-chk').checked = false;
                root.querySelector('#rm-search-input').value = '';
                this.renderActiveRoutesBar();
                this.renderRouteSearchResults();
                this.renderRouteLines();
                this.renderHour(true);
                this.syncToPython();
            });
        },

        async initMap() {
            const maplibregl = await loadMapLibre();
            const canvas = root.querySelector('#red-map-canvas');

            this.physicalCtrl = false;
            this._onKeyDown = (e) => {
                if (e.key === 'Control') {
                    this.physicalCtrl = true;
                    if (this.map && this.map.scrollZoom) this.map.scrollZoom.disable();
                }
            };
            this._onKeyUp = (e) => {
                if (e.key === 'Control') {
                    this.physicalCtrl = false;
                    if (this.map && this.map.scrollZoom) this.map.scrollZoom.enable();
                }
            };
            this._onBlur = () => {
                this.physicalCtrl = false;
                if (this.map && this.map.scrollZoom) this.map.scrollZoom.enable();
            };
            window.addEventListener('keydown', this._onKeyDown, true);
            window.addEventListener('keyup', this._onKeyUp, true);
            window.addEventListener('blur', this._onBlur);

            this._onWheelCapture = (e) => {
                if (this.physicalCtrl || (e.ctrlKey && (Math.abs(e.deltaY) >= 40 || e.deltaMode !== 0))) {
                    e.stopPropagation();
                    e.stopImmediatePropagation();
                }
            };
            root.addEventListener('wheel', this._onWheelCapture, { capture: true, passive: true });

            this.map = new maplibregl.Map({
                container: canvas,
                style: makeStyle(this.state.basemap),
                center: [-70.64, -33.46],
                zoom: 9.75,
                minZoom: 8.5,
                maxZoom: 17.5,
                attributionControl: false
            });
            if (this.map.scrollZoom && this.map.scrollZoom.setWheelZoomRate) {
                this.map.scrollZoom.setWheelZoomRate(1 / 240);
            }
            this.map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'bottom-left');
            this.map.addControl(new maplibregl.AttributionControl({ compact: true }), 'top-left');

            this._resizeObserver = new ResizeObserver(() => {
                if (this.map) this.map.resize();
            });
            this._resizeObserver.observe(root);
            this._onResize = () => { if (this.map) this.map.resize(); };
            window.addEventListener('resize', this._onResize);
            if (window.visualViewport) {
                window.visualViewport.addEventListener('resize', this._onResize);
            }

            const bl = root.querySelector('.maplibregl-ctrl-bottom-left');
            if (bl) {
                bl.style.bottom = '62px';
                bl.style.left = '8px';
            }
            const tl = root.querySelector('.maplibregl-ctrl-top-left');
            if (tl) tl.style.display = 'none';

            this.popup = new maplibregl.Popup({
                closeButton: false,
                closeOnClick: false,
                offset: 12,
                maxWidth: '295px'
            });

            this.map.on('load', () => {
                this.mapReady = true;
                this.ensureDataLayers();
                this.renderActiveRoutesBar();
                this.renderRouteLines();
                this.renderHour(false);
            });

            // Hover + sombra en las 5 Zonas (Nivel 1)
            this.map.on('mousemove', 'zones-fill', (e) => {
                if (!this.isOverviewMode()) return;
                const feat = e.features && e.features[0];
                if (!feat) return;
                this.map.getCanvas().style.cursor = 'pointer';

                if (this.hoveredZoneId !== null && this.hoveredZoneId !== feat.id) {
                    this.map.setFeatureState({ source: 'zones', id: this.hoveredZoneId }, { hover: false });
                }
                this.hoveredZoneId = feat.id;
                this.map.setFeatureState({ source: 'zones', id: feat.id }, { hover: true });

                const zn = feat.properties.zona;
                const meta = this.zoneMetaByName[zn] || { n_comunas: 0, n_paraderos: 0 };
                const st = this.zoneLiveStats[zn] || { sub: 0, bus: 0, nStops: 1, nCrit: 0, nPres: 0, nSobre: 0 };
                const cargaZ = st.bus > 0 ? st.sub / st.bus : 0;
                const diag = zoneDiagnosis(cargaZ);
                const pctPres = Math.round(((st.nCrit + st.nPres) / Math.max(st.nStops, 1)) * 100);
                const pctSobre = Math.round((st.nSobre / Math.max(st.nStops, 1)) * 100);

                const fd = this.fleetCache[this.state.tipo_dia];
                const zFleet = (fd && fd.by_zona && fd.by_zona[zn]) ? fd.by_zona[zn][this.state.slot] : null;
                const fleetCell = zFleet !== null ? fmtInt(zFleet) : '—';

                const html = `
                    <div class="rm-pop-head">
                        <span class="rm-pop-title">Zona ${zn}</span>
                        <span class="rm-pop-code">${meta.n_comunas} comunas</span>
                    </div>
                    <div class="rm-pop-meta">${fmtInt(st.nStops)} paraderos activos · ~${fleetCell} buses en calle</div>
                    <span class="rm-pop-badge" style="background:${diag.color}">${diag.label}</span>
                    <div class="rm-pop-grid">
                        <div><div class="rm-pop-k">Subidas</div><div class="rm-pop-v">${fmtInt(st.sub)}</div></div>
                        <div><div class="rm-pop-k">Subidas por bus</div><div class="rm-pop-v">${cargaZ.toFixed(2).replace('.', ',')}</div></div>
                        <div><div class="rm-pop-k">Paraderos faltan/presión</div><div class="rm-pop-v">${pctPres}%</div></div>
                        <div><div class="rm-pop-k">Paraderos sobran</div><div class="rm-pop-v">${pctSobre}%</div></div>
                    </div>
                    <div class="rm-pop-cta">Clic para entrar a Zona ${zn} →</div>
                `;
                this.popup.setLngLat(e.lngLat).setHTML(html).addTo(this.map);
            });

            this.map.on('mouseleave', 'zones-fill', () => {
                if (this.hoveredZoneId !== null) {
                    this.map.setFeatureState({ source: 'zones', id: this.hoveredZoneId }, { hover: false });
                    this.hoveredZoneId = null;
                }
                this.map.getCanvas().style.cursor = '';
                this.popup.remove();
            });

            this.map.on('click', 'zones-fill', (e) => {
                if (!this.isOverviewMode()) return;
                const feat = e.features && e.features[0];
                if (!feat) return;
                if (this.hoveredZoneId !== null) {
                    this.map.setFeatureState({ source: 'zones', id: this.hoveredZoneId }, { hover: false });
                    this.hoveredZoneId = null;
                }
                this.enterZone(feat.properties.zona);
            });

            // Hover + clic en paraderos individuales (Nivel 2)
            this.map.on('mouseenter', 'stops-circles', () => {
                this.map.getCanvas().style.cursor = 'pointer';
            });
            this.map.on('mouseleave', 'stops-circles', () => {
                this.map.getCanvas().style.cursor = '';
                this.popup.remove();
            });
            this.map.on('mousemove', 'stops-circles', (e) => {
                const feat = e.features && e.features[0];
                if (!feat) return;
                const { sIdx, sub, bus, nRoutes, rBus, est } = feat.properties;
                const nombre = this.nombres[sIdx];
                const codigo = this.codigos[sIdx];
                const comuna = this.comunas[this.comunaIdx[sIdx]];
                const zn = this.zonas[this.zonaIdx[sIdx]];
                const tipo = this.tipoIdx[sIdx] === 1 ? 'Nodo Mayor / Intermodal' : 'Paradero Regular';
                const allR = this.recorridosTodos[sIdx] || [];
                const rec = allR.length > 0 ? allR.slice(0, 7).join(', ') + (allR.length > 7 ? ` (+${allR.length - 7})` : '') : 'Sin recorridos';

                const isRouteFiltered = this.state.recorridos.length > 0 && rBus > 0;
                const busTitle = isRouteFiltered
                    ? (this.state.recorridos.length === 1 ? `Buses ${this.state.recorridos[0]}` : 'Buses ruta')
                    : `Buses (${nRoutes} rut.)`;
                const busVal = isRouteFiltered ? rBus : bus;
                const waitTitle = isRouteFiltered
                    ? (this.state.recorridos.length === 1 ? `Frec. ${this.state.recorridos[0]}` : 'Frec. sel.')
                    : 'Frec. / ruta';
                const waitVal = isRouteFiltered
                    ? Math.min(30.0 / rBus, 180.0)
                    : (bus > 0 ? Math.min(30.0 / (bus / Math.max(nRoutes, 1)), 180.0) : 180.0);

                const stopCumVal = this.getStopCum(sIdx, this.state.slot);
                const html = `
                    <div class="rm-pop-head">
                        <span class="rm-pop-title">${nombre}</span>
                        <span class="rm-pop-code">${codigo}</span>
                    </div>
                    <div class="rm-pop-meta">${comuna} · Zona ${zn} · ${tipo}</div>
                    <div><span class="rm-pop-badge" style="background:${ESTADO_COLORS[est]}">${ESTADO_LABELS[est]}</span>${this.zpBadgeHtml(sIdx, false)}</div>
                    <div class="rm-pop-grid">
                        <div><div class="rm-pop-k">Subidas</div><div class="rm-pop-v">${fmtInt(sub)}</div></div>
                        <div><div class="rm-pop-k">Acum. día</div><div class="rm-pop-v">${fmtInt(stopCumVal)}</div></div>
                        <div><div class="rm-pop-k">${busTitle}</div><div class="rm-pop-v">${fmtRoundRatio(busVal)}</div></div>
                        <div><div class="rm-pop-k">${waitTitle}</div><div class="rm-pop-v">${fmtInt(waitVal)} min</div></div>
                    </div>
                    <div class="rm-pop-routes"><strong>Recorridos (${allR.length}):</strong> ${rec}</div>
                    <div class="rm-pop-cta">Clic en el paradero para filtrar sus recorridos →</div>
                `;
                this.popup.setLngLat(feat.geometry.coordinates).setHTML(html).addTo(this.map);
            });

            this.map.on('click', 'stops-circles', (e) => {
                const feat = e.features && e.features[0];
                if (!feat) return;
                this.popup.remove();
                this.openStopInspector(feat.properties.sIdx);
            });

            this.map.on('click', (e) => {
                if (this.isOverviewMode()) return;
                const hits = this.map.queryRenderedFeatures(e.point, { layers: ['stops-circles'] });
                if (!hits || hits.length === 0) {
                    this.closeStopInspector(true);
                }
            });
        },

        destroy() {
            if (this.playTimer) clearInterval(this.playTimer);
            if (this.searchTimer) clearTimeout(this.searchTimer);
            if (this._resizeObserver) this._resizeObserver.disconnect();
            if (this._onKeyDown) window.removeEventListener('keydown', this._onKeyDown, true);
            if (this._onKeyUp) window.removeEventListener('keyup', this._onKeyUp, true);
            if (this._onBlur) window.removeEventListener('blur', this._onBlur);
            if (this._onResize) {
                window.removeEventListener('resize', this._onResize);
                if (window.visualViewport) window.visualViewport.removeEventListener('resize', this._onResize);
            }
            if (this._onWheelCapture) {
                root.removeEventListener('wheel', this._onWheelCapture, { capture: true });
            }
            if (this.map) {
                this.map.remove();
                this.map = null;
            }
        }
    };

    ctrl.cacheDayData(data);
    ctrl.populateSelects();
    ctrl.bindUI();
    ctrl.syncSeg('.rm-day-seg', ctrl.state.tipo_dia);
    ctrl.syncSeg('#rm-style-seg', ctrl.state.basemap);
    root.classList.toggle('rm-dark', ctrl.state.basemap === 'dark');
    document.body.classList.toggle('rm-page-dark', ctrl.state.basemap === 'dark');
    ctrl.initMap();
    root.__ctrl = ctrl;

    return () => {
        queueMicrotask(() => {
            if (!root.isConnected && root.__ctrl) {
                root.__ctrl.destroy();
                root.__ctrl = null;
            }
        });
    };
}
"""

_map_component = st.components.v2.component(
    "red_santiago_hourly_map",
    html=COMPONENT_HTML,
    css=COMPONENT_CSS,
    js=COMPONENT_JS,
    isolate_styles=False,
)


@st.cache_data(show_spinner=False)
def encode_static_catalog(
    df_stops: pd.DataFrame,
    zona_order: list[str],
    routes_catalog: list[dict],
) -> dict:
    df_s = df_stops.sort_values("stop_idx").reset_index(drop=True)
    comunas = sorted(df_s["comuna"].unique().tolist())
    comuna_to_i = {c: i for i, c in enumerate(comunas)}

    zonas_present = [z for z in zona_order if z in df_s["zona"].unique()]
    zona_to_i = {z: i for i, z in enumerate(zonas_present)}

    comunas_by_zona: dict[str, list[str]] = {}
    for z in zonas_present:
        comunas_by_zona[z] = sorted(df_s.loc[df_s["zona"] == z, "comuna"].unique().tolist())

    coords = np.empty(len(df_s) * 2, dtype=np.float32)
    coords[0::2] = df_s["longitud"].to_numpy(dtype=np.float32)
    coords[1::2] = df_s["latitud"].to_numpy(dtype=np.float32)

    recorridos_todos = [
        [r for r in s.split(",") if r] if s else []
        for s in df_s["recorridos_todos"].fillna("").astype(str).tolist()
    ]

    return {
        "coords_b64": base64.b64encode(coords.tobytes()).decode("ascii"),
        "codigos": df_s["codigo_paradero"].astype(str).tolist(),
        "nombres": df_s["nombre_paradero"].astype(str).tolist(),
        "comunas": comunas,
        "zonas": zonas_present,
        "comuna_idx": [comuna_to_i[c] for c in df_s["comuna"].tolist()],
        "zona_idx": [zona_to_i[z] for z in df_s["zona"].tolist()],
        "tipo_idx": [1 if t == "Nodo Mayor / Intermodal" else 0 for t in df_s["tipo_paradero"].tolist()],
        "recorridos": df_s["recorridos_principales"].fillna("").astype(str).tolist(),
        "recorridos_todos": recorridos_todos,
        "es_zp": [1 if bool(x) else 0 for x in df_s["es_zona_paga"].tolist()],
        "zp_horarios": {
            "Laboral": df_s["zp_horario_laboral"].fillna("").astype(str).tolist(),
            "Sábado": df_s["zp_horario_sabado"].fillna("").astype(str).tolist(),
            "Domingo": df_s["zp_horario_domingo"].fillna("").astype(str).tolist(),
        },
        "zp_masks": {
            "Laboral": [int(x) for x in df_s["zp_mask_laboral"].tolist()],
            "Sábado": [int(x) for x in df_s["zp_mask_sabado"].tolist()],
            "Domingo": [int(x) for x in df_s["zp_mask_domingo"].tolist()],
        },
        "comunas_by_zona": comunas_by_zona,
        "routes_catalog": routes_catalog,
    }


@st.cache_data(show_spinner=False)
def encode_day_slots(df_mh_stops: pd.DataFrame, tipo_dia: str) -> list[str]:
    sub = df_mh_stops.loc[df_mh_stops["tipo_dia"] == tipo_dia]
    slots_b64: list[str] = []
    for sl in range(48):
        dh = sub.loc[sub["slot"] == sl]
        n = len(dh)
        if n == 0:
            slots_b64.append("")
            continue
        packed = np.empty(n * 5, dtype=np.uint16)
        packed[0::5] = dh["stop_idx"].to_numpy(dtype=np.uint16)
        packed[1::5] = np.clip(np.rint(dh["subidas"].to_numpy() * 10.0), 0, 65535).astype(np.uint16)
        packed[2::5] = np.clip(np.rint(dh["buses"].to_numpy() * 100.0), 0, 65535).astype(np.uint16)
        packed[3::5] = dh["estado_code"].to_numpy(dtype=np.uint16)
        packed[4::5] = np.clip(dh["n_recorridos_activos"].to_numpy(), 1, 255).astype(np.uint16)
        slots_b64.append(base64.b64encode(packed.tobytes()).decode("ascii"))
    return slots_b64


def render_santiago_map(
    df_stops: pd.DataFrame,
    df_mh_stops: pd.DataFrame,
    zona_order: list[str],
    zones_geojson: dict,
    fleet_day: dict,
    routes_catalog: list[dict],
    route_shapes: dict[str, list],
    active_route_supply: dict[str, dict[str, float]] | None,
    selected_stop_route_freqs: dict[str, dict[str, float]],
    tipo_dia: str,
    initial_state: dict,
    zone_thresholds: dict | None = None,
):
    # Antes se mandaban ~9 MB al navegador en cada recarga de Streamlit (cada cambio de hora y
    # cada paso del ▶ con el panel abierto), lo que congelaba celulares. Ahora el catálogo de
    # paraderos va una vez por sesión y cada tipo de día una sola vez.
    sent = st.session_state.setdefault("_rm_sent", {"static": False, "days": [], "need": None})
    comp_state = st.session_state.get("santiago_hero_map")
    need = comp_state.get("need_full") if isinstance(comp_state, dict) else None
    if need and need != sent["need"]:
        sent.update(static=False, days=[], need=need)

    payload = {}
    if not sent["static"]:
        payload.update(encode_static_catalog(df_stops, zona_order, routes_catalog))
        payload["zones_geojson"] = zones_geojson
    payload["fleet_day"] = fleet_day
    payload["tipo_dia"] = tipo_dia
    payload["zone_thresholds"] = zone_thresholds
    if not sent["static"] or tipo_dia not in sent["days"]:
        payload["hours_b64"] = encode_day_slots(df_mh_stops, tipo_dia)
    payload["initial_slot"] = initial_state["slot"]
    payload["initial_zona"] = initial_state["zona"]
    payload["initial_comuna"] = initial_state["comuna"]
    payload["initial_estados"] = initial_state["estados"]
    payload["initial_tipo"] = initial_state["tipo_paradero"]
    payload["initial_zona_paga"] = initial_state.get("zona_paga", "Todos")
    payload["initial_min_demanda"] = initial_state["min_demanda"]
    payload["initial_busqueda"] = initial_state["busqueda"]
    payload["initial_basemap"] = initial_state.get("basemap", "light")
    active_routes = initial_state.get("recorridos", [])
    payload["initial_recorridos"] = active_routes
    payload["initial_selected_stop_idx"] = initial_state.get("selected_stop_idx")
    payload["active_route_shapes"] = {
        rid: route_shapes[rid] for rid in active_routes if rid in route_shapes
    }
    payload["active_route_supply"] = active_route_supply
    payload["selected_stop_route_freqs"] = selected_stop_route_freqs

    result = _map_component(
        key="santiago_hero_map",
        data=payload,
        on_map_state_change=lambda: None,
        on_need_full_change=lambda: None,
    )
    sent["static"] = True
    if tipo_dia not in sent["days"]:
        sent["days"].append(tipo_dia)
    return result
