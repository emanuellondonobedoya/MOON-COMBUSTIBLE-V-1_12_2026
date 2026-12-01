# -*- coding: utf-8 -*-
"""
Moon Aerolínea · Identidad visual y componentes de interfaz (ui_styles.py)

Azul marino #0B1D33 · Azul del logo #222F5E · Azul #356B9A · Dorado #C9A96E/#F4B41A · Manrope (títulos) y DM Sans (texto).

Reglas de contraste (versión 4):
  * Tema claro forzado (config.toml base = "light"): el modo oscuro del sistema operativo ya no invierte textos.
  * Todo bloque que define un fondo define también su color de texto (fondo claro → texto oscuro; fondo oscuro → texto claro).
  * La barra lateral oscura solo aclara sus textos; los campos de entrada conservan texto oscuro sobre blanco.
Gráficos: paleta categórica corporativa validada (separación para daltonismo y contraste) en orden fijo.
"""
from __future__ import annotations

import base64
from functools import lru_cache
from html import escape
from pathlib import Path
from textwrap import dedent

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ------------------------------------------------------------
# Tokens de color
# ------------------------------------------------------------
NAVY, NAVY2, LOGO_NAVY, BLUE, SKY = "#0B1D33", "#10243A", "#222F5E", "#356B9A", "#7FA9CF"
GOLD, AMBER = "#C9A96E", "#F4B41A"
INK, MUTED, BG, LINE = "#14243A", "#4E5E73", "#F3F6FA", "#DCE4EE"
OK, WARN, BAD = "#1D7F52", "#A86A00", "#B3362B"          # tintas de estado (texto: contraste ≥ 4.5:1 sobre blanco)
OK_BG, WARN_BG, BAD_BG, INFO_BG = "#E3F3EA", "#FFF1D6", "#FBE4E1", "#E5EEFA"
# Paleta categórica (orden fijo, validada: ΔE CVD adyacente ≥ 8.9, ΔE normal ≥ 25). Azul corporativo y dorado Moon primero.
PALETA = ["#2F6FD8", "#E9A21B", "#0E9E8E", "#E4572E", "#7B4FD6", "#3A9D3E", "#C7417E", "#5AB0E8"]
SERIE = PALETA[0]                                   # una sola serie = un solo tono (nunca color por valor)
RAMPA = ["#86A8E2", "#5F8EDC", "#2F6FD8", "#2152AE", "#163A7C"]   # secuencial (claro → oscuro)
ESCALA = [[i / (len(RAMPA) - 1), c] for i, c in enumerate(RAMPA)]
ESTADO_GRAF = {"VERDE": "#2E9E57", "AMARILLO": "#E9A21B", "ROJO": "#D64545", "GRIS": "#9AA8B8"}
AMARILLO_DUDA = "#FFF0B8"
AMARILLO_MANUAL = "#FFF8E1"
PLOT_CFG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"]}
ASSETS = Path(__file__).resolve().parent / "assets"

_CSS = """
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,600;9..40,700&family=Manrope:wght@600;700;800&display=swap');
:root { --navy: __NAVY__; --ink: __INK__; --muted: __MUTED__; --gold: __GOLD__; --amber: __AMBER__; --line: __LINE__; }
html, body, .stApp, .stMarkdown, p, label, input, textarea, button, [data-testid="stSidebar"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: radial-gradient(900px 320px at 92% -8%, rgba(47,111,216,.08), transparent 70%),
                     radial-gradient(700px 260px at -10% 110%, rgba(244,180,26,.07), transparent 70%), __BG__; color: __INK__; }
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.6rem; max-width: 1400px; }
h1, h2, h3, h4, h5 { font-family: 'Manrope', sans-serif !important; color: __NAVY__; letter-spacing: -.4px; }
[data-testid="stMain"] [data-testid="stMarkdownContainer"] p, [data-testid="stMain"] [data-testid="stMarkdownContainer"] li { color: __INK__; }
[data-testid="stMain"] [data-testid="stCaptionContainer"], [data-testid="stMain"] .stCaption { color: __MUTED__ !important; }
/* Streamlit pinta los captions con opacity .6: el texto gris quedaba ilegible (≈2.6:1). Opacidad plena → 6.4:1 */
[data-testid="stCaptionContainer"] { opacity: 1 !important; }
a { color: #1F5FBF; }

/* ---------------- Barra lateral (fondo oscuro → textos claros; campos blancos → texto oscuro) ---------------- */
[data-testid="stSidebar"] { background: linear-gradient(185deg, __NAVY__ 0%, __NAVY2__ 48%, #17375C 100%); border-right: 0; }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"], [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] label, [data-testid="stSidebar"] label p, [data-testid="stSidebar"] small,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"], [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 { color: #E9EFF7 !important; }
[data-testid="stSidebar"] input, [data-testid="stSidebar"] textarea, [data-testid="stSidebar"] [data-baseweb="select"] * { color: __INK__ !important; }
[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.14); margin: .6rem 0; }
[data-testid="stSidebar"] [role="radiogroup"] { gap: 2px; }
[data-testid="stSidebar"] [role="radiogroup"] label { padding: 8px 12px; border-radius: 12px; margin: 0; width: 100%;
  border-left: 3px solid transparent; transition: background .15s ease; }
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: rgba(255,255,255,.08); }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { background: rgba(244,180,26,.16); border-left-color: __AMBER__; }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p { color: #FFFFFF !important; font-weight: 700; }
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child:not([data-testid]) { display: none; }
[data-testid="stSidebarCollapseButton"] span, [data-testid="stSidebarHeader"] [data-testid="stIconMaterial"] { color: #E9EFF7 !important; }
[data-testid="stExpandSidebarButton"] span, [data-testid="stSidebarCollapsedControl"] span { color: __NAVY__ !important; }
[data-testid="stSidebar"] .stButton > button { background: rgba(255,255,255,.08) !important; color: #FFFFFF !important;
  border: 1px solid rgba(255,255,255,.28) !important; }
[data-testid="stSidebar"] .stButton > button p { color: #FFFFFF !important; }
[data-testid="stSidebar"] .stButton > button:hover { background: rgba(244,180,26,.20) !important; border-color: __AMBER__ !important; }
.side-logo { text-align: center; margin: -6px 0 6px 0; padding: 6px 8px 2px 8px; }
.side-logo img { width: 100%; max-width: 172px; filter: drop-shadow(0 6px 14px rgba(0,0,0,.25)); }
.side-user { background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.12); border-radius: 14px; padding: 10px 12px;
  font-size: 13px; line-height: 1.45; color: #E9EFF7; }
.side-user b { color: __AMBER__; font-weight: 700; }
.side-user .r { color: #C9D6E6; font-size: 12px; }
.side-stat { font-size: 12px; color: #C9D6E6; margin: 3px 0; }
.side-maestro { background: rgba(244,180,26,.18); border: 1px solid rgba(244,180,26,.55); color: #FFE7A8; border-radius: 10px;
  padding: 6px 10px; font-size: 12px; font-weight: 700; margin-top: 8px; }

/* ---------------- Encabezado de página ---------------- */
.page-head { display: flex; align-items: center; gap: 14px; margin: 0 0 14px 0; }
.page-head .ico { width: 46px; height: 46px; border-radius: 14px; background: linear-gradient(140deg, __NAVY__, #1C4C80); color: #FFFFFF;
  display: flex; align-items: center; justify-content: center; font-size: 22px; box-shadow: 0 8px 18px rgba(11,29,51,.18); flex: none; }
.page-title { color: __NAVY__; font-family: 'Manrope', sans-serif; font-weight: 800; font-size: clamp(24px, 2.6vw, 32px);
  letter-spacing: -1px; line-height: 1.1; margin: 0; }
.page-sub { color: __MUTED__; font-size: 13.5px; margin-top: 3px; }
.section-heading { color: __NAVY__; font-family: 'Manrope', sans-serif; font-size: 17px; font-weight: 800; letter-spacing: -.3px;
  margin: 22px 0 2px 0; display: flex; align-items: center; gap: 8px; }
.section-heading:before { content: ""; width: 4px; height: 18px; border-radius: 3px; background: linear-gradient(180deg, __AMBER__, __GOLD__); }
.section-sub { color: __MUTED__; font-size: 13px; margin: 0 0 10px 12px; }

/* ---------------- Hero (fondo oscuro → texto claro) ---------------- */
.hero-panel { position: relative; overflow: hidden; border-radius: 22px; padding: 26px 30px; margin: 4px 0 20px 0; color: #FFFFFF;
  background: linear-gradient(118deg, __NAVY__ 0%, __NAVY2__ 52%, #1B4A78 100%); box-shadow: 0 14px 30px rgba(11,29,51,.16); }
.hero-tag { display: inline-block; background: rgba(244,180,26,.18); color: #FFD978; border: 1px solid rgba(244,180,26,.45);
  border-radius: 999px; padding: 3px 12px; font-size: 12px; font-weight: 700; margin-bottom: 10px; letter-spacing: .3px; }
.hero-title { color: #FFFFFF; font-family: 'Manrope', sans-serif; font-size: 25px; font-weight: 800; letter-spacing: -.6px; }
.hero-copy { color: #D3DEEA; font-size: 14px; margin-top: 8px; line-height: 1.6; }
.hero-route { position: absolute; right: 0; top: 0; height: 100%; width: 46%; pointer-events: none; opacity: .9; }
.hero-mark { position: absolute; right: 26px; top: 50%; transform: translateY(-50%); height: 78%; opacity: .95; pointer-events: none; }
.hero-tag, .hero-title, .hero-copy { position: relative; z-index: 1; }
.hero-title, .hero-copy { max-width: min(640px, 58%); }
@media (max-width: 900px) { .hero-title, .hero-copy { max-width: 100%; } .hero-route, .hero-mark { display: none; } }

/* ---------------- Tarjetas KPI (fondo blanco → texto oscuro) ---------------- */
.metric-card { position: relative; background: #FFFFFF; color: __INK__; border: 1px solid __LINE__; border-radius: 16px;
  padding: 15px 17px 14px 17px; margin-bottom: 12px; min-height: 100px; box-shadow: 0 2px 10px rgba(11,29,51,.05); overflow: hidden; }
.metric-card:before { content: ""; position: absolute; left: 0; top: 0; right: 0; height: 3px; background: linear-gradient(90deg, #2F6FD8, #7FA9CF); }
.metric-card.alerta:before { background: linear-gradient(90deg, __AMBER__, #FFD978); }
.metric-card.bien:before { background: linear-gradient(90deg, #2E9E57, #8FD3A8); }
.metric-card.mal:before { background: linear-gradient(90deg, #D64545, #F0A39A); }
.metric-card.oro:before { background: linear-gradient(90deg, __GOLD__, __AMBER__); }
.metric-label { color: __MUTED__; font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: .5px; }
.metric-value { color: __NAVY__; font-family: 'Manrope', sans-serif; font-size: 25px; font-weight: 800; margin-top: 6px; line-height: 1.15; }
.kpi-delta { display: inline-block; margin-top: 7px; font-size: 12px; font-weight: 700; color: #1F5FBF; }
.kpi-delta.neg { color: __BAD__; }
.kpi-note { margin-top: 5px; font-size: 12px; color: __MUTED__; }

/* ---------------- Stepper ---------------- */
.stepper { display: flex; gap: 8px; margin: 0 0 14px 0; flex-wrap: wrap; }
.step { padding: 6px 14px; border-radius: 999px; background: #E6ECF4; color: #3E4E63; font-size: 13px; font-weight: 700; }
.step.on { background: __NAVY__; color: #FFFFFF; }
.step.done { background: __OK_BG__; color: __OK__; }

/* ---------------- Confirmación ---------------- */
@keyframes pop { 0% { transform: scale(.6); opacity: 0; } 70% { transform: scale(1.08); } 100% { transform: scale(1); opacity: 1; } }
.ok-card { display: flex; gap: 16px; align-items: center; background: #FFFFFF; color: __INK__; border: 1px solid #CFE8DC;
  border-left: 5px solid __OK__; border-radius: 14px; padding: 18px 20px; margin: 8px 0 16px 0; }
.ok-icon { width: 44px; height: 44px; border-radius: 50%; background: __OK__; color: #FFFFFF; display: flex; align-items: center;
  justify-content: center; font-size: 22px; font-weight: 800; animation: pop .5s ease-out; flex: none; }
.ok-title { color: __NAVY__; font-family: 'Manrope', sans-serif; font-size: 17px; font-weight: 800; }
.ok-copy { color: __MUTED__; font-size: 14px; margin-top: 2px; word-break: break-word; }

/* ---------------- Cláusula, pendientes y chips (cada fondo con su tinta) ---------------- */
.clausula { background: #F7F9FC; border: 1px solid #D9E2EC; border-left: 4px solid __GOLD__; border-radius: 12px;
  padding: 10px 14px; margin: 8px 0 6px 0; font-size: 13px; color: __INK__; }
.clausula b { color: __NAVY__; }
.manual { background: __AMARILLO_MANUAL__; border: 1px dashed #D9A93A; border-radius: 10px; padding: 8px 12px; font-size: 13px;
  color: #5E4508; margin: 6px 0; }
.dudoso { background: __AMARILLO_DUDA__; border: 1px solid #E2BE3E; border-radius: 10px; padding: 8px 12px; font-size: 13px;
  color: #4F3A05; margin: 6px 0; }
.chip { display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; margin: 0 4px 4px 0;
  border: 1px solid transparent; }
.chip.ok { background: __OK_BG__; color: __OK__; border-color: #BFE3CE; }
.chip.warn { background: __WARN_BG__; color: #7A4D00; border-color: #F2D394; }
.chip.bad { background: __BAD_BG__; color: __BAD__; border-color: #F1C0B9; }
.chip.info { background: __INFO_BG__; color: #1F4F8F; border-color: #C9DAF2; }
.chip.navy { background: __NAVY__; color: #FFFFFF; }
.chip.gold { background: #FFF3D1; color: #6B4A00; border-color: #F0D58A; }

/* ---------------- Vacío ---------------- */
.vacio { text-align: center; padding: 30px 20px; background: #FFFFFF; color: __MUTED__; border: 1px dashed #C5D3E2; border-radius: 16px; }
.vacio b { display: block; color: __NAVY__; font-family: 'Manrope', sans-serif; font-size: 16px; margin: 6px 0 4px 0; }
.vacio .ico { font-size: 30px; }

/* ---------------- Norte estratégico ---------------- */
.norte-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 14px; margin: 6px 0 16px 0; }
.norte-card { background: #FFFFFF; color: __INK__; border: 1px solid __LINE__; border-radius: 18px; padding: 18px 18px 16px 20px;
  position: relative; overflow: hidden; box-shadow: 0 2px 10px rgba(11,29,51,.04); }
.norte-card:before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 5px; background: linear-gradient(180deg, __AMBER__, __GOLD__); }
.norte-card.navy { background: linear-gradient(135deg, __NAVY__, #1B4A78); border: none; color: #FFFFFF; }
.norte-card.navy .norte-t { color: #FFFFFF; }
.norte-card.navy .norte-k { color: #FFD978; }
.norte-k { font-family: 'Manrope', sans-serif; color: #8A6A1F; font-weight: 800; font-size: 12px; letter-spacing: 1.4px; text-transform: uppercase; }
.norte-t { color: __NAVY__; font-family: 'Manrope', sans-serif; font-size: 17px; font-weight: 700; line-height: 1.4; margin-top: 8px; }
.valores { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
.valor { background: #F6EEDA; color: #5E4710; border-radius: 999px; padding: 5px 12px; font-weight: 700; font-size: 13px; }

/* ---------------- Diagrama de gobernanza ---------------- */
.flujo { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 14px; margin: 8px 0 10px 0; }
@media (max-width: 1250px) { .flujo { grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); } }
.paso { position: relative; background: #FFFFFF; color: __INK__; border: 1px solid __LINE__; border-top: 3px solid #2F6FD8;
  border-radius: 14px; padding: 12px 12px; }
.paso:not(:last-child):after { content: "›"; position: absolute; right: -12px; top: 38%; color: __GOLD__; font-size: 22px; font-weight: 800; }
@media (max-width: 1250px) { .paso:after { display: none; } }
.paso .n { display: inline-flex; width: 24px; height: 24px; border-radius: 50%; background: __NAVY__; color: #FFFFFF; font-size: 12px;
  font-weight: 800; align-items: center; justify-content: center; margin-right: 6px; }
.paso .t { font-family: 'Manrope', sans-serif; font-weight: 800; color: __NAVY__; font-size: 14px; }
.paso .d { color: __MUTED__; font-size: 12.5px; margin-top: 6px; line-height: 1.45; }
.cimiento { background: linear-gradient(90deg, __NAVY__, #1B4A78); color: #E9EFF7; border-radius: 14px; padding: 12px 16px; font-size: 13px; margin-top: 4px; }
.cimiento b { color: #FFD978; }

/* ---------------- Accesos rápidos e indicadores personales ---------------- */
.accesos { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; margin: 6px 0 14px 0; }
.acceso { background: #FFFFFF; color: __INK__; border: 1px solid __LINE__; border-radius: 16px; padding: 14px 16px; }
.acceso .i { font-size: 22px; } .acceso .t { font-family: 'Manrope', sans-serif; font-weight: 800; color: __NAVY__; margin-top: 4px; }
.acceso .d { color: __MUTED__; font-size: 12.5px; margin-top: 2px; }

/* ---------------- Flota ---------------- */
.flota { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; margin: 6px 0 14px 0; }
.avion { background: #FFFFFF; color: __INK__; border: 1px solid __LINE__; border-radius: 16px; padding: 14px 16px; display: flex; gap: 12px; align-items: center; }
.avion svg { flex: none; }
.avion .m { font-family: 'Manrope', sans-serif; font-weight: 800; color: __NAVY__; font-size: 16px; }
.avion .s { color: __MUTED__; font-size: 12.5px; }
.sem { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px; vertical-align: middle; }

/* ---------------- OKR / desempeño ---------------- */
.barra { background: #E8EEF6; border-radius: 999px; height: 9px; overflow: hidden; margin: 4px 0 2px 0; }
.barra > span { display: block; height: 100%; border-radius: 999px; }
.okr-card { background: #FFFFFF; color: __INK__; border: 1px solid __LINE__; border-radius: 16px; padding: 14px 16px; margin-bottom: 10px; }
.okr-card .t { font-family: 'Manrope', sans-serif; font-weight: 800; color: __NAVY__; font-size: 15.5px; }
.okr-card .d { color: __MUTED__; font-size: 12.5px; margin: 2px 0 6px 0; }
.okr-kr { display: grid; grid-template-columns: 1fr 120px; gap: 10px; align-items: center; font-size: 13px; color: __INK__; margin-top: 6px; }
.okr-kr .v { text-align: right; color: __MUTED__; font-size: 12px; }
.persona { display: flex; gap: 14px; align-items: center; background: #FFFFFF; color: __INK__; border: 1px solid __LINE__;
  border-radius: 18px; padding: 14px 18px; margin-bottom: 12px; }
.persona .n { font-family: 'Manrope', sans-serif; font-weight: 800; color: __NAVY__; font-size: 17px; }
.persona .c { color: __MUTED__; font-size: 13px; }

/* ---------------- Login ---------------- */
.login-panel { background: linear-gradient(150deg, __NAVY__ 0%, __NAVY2__ 55%, #1B4A78 100%); border-radius: 24px; padding: 30px 32px;
  color: #FFFFFF; min-height: 460px; position: relative; overflow: hidden; box-shadow: 0 18px 40px rgba(11,29,51,.22); }
.login-panel .lt { font-family: 'Manrope', sans-serif; font-size: 28px; font-weight: 800; letter-spacing: -.8px; margin-top: 14px; color: #FFFFFF; }
.login-panel .lc { color: #D3DEEA; font-size: 14px; line-height: 1.6; margin-top: 8px; max-width: 440px; }
.login-logo img { width: 230px; max-width: 70%; filter: drop-shadow(0 10px 22px rgba(0,0,0,.30)); }
.login-avion { position: absolute; right: -10px; bottom: -10px; opacity: .9; }
.login-pie { position: absolute; left: 32px; bottom: 22px; color: #AFC0D3; font-size: 12px; }

/* ---------------- Controles ---------------- */
.stTabs [data-baseweb="tab-list"] { gap: 4px; border-bottom: 1px solid __LINE__; flex-wrap: wrap; }
.stTabs [data-baseweb="tab"] { height: 44px; padding: 0 14px; border-radius: 12px 12px 0 0; font-weight: 700; color: __MUTED__; }
.stTabs [aria-selected="true"] { color: __NAVY__; background: #FFFFFF; }
[data-testid="stButtonGroup"], [data-testid="stButtonGroup"] [role="radiogroup"] { flex-wrap: wrap; row-gap: 6px; }
button[data-variant="segmented_control"] { background: #FFFFFF; color: __INK__; border-color: __LINE__; }
button[data-variant="segmented_control"] p { color: __INK__; font-weight: 600; }
button[data-variant="segmented_control"][aria-checked="true"] { background: __NAVY__ !important; border-color: __NAVY__ !important; }
button[data-variant="segmented_control"][aria-checked="true"] p, button[data-variant="segmented_control"][aria-checked="true"] span {
  color: #FFFFFF !important; }
button[data-variant="segmented_control"]:hover p { color: #1F5FBF; }
button[data-variant="segmented_control"][aria-checked="true"]:hover p { color: #FFFFFF !important; }
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {
  border-radius: 12px; font-weight: 700; transition: transform .2s ease, box-shadow .2s ease; }
.stButton > button:hover:enabled, .stDownloadButton > button:hover:enabled { transform: translateY(-1px); box-shadow: 0 6px 14px rgba(11,29,51,.14); }
button[kind="primary"], button[data-testid="stBaseButton-primary"], button[data-testid="stBaseButton-primaryFormSubmit"] {
  background: __NAVY__ !important; border-color: __NAVY__ !important; color: #FFFFFF !important; }
button[kind="primary"] p, button[data-testid="stBaseButton-primary"] p, button[data-testid="stBaseButton-primaryFormSubmit"] p { color: #FFFFFF !important; }
button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover { background: #163C61 !important; }
/* Deshabilitado: se distingue por fondo gris y cursor, no por transparencia (el texto debe seguir legible) */
button:disabled, button:disabled:hover { opacity: 1 !important; background: #E9EEF4 !important; color: __MUTED__ !important;
  border-color: #D3DCE7 !important; box-shadow: none !important; cursor: not-allowed; }
button:disabled p, button:disabled span { color: __MUTED__ !important; }
.stFileUploader label, .stTextInput label, .stNumberInput label, .stSelectbox label, .stDateInput label, .stTextArea label,
.stMultiSelect label, .stSlider label { color: __NAVY__ !important; font-weight: 700 !important; font-size: 13.5px !important; }
[data-testid="stFileUploaderDropzone"] { background: #FFFFFF !important; border: 2px dashed #AABCD0 !important; border-radius: 16px !important; }
[data-testid="stFileUploaderDropzone"]:hover { border-color: #2F6FD8 !important; }
/* Contenedores con borde: Streamlit ≥1.50 ya no usa BorderWrapper; el radio no afecta bloques sin borde */
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"] { border-radius: 16px; }
[data-testid="stExpander"] details { border-radius: 14px; background: #FFFFFF; }
[data-testid="stExpander"] summary p { color: __NAVY__; font-weight: 700; }
/* La cláusula de responsabilidad debe leerse completa (sin cortar con …) */
.stCheckbox label, .stCheckbox label p, .stCheckbox [data-testid="stMarkdownContainer"] p,
.stCheckbox [data-testid="stWidgetLabel"] { white-space: normal !important; overflow: visible !important;
  text-overflow: clip !important; line-height: 1.45; }
"""


def inject_css():
    css = _CSS
    for k, v in {"__NAVY2__": NAVY2, "__NAVY__": NAVY, "__GOLD__": GOLD, "__AMBER__": AMBER, "__INK__": INK, "__MUTED__": MUTED,
                 "__LINE__": LINE, "__OK_BG__": OK_BG, "__WARN_BG__": WARN_BG, "__BAD_BG__": BAD_BG, "__INFO_BG__": INFO_BG,
                 "__OK__": OK, "__WARN__": WARN, "__BAD__": BAD, "__BG__": BG,
                 "__AMARILLO_DUDA__": AMARILLO_DUDA, "__AMARILLO_MANUAL__": AMARILLO_MANUAL}.items():
        css = css.replace(k, v)
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def html(s: str):
    st.markdown(dedent(s).strip(), unsafe_allow_html=True)


def e(s) -> str:
    """Escapa texto de usuario antes de insertarlo en HTML (previene XSS)."""
    return escape("" if s is None else str(s))


def cop(v, vacio="—") -> str:
    try:
        if v is None or pd.isna(v):
            return vacio
        return f"$ {float(v):,.0f}".replace(",", ".")
    except (TypeError, ValueError):
        return vacio


def num(v, dec=0, vacio="—") -> str:
    try:
        if v is None or pd.isna(v):
            return vacio
        s = f"{float(v):,.{dec}f}"
        return s.replace(",", "X").replace(".", ",").replace("X", ".")
    except (TypeError, ValueError):
        return vacio


# ============================================================
# Logo e imágenes de marca
# ============================================================
@lru_cache(maxsize=8)
def _b64(nombre: str) -> str | None:
    p = ASSETS / nombre
    return base64.b64encode(p.read_bytes()).decode() if p.is_file() else None


def logo_b64() -> str | None:
    return _b64("logo_moon.png")


def logo_img(ancho=190, negativo=False) -> str:
    """Logo oficial. negativo=True: versión blanca y dorada para fondos oscuros (el original es azul y negro)."""
    b = _b64("logo_moon_blanco.png" if negativo else "logo_moon.png")
    if not b:
        color = "#FFFFFF" if negativo else NAVY
        return f'<div style="font-family:Manrope;font-weight:800;font-size:28px;color:{color}">Moon</div>'
    return f'<img src="data:image/png;base64,{b}" alt="Moon Aerolínea" style="width:{ancho}px;max-width:100%">'


def marca_hero() -> str:
    b = _b64("marca_moon_blanca.png")
    return f'<img class="hero-mark" src="data:image/png;base64,{b}" alt="">' if b else svg_ruta()


def favicon():
    p = ASSETS / "favicon_moon.png"
    return str(p) if p.is_file() else "🌙"


def svg_avion(tam=46, color=NAVY, rot=0, acento=AMBER) -> str:
    """Silueta vista superior de un bimotor turbohélice regional (diseño propio, genérico)."""
    return f"""<svg width="{tam}" height="{tam}" viewBox="0 0 64 64" aria-hidden="true" style="transform:rotate({rot}deg)">
<path d="M32 2 C35 2 36.2 7 36.2 12 L36.2 50 C36.2 55 34.2 61 32 62 C29.8 61 27.8 55 27.8 50 L27.8 12 C27.8 7 29 2 32 2 Z" fill="{color}"/>
<path d="M27.8 24 L3 32.5 L3 36 L27.8 31.5 Z M36.2 24 L61 32.5 L61 36 L36.2 31.5 Z" fill="{color}"/>
<rect x="14.2" y="22.5" width="4.2" height="11" rx="2" fill="{color}"/><rect x="45.6" y="22.5" width="4.2" height="11" rx="2" fill="{color}"/>
<rect x="10.8" y="21.4" width="11" height="1.7" rx=".85" fill="{acento}"/><rect x="42.2" y="21.4" width="11" height="1.7" rx=".85" fill="{acento}"/>
<path d="M27.8 52 L19 57.5 L19 59.5 L27.8 57 Z M36.2 52 L45 57.5 L45 59.5 L36.2 57 Z" fill="{color}"/>
<circle cx="32" cy="9" r="1.6" fill="{acento}"/></svg>"""


def svg_ruta() -> str:
    return f"""<svg class="hero-route" viewBox="0 0 420 170" preserveAspectRatio="xMaxYMid slice" aria-hidden="true">
<path d="M14 150 C 120 30, 270 8, 400 72" fill="none" stroke="{GOLD}" stroke-width="1.6" stroke-dasharray="3 7" stroke-linecap="round"/>
<circle cx="14" cy="150" r="4.5" fill="none" stroke="{GOLD}" stroke-width="1.6"/><circle cx="400" cy="72" r="5.5" fill="{AMBER}"/></svg>"""


# ============================================================
# Componentes
# ============================================================
def hero(titulo_txt, texto, etiqueta=None):
    tag = f'<div class="hero-tag">{e(etiqueta)}</div>' if etiqueta else ""
    html(f'<div class="hero-panel">{marca_hero()}{tag}<div class="hero-title">{e(titulo_txt)}</div>'
         f'<div class="hero-copy">{e(texto)}</div></div>')


def page_title(t, sub=None, icono=None):
    ico = f'<div class="ico">{e(icono)}</div>' if icono else ""
    s = f'<div class="page-sub">{e(sub)}</div>' if sub else ""
    html(f'<div class="page-head">{ico}<div><h1 class="page-title">{e(t)}</h1>{s}</div></div>')


def kpi(label, value, delta=None, nota=None, tono=""):
    dlt = ""
    if delta is not None:
        neg = " neg" if delta < 0 else ""
        dlt = f'<div class="kpi-delta{neg}">{"▲" if delta >= 0 else "▼"} {abs(delta):.1f}% vs. periodo anterior</div>'
    nt = f'<div class="kpi-note">{e(nota)}</div>' if nota else ""
    html(f'<div class="metric-card {tono}"><div class="metric-label">{e(label)}</div>'
         f'<div class="metric-value">{e(value)}</div>{dlt}{nt}</div>')


def kpi_fila(items: list[dict]):
    cols = st.columns(len(items))
    for c, it in zip(cols, items):
        with c:
            kpi(it.get("label"), it.get("value"), it.get("delta"), it.get("nota"), it.get("tono", ""))


def titulo(t, sub=None):
    html(f'<div class="section-heading">{e(t)}</div>' + (f'<div class="section-sub">{e(sub)}</div>' if sub else ""))


def vacio(icono, t, texto):
    html(f'<div class="vacio"><span class="ico">{icono}</span><b>{e(t)}</b>{e(texto)}</div>')


def stepper(paso: int, pasos=("Foto", "Calidad", "Lectura", "Confrontación", "Guardado")):
    items = "".join(f'<div class="step {"done" if i + 1 < paso else ("on" if i + 1 == paso else "")}">{i + 1}. {e(t)}</div>'
                    for i, t in enumerate(pasos))
    html(f'<div class="stepper">{items}</div>')


def chip(texto, tono="info") -> str:
    return f'<span class="chip {tono}">{e(texto)}</span>'


def chips(lista: list[tuple[str, str]]):
    html("".join(chip(t, tn) for t, tn in lista))


def aviso_manual(texto="Dato manual / Fórmula pendiente: el sistema no bloquea; digite el valor si aplica."):
    html(f'<div class="manual">✍️ {e(texto)}</div>')


def aviso_dudoso(campos: list[str]):
    if campos:
        html(f'<div class="dudoso">🟡 <b>Revise con atención (lectura dudosa):</b> {e(", ".join(campos))}</div>')


def ok_card(titulo_txt, texto):
    html(f'<div class="ok-card"><div class="ok-icon">✓</div><div><div class="ok-title">{e(titulo_txt)}</div>'
         f'<div class="ok-copy">{e(texto)}</div></div></div>')


def texto_clausula(usuario: dict) -> str:
    return (f"Confirmo bajo mi responsabilidad (Cédula: {usuario.get('cedula')} · {usuario.get('nombre')}) que confronté "
            f"visualmente estos datos contra el soporte físico/imagen y certifico su veracidad.")


def clausula_responsabilidad(usuario: dict, key: str) -> bool:
    """Checkbox obligatorio. Los botones de guardar deben quedar deshabilitados mientras sea False."""
    html('<div class="clausula">🛡️ <b>Validación cruzada:</b> extracción automática + confrontación humana. '
         'Su cédula queda registrada en la bitácora inmutable.</div>')
    return st.checkbox(texto_clausula(usuario), key=key)


def campo_motivo(key: str, etiqueta="Motivo del cambio (obligatorio)") -> str:
    return st.text_input(etiqueta, key=key, max_chars=300, placeholder="Ej.: corrección según soporte físico")


# ---------------- OKR / semáforos ----------------
def color_pct(p) -> str:
    if p is None:
        return ESTADO_GRAF["GRIS"]
    return ESTADO_GRAF["VERDE"] if p >= 90 else (ESTADO_GRAF["AMARILLO"] if p >= 70 else ESTADO_GRAF["ROJO"])


def barra(pct, color=None) -> str:
    p = 0 if pct is None else max(0.0, min(100.0, float(pct)))
    return f'<div class="barra"><span style="width:{p:.0f}%;background:{color or color_pct(pct)}"></span></div>'


def anillo(pct, etiqueta="Puntaje", tam=118) -> str:
    """Indicador circular 0-100 con el número al centro (texto oscuro sobre blanco)."""
    p = None if pct is None else max(0.0, min(100.0, float(pct)))
    r, c = 46, 2 * 3.14159 * 46
    arco = 0 if p is None else c * p / 100
    centro = "—" if p is None else f"{p:.0f}"
    return (f'<svg width="{tam}" height="{tam}" viewBox="0 0 120 120" role="img" aria-label="{e(etiqueta)} {centro}">'
            f'<circle cx="60" cy="60" r="{r}" fill="none" stroke="#E8EEF6" stroke-width="11"/>'
            f'<circle cx="60" cy="60" r="{r}" fill="none" stroke="{color_pct(p)}" stroke-width="11" stroke-linecap="round" '
            f'stroke-dasharray="{arco:.1f} {c:.1f}" transform="rotate(-90 60 60)"/>'
            f'<text x="60" y="62" text-anchor="middle" font-family="Manrope" font-weight="800" font-size="28" fill="{NAVY}">{centro}</text>'
            f'<text x="60" y="82" text-anchor="middle" font-family="DM Sans" font-size="11" fill="{MUTED}">{e(etiqueta)}</text></svg>')


def tono_semaforo(estado) -> str:
    return {"VERDE": "ok", "AMARILLO": "warn", "ROJO": "bad", "VENCIDO": "bad", "POR VENCER": "warn", "VIGENTE": "ok",
            "OK": "ok", "EXCEDE": "bad", "PENDIENTE": "warn", "COMPLETO": "ok", "INCOMPLETO": "warn", "SIN SOPORTES": "bad",
            "CONCILIADO 3 VÍAS": "ok", "CONCILIADO": "ok"}.get(str(estado).upper(), "info")


ICONO_ESTADO = {"VERDE": "🟢", "AMARILLO": "🟡", "ROJO": "🔴", "VENCIDO": "⛔", "POR VENCER": "⚠️", "VIGENTE": "✅",
                "SIN FECHA": "✍️", "OK": "✅", "EXCEDE": "⛔", "PENDIENTE": "✍️", "SIN LÍMITE": "✍️", "COMPLETO": "✅",
                "INCOMPLETO": "⚠️", "SIN SOPORTES": "⛔", "CANCELADO": "⚪"}


def con_icono(estado) -> str | None:
    if estado is None or (isinstance(estado, float) and pd.isna(estado)):
        return None
    return f"{ICONO_ESTADO.get(str(estado).upper(), '•')} {estado}"


# ============================================================
# Norte estratégico y gobernanza
# ============================================================
NORTE = {
    "Mega": "Ser el grupo aeronáutico regional más confiable de Colombia: sistematizado, auditable, rentable y diversificado.",
    "Propósito": "Unir con calidez y cumplimiento a las regiones que el país suele olvidar: el cielo nos une.",
    "Visión": "Ser el holding aeronáutico que todos quieren volar y donde todos quieren trabajar, por su cumplimiento y calidez.",
    "Misión": "Operar vuelos y servicios aeronáuticos seguros y puntuales, con equipos felices y datos confiables, creciendo de forma rentable.",
}
VALORES = ["Respeto", "Cumplimiento", "Seguridad", "Calidez humana", "Honestidad"]


def tarjetas_norte():
    tarjetas = "".join(f'<div class="norte-card{" navy" if i == 0 else ""}"><div class="norte-k">{e(k)}</div>'
                       f'<div class="norte-t">{e(v)}</div></div>' for i, (k, v) in enumerate(NORTE.items()))
    valores = "".join(f'<span class="valor">{e(v)}</span>' for v in VALORES)
    html(f'<div class="norte-grid">{tarjetas}<div class="norte-card"><div class="norte-k">Valores</div>'
         f'<div class="valores">{valores}</div></div></div>')


def diagrama_gobernanza():
    pasos = [
        ("Captura en pista", "El piloto fotografía tiquete, libro de vuelo y ficha. Contabilidad/Operaciones cargan respaldo."),
        ("Filtro de calidad", "Resolución ≥ 800 px, nitidez (Laplaciano), brillo y contraste. Foto borrosa = se repite."),
        ("Extracción IA", "Claude Vision lee por zonas ampliadas y marca en amarillo los campos dudosos."),
        ("Confrontación humana", "El responsable compara imagen vs. datos y firma con su cédula (cláusula)."),
        ("Carpetas seriadas", "AAAA/MM/DD/01-02-03 · PREFIJO_FECHA_HORA_MAT_Vnn_C|N · huella SHA-256."),
        ("Consolidados", "Cierre diario → histórico mensual → histórico anual, congelados con su hash."),
        ("Auditoría IA", "Revisoría fiscal: cruza imágenes y tablas, señala responsables y recomendaciones."),
    ]
    partes = [f'<div class="paso"><span class="n">{i}</span><span class="t">{e(t)}</span><div class="d">{e(d)}</div></div>'
              for i, (t, d) in enumerate(pasos, 1)]
    html(f'<div class="flujo">{"".join(partes)}</div>'
         '<div class="cimiento">🔒 <b>Cimientos:</b> bitácora <b>audit_logs</b> inmutable encadenada con SHA-256 · '
         'hash de integridad por registro · borrado lógico (nada se pierde) · respaldos diarios en el servidor y cifrados fuera de él · '
         'permisos por persona y módulo con contraseñas PBKDF2.</div>')


def accesos(items: list[tuple[str, str, str]]):
    html('<div class="accesos">' + "".join(f'<div class="acceso"><div class="i">{i}</div><div class="t">{e(t)}</div>'
                                           f'<div class="d">{e(d)}</div></div>' for i, t, d in items) + "</div>")


def tarjetas_flota(df: pd.DataFrame, umbral_amarillo=50.0, umbral_rojo=10.0):
    if df is None or df.empty:
        return
    items = []
    for _, a in df.iterrows():
        restante = None
        if pd.notna(a.get("proxima_inspeccion_horas")) and pd.notna(a.get("horas_totales")):
            restante = float(a["proxima_inspeccion_horas"]) - float(a["horas_totales"])
        if restante is None:
            color, txt = "#9AA8B8", "Sin datos de inspección"
        elif restante <= umbral_rojo:
            color, txt = ESTADO_GRAF["ROJO"], f"{num(restante, 1)} h para inspección"
        elif restante <= umbral_amarillo:
            color, txt = ESTADO_GRAF["AMARILLO"], f"{num(restante, 1)} h para inspección"
        else:
            color, txt = ESTADO_GRAF["VERDE"], f"{num(restante, 1)} h para inspección"
        modelo = a.get("modelo_codigo") or "Sin modelo"
        items.append(f'<div class="avion">{svg_avion(46, LOGO_NAVY, 90)}<div><div class="m">{e(a["matricula"])}</div>'
                     f'<div class="s">{e(modelo)}</div><div class="s"><span class="sem" style="background:{color}"></span>{e(txt)}</div>'
                     f'</div></div>')
    html(f'<div class="flota">{"".join(items)}</div>')


# ============================================================
# Plotly (tema corporativo)
# ============================================================
def estilo(fig, alto=360):
    fig.update_layout(height=alto, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", colorway=PALETA,
                      font=dict(family="DM Sans, sans-serif", color=INK, size=12.5),
                      title_font=dict(family="Manrope, sans-serif", size=15.5, color=NAVY), title_x=0,
                      margin=dict(l=10, r=10, t=56, b=10), legend=dict(orientation="h", y=-0.16, x=0, title_text="",
                                                                       font=dict(color=INK)),
                      hoverlabel=dict(bgcolor=NAVY, font_color="white", font_family="DM Sans, sans-serif", bordercolor=NAVY),
                      separators=",.", bargap=0.28)
    fig.update_xaxes(showgrid=False, linecolor=LINE, zeroline=False, title=None, tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor="#E8EEF5", zeroline=False, title=None, tickfont=dict(color=MUTED))
    fig.update_traces(selector=dict(type="bar"), marker_line_color="white", marker_line_width=1.5)
    return fig


def mostrar(fig, vacio_msg="Aún no hay datos para este gráfico.", key=None):
    with st.container(border=True):
        if fig is None:
            st.caption(vacio_msg)
        else:
            st.plotly_chart(fig, width="stretch", config=PLOT_CFG, key=key)


def barras_h(d: pd.DataFrame, cat, val, titulo_txt, fmt=",.1f", top=12, color=None, destacar_max=True):
    """Barras horizontales de una sola serie (un solo tono; el mayor se resalta en dorado)."""
    if d is None or d.empty or cat not in d or val not in d:
        return None
    g = d.groupby(cat, as_index=False)[val].sum()
    g = g[g[val] > 0].nlargest(top, val).sort_values(val)
    if g.empty:
        return None
    colores = [color or SERIE] * len(g)
    if destacar_max and len(g) > 2:
        colores[-1] = AMBER
    fig = go.Figure(go.Bar(x=g[val], y=g[cat].astype(str), orientation="h", marker_color=colores, text=g[val],
                           texttemplate="%{text:" + fmt + "}", textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x:" + fmt + "}<extra></extra>"))
    fig.update_layout(title=titulo_txt)
    fig.update_xaxes(visible=False)
    fig = estilo(fig, max(260, 70 + 36 * len(g)))
    fig.update_layout(margin=dict(l=10, r=70, t=56, b=10), showlegend=False, bargap=proporcion_barras(len(g)))
    return fig


def proporcion_barras(n: int) -> float:
    """Pocas barras = barras delgadas (no un bloque que llena todo el gráfico)."""
    return max(0.25, min(0.75, 0.82 - 0.09 * max(1, n)))


def dona(d: pd.DataFrame, cat, val, titulo_txt, centro="", colores: dict | None = None):
    if d is None or d.empty:
        return None
    g = d.groupby(cat, as_index=False)[val].sum()
    g = g[g[val] > 0]
    if g.empty:
        return None
    fig = px.pie(g, names=cat, values=val, hole=0.62, title=titulo_txt, color=cat,
                 color_discrete_map=colores or {}, color_discrete_sequence=PALETA)
    fig.update_traces(textinfo="percent+label", textposition="outside", marker=dict(line=dict(color="white", width=2)),
                      textfont=dict(color=INK))
    if centro:
        fig.add_annotation(text=centro, showarrow=False, font=dict(family="Manrope, sans-serif", size=15, color=NAVY))
    fig = estilo(fig)
    fig.update_layout(showlegend=False)
    return fig


# ============================================================
# Resaltado de celdas (Styler)
# ============================================================
def resaltar(df: pd.DataFrame, dudosas: set[tuple[int, str]] | None = None, pendientes_col: str | None = None,
             vacias_cols: list[str] | None = None):
    """Devuelve un Styler: amarillo intenso = lectura dudosa; amarillo suave = dato manual pendiente (vacío)."""
    dudosas = dudosas or set()
    vacias_cols = vacias_cols or []

    def _f(data):
        estilos = pd.DataFrame("", index=data.index, columns=data.columns)
        for i, idx in enumerate(data.index):
            for c in data.columns:
                v = data.at[idx, c]
                if (i, c) in dudosas:
                    estilos.at[idx, c] = f"background-color: {AMARILLO_DUDA}; color: {INK}; font-weight: 700"
                elif c in vacias_cols and (v is None or (isinstance(v, float) and pd.isna(v)) or (isinstance(v, str) and not v.strip())):
                    estilos.at[idx, c] = f"background-color: {AMARILLO_MANUAL}; color: {INK}"
        return estilos
    return df.style.apply(_f, axis=None)
