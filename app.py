import streamlit as st
import requests
import datetime
import plotly.graph_objects as go
import pandas as pd
import io

# PDF generation via reportlab (stdlib-only alternative to fpdf2)
try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                     Table, TableStyle, HRFlowable)
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    REPORTLAB_OK = True
except ImportError:
    REPORTLAB_OK = False

# ─── PAGE CONFIG ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="VAYU — Live AQI Monitor India",
    page_icon="🍃",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─── CSS ──────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito+Sans:wght@400;600;700;800;900&family=DM+Mono:wght@400;500;600&display=swap');

/* ── RESET ── */
html, body, *, *::before, *::after {
  font-family: 'Nunito Sans', sans-serif !important;
  box-sizing: border-box;
}

/* ── REMOVE STREAMLIT DEFAULT PADDING / HEADER ── */
/* ALL streamlit chrome hidden + full-screen layout */
header[data-testid="stHeader"]              { display:none!important; }
.stApp > header                              { display:none!important; }
div[data-testid="stToolbar"]                { display:none!important; }
div[data-testid="stDecoration"]             { display:none!important; }
#MainMenu                                    { display:none!important; }
footer                                       { display:none!important; }
.stApp > div:first-child                    { margin-top:0!important; padding-top:0!important; }
[data-testid="stAppViewBlockContainer"]      { padding:0!important; max-width:100%!important; }
[data-testid="stAppViewContainer"]           { padding-top:0!important; }
[data-testid="stVerticalBlockSeparator"]     { display:none!important; }
section.main > div                          { padding:0!important; max-width:100%!important; }
/* header already hidden above */

.stApp {
  background: #F4F6FB !important;
  color: #1A202C !important;
}

/* Full-width, zero-padding layout */
.block-container {
  padding: 0 !important;
  max-width: 100% !important;
  width: 100% !important;
}

/* ─────────────────────────────────────────────
   NAVBAR
───────────────────────────────────────────── */
.navbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #FFFFFF;
  border-bottom: 1.5px solid #E2E8F0;
  padding: 0 2.4rem;
  height: 68px;
  width: 100%;
  box-shadow: 0 2px 12px rgba(0,0,0,0.07);
  position: relative;
  z-index: 999;
}
.brand {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}
.brand-icon {
  width: 42px; height: 42px;
  background: linear-gradient(135deg, #1D4ED8, #0EA5E9);
  border-radius: 12px;
  display: flex; align-items: center; justify-content: center;
  font-size: 1.25rem;
  box-shadow: 0 4px 14px rgba(29,78,216,0.35);
  flex-shrink: 0;
}
.brand-name {
  font-size: 1.8rem;
  font-weight: 900;
  color: #1E293B;
  letter-spacing: -0.04em;
  line-height: 1;
}
.brand-tag {
  font-size: 0.68rem;
  font-weight: 700;
  color: #94A3B8;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  margin-top: 2px;
}
.nav-pills {
  display: flex;
  gap: 0.55rem;
  align-items: center;
  flex-wrap: wrap;
}
.np {
  font-size: 0.75rem;
  font-weight: 700;
  padding: 0.32rem 0.9rem;
  border-radius: 99px;
  border: 1.5px solid #E2E8F0;
  color: #64748B;
  background: #F8FAFC;
  letter-spacing: 0.03em;
  white-space: nowrap;
}
.np-live {
  background: #F0FDF4;
  border-color: #86EFAC;
  color: #16A34A;
  display: inline-flex;
  align-items: center;
  gap: 0.38rem;
}
.ldot {
  width: 7px; height: 7px;
  border-radius: 50%;
  background: #22C55E;
  box-shadow: 0 0 6px #22C55E;
  animation: ldotpulse 2s ease infinite;
  flex-shrink: 0;
}
@keyframes ldotpulse { 0%,100%{transform:scale(1);opacity:1;} 50%{transform:scale(0.65);opacity:0.5;} }
@keyframes shimmer_kf { 0%{background-position:0%} 100%{background-position:200%} }

/* ─────────────────────────────────────────────
   HERO BANNER
───────────────────────────────────────────── */
.hero {
  background: linear-gradient(130deg, #1E3A8A 0%, #1D4ED8 50%, #0369A1 100%);
  padding: 3rem 2.4rem 2.8rem;
  position: relative;
  overflow: hidden;
  width: 100%;
}
.hero::before {
  content: '';
  position: absolute; top: -80px; right: -80px;
  width: 400px; height: 400px; border-radius: 50%;
  background: rgba(255,255,255,0.06);
  pointer-events: none;
}
.hero::after {
  content: '';
  position: absolute; bottom: -100px; left: 20%;
  width: 300px; height: 300px; border-radius: 50%;
  background: rgba(255,255,255,0.04);
  pointer-events: none;
}
.hero-eyebrow {
  display: inline-flex; align-items: center; gap: 0.5rem;
  font-size: 0.78rem; font-weight: 700;
  letter-spacing: 0.18em; text-transform: uppercase;
  color: #93C5FD; margin-bottom: 0.9rem;
}
.hero-eyebrow::before { content:''; width:24px; height:2px; background:#60A5FA; border-radius:1px; }
.hero-h1 {
  font-size: 3.3rem; font-weight: 900;
  color: #FFFFFF; letter-spacing: -0.04em; line-height: 1.08;
  margin-bottom: 0.7rem;
}
.hero-p {
  font-size: 1.15rem; font-weight: 400;
  color: #BFDBFE; line-height: 1.75;
  max-width: 600px; margin-bottom: 2rem;
}
.hero-p strong { color: #EFF6FF; font-weight: 700; }
.hchips { display: flex; gap: 0.55rem; flex-wrap: wrap; }
.hchip {
  display: inline-flex; align-items: center; gap: 0.4rem;
  padding: 0.35rem 1rem; border-radius: 99px;
  background: rgba(255,255,255,0.13);
  border: 1px solid rgba(255,255,255,0.25);
  font-size: 0.78rem; font-weight: 700;
  color: #E0F2FE; letter-spacing: 0.02em;
}

/* ─────────────────────────────────────────────
   SEARCH STRIP
───────────────────────────────────────────── */
.search-bar-strip {
  background: #FFFFFF;
  border-bottom: 1.5px solid #E2E8F0;
  padding: 1.1rem 2.4rem;
  width: 100%;
  box-shadow: 0 2px 8px rgba(0,0,0,0.05);
}
.search-bar-label {
  font-size: 0.95rem; font-weight: 800;
  color: #64748B; text-transform: uppercase;
  letter-spacing: 0.1em; margin-bottom: 0.5rem;
  display: flex; align-items: center; gap: 0.4rem;
}

/* ─────────────────────────────────────────────
   AQI SCALE BAR
───────────────────────────────────────────── */
.scale-bar {
  background: #FFFFFF;
  border-bottom: 1.5px solid #E2E8F0;
  padding: 0.7rem 2.4rem;
  width: 100%;
  display: flex; align-items: center; gap: 1.5rem; flex-wrap: wrap;
}
.scale-hdr {
  font-size: 0.72rem; font-weight: 800;
  color: #94A3B8; text-transform: uppercase;
  letter-spacing: 0.12em; padding-right: 1.2rem;
  border-right: 2px solid #E2E8F0; white-space: nowrap;
}
.sc {
  display: flex; align-items: center; gap: 0.45rem;
  font-size: 0.9rem; font-weight: 700; color: #475569;
}
.scd { width: 11px; height: 11px; border-radius: 50%; flex-shrink: 0; }

/* ─────────────────────────────────────────────
   MAIN CONTENT WRAPPER
───────────────────────────────────────────── */
.main-wrap { padding: 1.8rem 2.4rem 3rem; background: #F4F6FB; width: 100%; }

/* ─────────────────────────────────────────────
   CITY RESULT HEADER
───────────────────────────────────────────── */
.city-hdr {
  background: #FFFFFF;
  border: 1.5px solid #E2E8F0;
  border-radius: 18px;
  padding: 1.4rem 2rem;
  margin-bottom: 1.5rem;
  display: flex; align-items: center; gap: 1.3rem;
  box-shadow: 0 2px 14px rgba(0,0,0,0.07);
  position: relative; overflow: hidden;
}
.city-hdr::before {
  content: ''; position: absolute;
  left: 0; top: 0; bottom: 0; width: 5px;
  background: linear-gradient(180deg, #1D4ED8, #0EA5E9);
  border-radius: 5px 0 0 5px;
}
.city-img-box {
  width: 56px; height: 56px; border-radius: 14px; flex-shrink: 0;
  background: linear-gradient(135deg, #EFF6FF, #DBEAFE);
  border: 1.5px solid #BFDBFE;
  display: flex; align-items: center; justify-content: center;
  font-size: 1.8rem;
}
.city-name-big {
  font-size: 2.2rem; font-weight: 900;
  color: #1E293B; letter-spacing: -0.04em; line-height: 1.1;
}
.city-meta {
  font-size: 1rem; color: #94A3B8;
  margin-top: 2px; font-weight: 500;
}
.live-badge {
  display: inline-flex; align-items: center; gap: 0.4rem;
  font-size: 0.82rem; font-weight: 800;
  text-transform: uppercase; letter-spacing: 0.1em;
  padding: 0.22rem 0.7rem; border-radius: 99px;
  background: #F0FDF4; border: 1.5px solid #86EFAC;
  color: #16A34A; margin-top: 0.4rem;
}
.ts-block { margin-left: auto; text-align: right; flex-shrink: 0; }
.ts-top {
  font-size: 0.78rem; color: #94A3B8;
  text-transform: uppercase; letter-spacing: 0.1em; font-weight: 600;
}
.ts-val {
  font-family: 'DM Mono', monospace !important;
  font-size: 1rem; color: #1D4ED8; margin-top: 3px; font-weight: 600;
}

/* ─────────────────────────────────────────────
   WHITE CARD
───────────────────────────────────────────── */
.wcard {
  background: #FFFFFF;
  border: 1.5px solid #E2E8F0; border-radius: 18px;
  padding: 1.6rem 1.8rem; margin-bottom: 1.3rem;
  box-shadow: 0 2px 14px rgba(0,0,0,0.06);
  transition: box-shadow 0.25s, transform 0.25s;
}
.wcard:hover { box-shadow: 0 6px 28px rgba(29,78,216,0.11); transform: translateY(-2px); }

/* ─────────────────────────────────────────────
   SECTION LABEL
───────────────────────────────────────────── */
.slbl {
  font-size: 0.9rem; font-weight: 800;
  letter-spacing: 0.14em; text-transform: uppercase;
  color: #1D4ED8; padding-bottom: 0.7rem; margin-bottom: 1.1rem;
  border-bottom: 2px solid #EFF6FF;
  display: flex; align-items: center; gap: 0.5rem;
}
.slbl::before {
  content: ''; width: 3px; height: 15px;
  background: linear-gradient(180deg, #1D4ED8, #0EA5E9);
  border-radius: 2px; flex-shrink: 0;
}

/* ─────────────────────────────────────────────
   AQI BIG CARD
───────────────────────────────────────────── */
.aqi-card {
  border-radius: 18px; padding: 2rem;
  margin-bottom: 0; position: relative; overflow: hidden;
  box-shadow: 0 4px 22px rgba(0,0,0,0.12);
}
.aqi-live-row {
  display: inline-flex; align-items: center; gap: 0.45rem;
  font-size: 0.88rem; font-weight: 700;
  letter-spacing: 0.08em; text-transform: uppercase;
  margin-bottom: 0.75rem; opacity: 0.9;
}
.aqi-ldot {
  width: 8px; height: 8px; border-radius: 50%;
  animation: ldotpulse 2s ease infinite; flex-shrink: 0;
}
.aqi-num {
  font-size: 5.8rem; font-weight: 900;
  font-family: 'DM Mono', monospace !important;
  line-height: 1; letter-spacing: -0.04em;
}
.aqi-unit { font-size: 0.8rem; font-weight: 600; opacity: 0.7; margin-top: 0.1rem; }
.aqi-qlbl {
  font-size: 0.95rem; font-weight: 700; opacity: 0.75;
  margin-top: 1.2rem; margin-bottom: 0.3rem;
  text-transform: uppercase; letter-spacing: 0.09em;
}
.aqi-qval { font-size: 2.1rem; font-weight: 900; letter-spacing: -0.03em; }
.aqi-badge {
  display: inline-block; padding: 0.45rem 1.5rem; border-radius: 99px;
  font-size: 0.96rem; font-weight: 800; letter-spacing: 0.07em;
  text-transform: uppercase; margin-top: 0.9rem;
}
.pbar-wrap { margin-top: 1.3rem; }
.pbar-labs {
  display: flex; justify-content: space-between;
  font-size: 0.78rem; font-weight: 700; opacity: 0.65; margin-bottom: 0.32rem;
}
.pbar-track {
  height: 9px; border-radius: 99px; position: relative;
  background: linear-gradient(90deg,#22C55E,#A3E635,#EAB308,#F97316,#EF4444,#9333EA);
}
.pbar-tick {
  position: absolute; top: 50%;
  transform: translate(-50%,-50%);
  width: 17px; height: 17px; border-radius: 50%;
  background: #FFFFFF; border: 3px solid rgba(0,0,0,0.45);
  box-shadow: 0 2px 8px rgba(0,0,0,0.3);
}
.pm-row { display: flex; gap: 1.8rem; margin-top: 1.2rem; }
.pm-it { font-size: 0.98rem; font-weight: 700; }
.pm-it span { font-size: 0.78rem; font-weight: 500; opacity: 0.65; }

/* ─────────────────────────────────────────────
   WEATHER TILES
───────────────────────────────────────────── */
.wtile {
  background: linear-gradient(145deg, #F8FAFC, #EFF6FF);
  border: 1.5px solid #E2E8F0; border-radius: 16px;
  padding: 1.2rem 1rem; text-align: center;
  transition: all 0.22s; position: relative; overflow: hidden;
}
.wtile:hover {
  border-color: #BFDBFE;
  background: linear-gradient(145deg,#EFF6FF,#DBEAFE);
  transform: translateY(-3px);
  box-shadow: 0 8px 22px rgba(29,78,216,0.13);
}
.wtile::after {
  content:''; position:absolute; bottom:0; left:20%; right:20%; height:2px;
  background:linear-gradient(90deg,transparent,#1D4ED8,transparent);
  opacity:0; transition:opacity 0.3s; border-radius:2px;
}
.wtile:hover::after { opacity:1; }
.wi { font-size: 1.7rem; display: block; margin-bottom: 0.4rem; }
.wv {
  font-size: 1.7rem; font-weight: 800;
  font-family: 'DM Mono', monospace !important;
  color: #1E293B; display: block; line-height: 1.1;
}
.wl {
  font-size: 0.82rem; font-weight: 700; color: #94A3B8;
  text-transform: uppercase; letter-spacing: 0.1em;
  margin-top: 5px; display: block;
}
.sky-row {
  display: flex; align-items: center; gap: 0.65rem;
  padding: 0.75rem 1.1rem; background: #EFF6FF;
  border: 1px solid #BFDBFE; border-radius: 12px;
  margin-top: 0.9rem; font-size: 0.92rem;
  font-weight: 700; color: #1D4ED8;
}

/* ─────────────────────────────────────────────
   POLLUTANT CARDS
───────────────────────────────────────────── */
.pcard {
  background: #FFFFFF; border: 1.5px solid #E2E8F0;
  border-left: 4px solid #1D4ED8; border-radius: 14px;
  padding: 0.9rem 1rem;
  display: flex; align-items: center; justify-content: space-between;
  box-shadow: 0 1px 8px rgba(0,0,0,0.05);
  transition: all 0.2s; margin-bottom: 0.75rem;
  min-width: 0; overflow: hidden;
}
.pcard:hover { box-shadow: 0 6px 22px rgba(29,78,216,0.11); transform: translateY(-2px); }
.pleft {
  display: flex; align-items: center; gap: 0.65rem;
  flex: 1; min-width: 0;
}
.picon-box {
  width: 42px; height: 42px; border-radius: 11px;
  background: #EFF6FF; border: 1.5px solid #BFDBFE;
  display: flex; align-items: center; justify-content: center;
  font-size: 1.2rem; flex-shrink: 0;
}
.pname {
  font-size: 1rem; font-weight: 800; color: #1E293B;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.pfull {
  font-size: 0.78rem; color: #94A3B8; font-weight: 500; margin-top: 2px;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.pright { text-align: right; flex-shrink: 0; margin-left: 0.5rem; }
.pval {
  font-size: 1.55rem; font-weight: 900;
  font-family: 'DM Mono', monospace !important; line-height: 1;
  white-space: nowrap;
}
.punit { font-size: 0.78rem; color: #94A3B8; font-weight: 600; }
.psi {
  display: inline-block; font-size: 0.76rem; font-weight: 800;
  padding: 0.18rem 0.6rem; border-radius: 99px;
  margin-top: 0.22rem; letter-spacing: 0.04em; text-transform: uppercase;
  white-space: nowrap;
}

/* ─────────────────────────────────────────────
   CHART CARD
───────────────────────────────────────────── */
.chcard {
  background: #FFFFFF; border: 1.5px solid #E2E8F0;
  border-radius: 18px 18px 0 0; /* top rounded only — chart below connects */
  padding: 1.2rem 1.6rem 0.6rem;
  box-shadow: 0 2px 14px rgba(0,0,0,0.06);
  margin-bottom: 0;
}
/* Chart plotly wrapper sits right below .chcard */
[data-testid="stPlotlyChart"] {
  background: #FFFFFF;
  border: 1.5px solid #E2E8F0;
  border-top: none;
  border-radius: 0 0 18px 18px;
  padding: 0 0.5rem 0.5rem;
  margin-bottom: 1.3rem;
  box-shadow: 0 2px 14px rgba(0,0,0,0.06);
  overflow: hidden;
}
.chhdr {
  font-size: 0.92rem; font-weight: 800; letter-spacing: 0.12em;
  text-transform: uppercase; color: #1D4ED8;
  padding-bottom: 0.55rem;
  border-bottom: 2px solid #EFF6FF;
  display: flex; align-items: center; gap: 0.5rem;
  margin-bottom: 0;
}
.chhdr::before {
  content:''; width:3px; height:14px;
  background:linear-gradient(180deg,#1D4ED8,#0EA5E9);
  border-radius:2px; flex-shrink:0;
}

/* ─────────────────────────────────────────────
   TABS
───────────────────────────────────────────── */
.stTabs [data-baseweb='tab-list'] {
  background: #F8FAFC !important;
  border: 1.5px solid #E2E8F0 !important;
  border-radius: 14px !important;
  padding: 0.35rem !important; gap: 0.28rem !important;
}
.stTabs [data-baseweb='tab'] {
  border-radius: 10px !important; color: #64748B !important;
  font-weight: 700 !important; font-size: 1rem !important;
  padding: 0.55rem 1.2rem !important; transition: all 0.2s !important;
}
.stTabs [aria-selected='true'] {
  background: linear-gradient(135deg,#1D4ED8,#0EA5E9) !important;
  color: #FFFFFF !important;
  box-shadow: 0 4px 14px rgba(29,78,216,0.35) !important;
}
.stTabs [data-baseweb='tab-panel'] { padding: 1.3rem 0 0 !important; }

/* ─────────────────────────────────────────────
   HEALTH / REMEDY CARDS
───────────────────────────────────────────── */
.hcard {
  background: #FFF5F5; border: 1px solid #FECACA;
  border-left: 4px solid #EF4444; border-radius: 13px;
  padding: 0.95rem 1.15rem; margin-bottom: 0.6rem;
  font-size: 1.05rem; color: #1E293B; line-height: 1.7; transition: all 0.2s;
}
.hcard:hover { background: #FEE2E2; transform: translateX(5px); }

.rcard {
  background: #F0FDF4; border: 1px solid #BBF7D0;
  border-left: 4px solid #22C55E; border-radius: 13px;
  padding: 0.95rem 1.15rem; margin-bottom: 0.6rem;
  font-size: 1.05rem; color: #1E293B; line-height: 1.7; transition: all 0.2s;
}
.rcard:hover { background: #DCFCE7; transform: translateX(5px); }

/* ─────────────────────────────────────────────
   AGE CARDS
───────────────────────────────────────────── */
.acard {
  background: #FFFFFF; border: 1.5px solid #E2E8F0; border-radius: 18px;
  padding: 1.5rem; text-align: center; height: 100%;
  transition: all 0.28s; position: relative; overflow: hidden;
}
.acard::before {
  content:''; position:absolute; top:0; left:0; right:0; height:3px;
  background:linear-gradient(90deg,#1D4ED8,#0EA5E9); opacity:0; transition:opacity 0.3s;
}
.acard:hover { border-color:#BFDBFE; box-shadow:0 8px 28px rgba(29,78,216,0.13); transform:translateY(-4px); }
.acard:hover::before { opacity:1; }
.a-ico { font-size: 2.3rem; display: block; margin-bottom: 0.55rem; }
.a-ttl { font-size: 0.95rem; font-weight: 800; color: #1E293B; margin-bottom: 0.5rem; }
.a-pill {
  display: inline-block; font-size: 0.75rem; font-weight: 800;
  padding: 0.26rem 0.85rem; border-radius: 99px;
  text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 0.6rem;
}
.a-desc { font-size: 0.83rem; color: #64748B; line-height: 1.6; }

/* ─────────────────────────────────────────────
   STREAMLIT WIDGET OVERRIDES
───────────────────────────────────────────── */
div[data-testid='stTextInput'] input {
  background: #FFFFFF !important;
  border: 1.5px solid #CBD5E1 !important;
  border-radius: 12px !important; color: #1E293B !important;
  font-size: 1.15rem !important; padding: 0.88rem 1.2rem !important;
  font-weight: 600 !important;
  box-shadow: 0 1px 5px rgba(0,0,0,0.06) !important;
  transition: all 0.2s !important;
}
div[data-testid='stTextInput'] input:focus {
  border-color: #1D4ED8 !important;
  box-shadow: 0 0 0 3px rgba(29,78,216,0.16) !important;
}
div[data-testid='stTextInput'] input::placeholder {
  color: #94A3B8 !important; font-weight: 500 !important;
}
/* Force light backgrounds everywhere */
[data-testid="stAppViewContainer"],
[data-testid="stAppViewBlockContainer"],
[data-testid="stMain"],
.main, .reportview-container {
  background: #F4F6FB !important;
}
/* Remove dark mode override */
@media (prefers-color-scheme: dark) {
  [data-testid="stAppViewContainer"] { background: #F4F6FB !important; }
  .stApp { background: #F4F6FB !important; }
}

/* ── FORCE LIGHT BACKGROUNDS EVERYWHERE ── */
[data-testid="stAppViewContainer"],
[data-testid="stAppViewBlockContainer"],
[data-testid="stMain"],
.main, .reportview-container, section.main {
  background: #F4F6FB !important;
}
@media (prefers-color-scheme: dark) {
  .stApp                              { background: #F4F6FB !important; color: #1A202C !important; }
  [data-testid="stAppViewContainer"]  { background: #F4F6FB !important; }
}

div[data-testid='stTextInput'] label {
  font-size: 1rem !important;
  font-weight: 700 !important;
  color: #334155 !important;
  margin-bottom: 0.35rem !important;
}
/* collapsed label = zero height, zero space */
div[data-testid='stTextInput'] label:empty,
div[data-testid='stTextInput'] > div:first-child label { 
  visibility: hidden !important;
  height: 0 !important;
  min-height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  line-height: 0 !important;
}

.stButton > button {
  background: linear-gradient(135deg, #1D4ED8, #1E40AF) !important;
  color: #FFFFFF !important; border: none !important;
  border-radius: 12px !important; font-weight: 800 !important;
  font-size: 1rem !important; padding: 0.8rem 1.6rem !important;
  width: 100% !important; letter-spacing: 0.02em !important;
  box-shadow: 0 4px 18px rgba(29,78,216,0.42) !important;
  transition: all 0.2s !important;
}
.stButton > button:hover {
  background: linear-gradient(135deg, #1E40AF, #1E3A8A) !important;
  box-shadow: 0 6px 26px rgba(29,78,216,0.56) !important;
  transform: translateY(-1px) !important;
}
/* PDF download button — green accent */
div[data-testid="stDownloadButton"] > button {
  background: linear-gradient(135deg, #16A34A, #15803D) !important;
  color: #FFFFFF !important; border: none !important;
  border-radius: 12px !important; font-weight: 800 !important;
  font-size: 1rem !important; padding: 0.8rem 1.6rem !important;
  width: 100% !important; letter-spacing: 0.02em !important;
  box-shadow: 0 4px 18px rgba(22,163,74,0.42) !important;
  transition: all 0.2s !important;
}
div[data-testid="stDownloadButton"] > button:hover {
  background: linear-gradient(135deg, #15803D, #14532D) !important;
  box-shadow: 0 6px 26px rgba(22,163,74,0.56) !important;
  transform: translateY(-1px) !important;
}

section[data-testid='stSidebar'] {
  background: #FFFFFF !important;
  border-right: 1.5px solid #E2E8F0 !important;
}
section[data-testid='stSidebar'] * { color: #1E293B !important; }
section[data-testid='stSidebar'] div[data-testid='stTextInput'] input {
  background: #F8FAFC !important;
}
div[data-testid='stInfo'] {
  background: #EFF6FF !important; border: 1px solid #BFDBFE !important;
  border-radius: 12px !important; color: #1D4ED8 !important;
  font-size: 0.9rem !important;
}
div[data-testid='stDataFrame'] {
  border-radius: 14px !important; border: 1.5px solid #E2E8F0 !important;
  overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.05) !important;
}
hr { border-color: #E2E8F0 !important; }
::-webkit-scrollbar { width: 5px; }
::-webkit-scrollbar-track { background: #F8FAFC; }
::-webkit-scrollbar-thumb { background: #CBD5E1; border-radius: 3px; }

/* ─────────────────────────────────────────────
   ANIMATIONS
───────────────────────────────────────────── */
@keyframes fadeUp {
  from { opacity: 0; transform: translateY(16px); }
  to   { opacity: 1; transform: translateY(0); }
}
.fu  { animation: fadeUp 0.5s cubic-bezier(0.4,0,0.2,1) both; }
.d1  { animation-delay: 0.08s; }
.d2  { animation-delay: 0.16s; }
.d3  { animation-delay: 0.24s; }

/* ─────────────────────────────────────────────
   SUPPRESS STREAMLIT COLUMN GAPS IN SEARCH
───────────────────────────────────────────── */
/* Remove default top margin on Streamlit element containers */
div[data-testid="stVerticalBlock"] > div:has(div[data-testid="stTextInput"]) {
  margin-top: 0 !important;
  padding-top: 0 !important;
}
/* Remove the gap Streamlit adds between st.markdown and st.columns */
div[data-testid="column"] > div[data-testid="stVerticalBlock"] {
  gap: 0 !important;
}
/* Ensure columns in search sit flush */
div[data-testid="stHorizontalBlock"] {
  gap: 0.75rem !important;
  align-items: flex-end !important;
}

/* kill Streamlit element top margin that causes phantom blank boxes */
div[data-testid="stVerticalBlock"] > div.element-container:first-child {
  margin-top: 0 !important;
}
div[data-testid="stVerticalBlock"] > div.element-container {
  margin-top: 0 !important;
}
/* kill the white gap that appears between markdown divs and st.columns */
div.stMarkdown + div[data-testid="stHorizontalBlock"] { margin-top: 0 !important; }
div[data-testid="stHorizontalBlock"] { margin-top: 0 !important; }

/* ─────────────────────────────────────────────
   FOOTER
───────────────────────────────────────────── */
.footer {
  text-align: center; padding: 2rem 2.4rem;
  border-top: 1.5px solid #E2E8F0; background: #FFFFFF;
  color: #94A3B8; font-size: 0.82rem; line-height: 2;
  margin-top: 2rem;
}
.footer .hl { color: #1D4ED8; font-weight: 800; }
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════
# CONSTANTS — CPCB AQI BREAKPOINTS
# ═══════════════════════════════════════════════════════════════════════════
BREAKPOINTS = {
    "pm2_5": [(0,30,0,50),(30,60,51,100),(60,90,101,200),(90,120,201,300),(120,250,301,400),(250,380,401,500)],
    "pm10":  [(0,50,0,50),(50,100,51,100),(100,250,101,200),(250,350,201,300),(350,430,301,400),(430,600,401,500)],
    "no2":   [(0,40,0,50),(40,80,51,100),(80,180,101,200),(180,280,201,300),(280,400,301,400),(400,800,401,500)],
    "so2":   [(0,40,0,50),(40,80,51,100),(80,380,101,200),(380,800,201,300),(800,1600,301,400),(1600,2100,401,500)],
    "co":    [(0,1,0,50),(1,2,51,100),(2,10,101,200),(10,17,201,300),(17,34,301,400),(34,46,401,500)],
    "o3":    [(0,50,0,50),(50,100,51,100),(100,168,101,200),(168,208,201,300),(208,748,301,400),(748,1000,401,500)],
    "nh3":   [(0,200,0,50),(200,400,51,100),(400,800,101,200),(800,1200,201,300),(1200,1800,301,400),(1800,2400,401,500)],
}

AQI_CATEGORIES = [
    (0,   50,  "Good",         "#16A34A", "😊"),
    (51,  100, "Satisfactory", "#65A30D", "🙂"),
    (101, 200, "Moderate",     "#CA8A04", "😐"),
    (201, 300, "Poor",         "#EA580C", "😷"),
    (301, 400, "Very Poor",    "#DC2626", "🤢"),
    (401, 500, "Severe",       "#7C3AED", "☠️"),
]

POLLUTANT_META = {
    "pm2_5": ("PM2.5",  "µg/m³", "🌫️",  "Particulate Matter 2.5"),
    "pm10":  ("PM10",   "µg/m³", "💨",   "Particulate Matter 10"),
    "no2":   ("NO₂",    "µg/m³", "🏭",   "Nitrogen Dioxide"),
    "so2":   ("SO₂",    "µg/m³", "⚗️",   "Sulfur Dioxide"),
    "co":    ("CO",     "mg/m³", "🚗",   "Carbon Monoxide"),
    "o3":    ("O₃",     "µg/m³", "☀️",   "Ozone"),
    "nh3":   ("NH₃",    "µg/m³", "🌾",   "Ammonia"),
}

# ═══════════════════════════════════════════════════════════════════════════
# AQI ENGINE
# ═══════════════════════════════════════════════════════════════════════════
def sub_index(pollutant, concentration):
    for (cl, ch, il, ih) in BREAKPOINTS[pollutant]:
        if cl <= concentration <= ch:
            return round(((ih - il) / (ch - cl)) * (concentration - cl) + il)
    if concentration > BREAKPOINTS[pollutant][-1][1]:
        return 500
    return 0

def calculate_aqi(pollutants: dict):
    sub_indices = {}
    for key, conc in pollutants.items():
        if key in BREAKPOINTS and conc is not None:
            sub_indices[key] = sub_index(key, conc)
    if not sub_indices:
        return None, {}
    return max(sub_indices.values()), sub_indices

def get_aqi_category(aqi):
    for lo, hi, label, color, emoji in AQI_CATEGORIES:
        if lo <= aqi <= hi:
            return label, color, emoji
    return "Severe", "#7C3AED", "☠️"

# ═══════════════════════════════════════════════════════════════════════════
# API LAYER
# ═══════════════════════════════════════════════════════════════════════════
def fetch_air_quality(city: str, api_key: str):
    geo = requests.get(
        f"http://api.openweathermap.org/geo/1.0/direct?q={city}&limit=1&appid={api_key}",
        timeout=10).json()
    if not geo:
        return None, None, "City not found. Please check the spelling."
    lat, lon = geo[0]["lat"], geo[0]["lon"]
    country = geo[0].get("country", "")
    state   = geo[0].get("state", "")
    aq  = requests.get(f"http://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={api_key}", timeout=10).json()
    wx  = requests.get(f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={api_key}&units=metric", timeout=10).json()
    fc  = requests.get(f"https://api.openweathermap.org/data/2.5/air_pollution/forecast?lat={lat}&lon={lon}&appid={api_key}", timeout=10).json()
    return {"aq": aq, "wx": wx, "fc": fc, "country": country, "state": state}, None, None

def parse_pollutants(data):
    comp = data["aq"]["list"][0]["components"]
    return {
        "pm2_5": comp.get("pm2_5"),
        "pm10":  comp.get("pm10"),
        "no2":   comp.get("no2"),
        "so2":   comp.get("so2"),
        "co":    round(comp.get("co", 0) / 1000, 3),
        "o3":    comp.get("o3"),
        "nh3":   comp.get("nh3"),
    }

def parse_weather(wx_data):
    return {
        "temp":     wx_data.get("main", {}).get("temp"),
        "humidity": wx_data.get("main", {}).get("humidity"),
        "wind":     wx_data.get("wind", {}).get("speed"),
        "pressure": wx_data.get("main", {}).get("pressure"),
        "desc":     wx_data.get("weather", [{}])[0].get("description", "").title(),
    }

def parse_forecast(fc_data):
    rows = []
    for item in fc_data.get("list", []):
        dt   = datetime.datetime.fromtimestamp(item["dt"])
        comp = item["components"]
        p = {
            "pm2_5": comp.get("pm2_5"), "pm10": comp.get("pm10"),
            "no2":   comp.get("no2"),   "so2":  comp.get("so2"),
            "co":    round(comp.get("co", 0) / 1000, 3),
            "o3":    comp.get("o3"),    "nh3":  comp.get("nh3"),
        }
        aqi, _ = calculate_aqi(p)
        rows.append({"datetime": dt, "aqi": aqi})
    return pd.DataFrame(rows)

# ═══════════════════════════════════════════════════════════════════════════
# CONTENT DATABASES
# ═══════════════════════════════════════════════════════════════════════════
IMPACTS = {
    "Good":         ["🌿 Air quality poses little or no risk to the general population.","🏃 Ideal conditions for all outdoor activities including sports and exercise.","🌸 Excellent for individuals with respiratory conditions to enjoy fresh air."],
    "Satisfactory": ["😮‍💨 Unusually sensitive individuals may experience minor discomfort.","🤧 Very few people may face mild irritation during prolonged outdoor exertion.","🏫 Children and elderly may notice slight throat or eye irritation."],
    "Moderate":     ["😷 People with heart or lung disease, elderly and children may experience health effects.","🫁 Long-term exposure may aggravate asthma and other respiratory diseases.","🚸 Sensitive groups should limit prolonged outdoor exertion.","🧠 Possible headaches and fatigue in sensitive individuals."],
    "Poor":         ["🏥 Everyone may begin to experience health effects; sensitive groups at serious risk.","🫁 Lung inflammation and aggravation of existing asthma conditions.","❤️ Increased risk of cardiovascular and pulmonary disorders.","🧒 Children's lung development may be hampered with sustained exposure.","👁️ Significant eye, nose, and throat irritation for most people."],
    "Very Poor":    ["🚨 Health warnings of emergency conditions — entire population is at serious risk.","🫀 High risk of heart attack and stroke for the elderly.","🫁 Severe respiratory distress, particularly for asthma patients.","🧠 Neurological effects including dizziness, confusion, and cognitive decline.","🚑 People with pre-existing conditions should seek immediate medical attention."],
    "Severe":       ["☠️ Hazardous — serious aggravation of heart and lung disease for everyone.","🏥 Emergency health impacts expected across the population.","🧒 Children, elderly, and those with health conditions face life-threatening risks.","🫁 Permanent lung damage possible with prolonged exposure.","🚨 State of environmental emergency — stay indoors with all windows closed."],
}

REMEDIES = {
    "Good":         ["✅ Enjoy outdoor activities freely — nature walks, cycling, and sports.","🌱 Plant trees and maintain green spaces to sustain air quality.","♻️ Continue eco-friendly habits: carpooling, recycling, reducing waste.","📊 Monitor AQI regularly to stay informed of any changes."],
    "Satisfactory": ["🚌 Use public transport or cycle to reduce vehicular emissions.","🌿 Keep indoor plants (Spider Plant, Peace Lily) to purify indoor air.","🪟 Open windows in the morning to ventilate your home.","💧 Stay well-hydrated to help your body flush out pollutants."],
    "Moderate":     ["😷 Wear N95/N99 masks during prolonged outdoor activities.","🏃 Reschedule outdoor exercise to early morning or late evening.","🏠 Use air purifiers with HEPA filters indoors.","🚗 Avoid idling vehicles; switch off engines when stationary.","🍃 Eat antioxidant-rich foods (turmeric, ginger, berries) to boost immunity."],
    "Poor":         ["🏠 Limit outdoor exposure; stay indoors as much as possible.","😷 Wear certified N95/N99 respirators when going outside.","🌬️ Use HEPA air purifiers in every room, especially bedrooms.","🚪 Seal gaps in doors and windows to minimize pollutant infiltration.","🏥 Consult a doctor if experiencing breathing difficulties."],
    "Very Poor":    ["🏠 Stay indoors; avoid all non-essential outdoor activities.","😷 Double-mask (N99 + surgical mask) if venturing outside is unavoidable.","🚨 Keep emergency inhalers and medication ready at all times.","📞 Check on elderly neighbors and family members regularly.","🌬️ Run air purifiers continuously; change filters every 2 weeks."],
    "Severe":       ["🚨 EMERGENCY: Stay indoors and seal all openings. Do NOT go outside.","😷 Wear N99/P100 respirators if outdoor exposure is unavoidable.","🏥 Ensure all family members with health conditions have emergency plans.","🌬️ Run industrial-grade air purifiers; keep windows shut.","📱 Follow government and IMD advisories and alerts closely."],
}

AGE_RISKS = {
    "Good":         {"children":("Low","#16A34A","Normal outdoor play is perfectly safe."),"adults":("Low","#16A34A","No restrictions on daily activities."),"elderly":("Low","#16A34A","Safe for all outdoor activities."),"patients":("Low","#16A34A","Minimal risk; routine medication sufficient.")},
    "Satisfactory": {"children":("Low","#65A30D","Safe; monitor for unusual irritation."),"adults":("Low","#65A30D","No significant concerns."),"elderly":("Low–Moderate","#CA8A04","Limit extremely strenuous exertion."),"patients":("Low–Moderate","#CA8A04","Carry prescribed medications as precaution.")},
    "Moderate":     {"children":("Moderate","#CA8A04","Limit prolonged strenuous outdoor games."),"adults":("Low–Moderate","#CA8A04","Continue normal activities with awareness."),"elderly":("Moderate","#CA8A04","Reduce outdoor activities; prefer morning walks before 7 AM."),"patients":("High","#EA580C","Asthmatics and cardiac patients stay prepared.")},
    "Poor":         {"children":("High","#EA580C","Avoid outdoor sports; wear masks outside."),"adults":("Moderate","#CA8A04","Wear N95 masks; avoid peak traffic hours."),"elderly":("High","#EA580C","Strongly advised to stay indoors."),"patients":("Very High","#DC2626","Immediate precaution; consult doctor.")},
    "Very Poor":    {"children":("Very High","#DC2626","Must stay indoors; outdoor activities suspended."),"adults":("High","#EA580C","Avoid all non-essential outdoor trips."),"elderly":("Very High","#DC2626","Critical — stay indoors; arrange home support."),"patients":("Critical","#7C3AED","Emergency precautions; medical supervision.")},
    "Severe":       {"children":("Critical","#7C3AED","Life-threatening — stay in sealed indoor space."),"adults":("Very High","#DC2626","Extreme health risk; avoid all outdoor exposure."),"elderly":("Critical","#7C3AED","Emergency — consider hospitalisation."),"patients":("Critical","#7C3AED","HAZARD — full medical supervision required.")},
}

# ═══════════════════════════════════════════════════════════════════════════
# PLOTLY CHARTS — clean light theme
# ═══════════════════════════════════════════════════════════════════════════
# Base layout (NO bgcolor here — each chart sets it directly to avoid duplicate kwarg error)
LO_FONT   = dict(family="Nunito Sans", color="#64748B")
LO_MARGIN = dict(l=20, r=20, t=20, b=20)

def gauge_chart(aqi):
    cat, color, emoji = get_aqi_category(aqi)
    # Vivid colour steps matching Image 2 reference
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=aqi,
        number={
            "font": {"size": 64, "family": "DM Mono", "color": color},
            "suffix": "",
        },
        gauge={
            "axis": {
                "range": [0, 500],
                "tickwidth": 1.5,
                "tickcolor": "#94A3B8",
                "tickvals": [0, 50, 100, 200, 300, 400, 500],
                "ticktext": ["0", "50", "100", "200", "300", "400", "500"],
                "tickfont": {"color": "#64748B", "size": 13},
            },
            "bar": {"color": color, "thickness": 0.28},
            "bgcolor": "#F8FAFC",
            "borderwidth": 0,
            # Vivid solid colour bands — like Image 2
            "steps": [
                {"range": [0,   50],  "color": "#86EFAC"},   # Good — green
                {"range": [50,  100], "color": "#BEF264"},   # Satisfactory — lime
                {"range": [100, 200], "color": "#FDE047"},   # Moderate — yellow
                {"range": [200, 300], "color": "#FB923C"},   # Poor — orange
                {"range": [300, 400], "color": "#F87171"},   # Very Poor — red
                {"range": [400, 500], "color": "#C084FC"},   # Severe — purple
            ],
            "threshold": {
                "line": {"color": "#1E293B", "width": 5},
                "thickness": 0.88,
                "value": aqi,
            },
        },
        title={
            "text": f"<b>{emoji} {cat}</b>",
            "font": {"size": 24, "family": "Nunito Sans", "color": color},
        },
    ))
    fig.update_layout(
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font=LO_FONT,
        margin=dict(l=30, r=30, t=50, b=10),
        height=340,
        annotations=[{
            "text": f"<b></b>",
            "x": 0.5, "y": 0.18,
            "xref": "paper", "yref": "paper",
            "showarrow": False,
            "font": {"size": 16, "color": color, "family": "Nunito Sans"},
            "align": "center",
        }],
    )
    return fig

def sub_index_bar(sub_indices):
    labels = [POLLUTANT_META[k][0] for k in sub_indices]
    values = list(sub_indices.values())
    colors = [get_aqi_category(v)[1] for v in values]
    fig = go.Figure(go.Bar(
        x=labels, y=values, marker_color=colors, marker_line_width=0,
        text=values, textposition="outside",
        textfont=dict(family="DM Mono", size=13, color="#1E293B"),
    ))
    fig.add_hline(y=100, line_dash="dot", line_color="#CA8A04",
                  annotation_text="Moderate Threshold", annotation_font_color="#CA8A04",
                  annotation_font_size=11)
    fig.add_hline(y=200, line_dash="dot", line_color="#EA580C",
                  annotation_text="Poor Threshold", annotation_font_color="#EA580C",
                  annotation_font_size=11)
    fig.update_layout(
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font=LO_FONT, margin=LO_MARGIN, height=300,
        yaxis=dict(range=[0,540], gridcolor="#F1F5F9",
                   title="Sub-Index Value", title_font=dict(size=12, color="#94A3B8")),
        xaxis=dict(tickfont=dict(family="Nunito Sans", size=13, color="#475569")),
    )
    return fig

def trend_chart(df: pd.DataFrame):
    df["color"] = df["aqi"].apply(lambda x: get_aqi_category(x)[1])
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["datetime"], y=df["aqi"],
        mode="lines+markers",
        line=dict(color="#1D4ED8", width=2.5),
        marker=dict(color=df["color"], size=8, line=dict(width=2, color="#FFFFFF")),
        fill="tozeroy", fillcolor="rgba(29,78,216,0.07)",
        hovertemplate="<b>%{x|%d %b %H:%M}</b><br>AQI: %{y}<extra></extra>",
    ))
    for lo, hi, label, color, _ in AQI_CATEGORIES:
        fig.add_hrect(y0=lo, y1=hi, fillcolor=color, opacity=0.04, line_width=0)
    fig.update_layout(
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font=LO_FONT, margin=LO_MARGIN, height=300,
        xaxis=dict(gridcolor="#F1F5F9"),
        yaxis=dict(range=[0,520], gridcolor="#F1F5F9",
                   title="AQI Value", title_font=dict(size=12, color="#94A3B8")),
    )
    return fig

def pollutant_radar(pollutants):
    cats  = [POLLUTANT_META[k][0] for k in pollutants]
    maxv  = {"pm2_5":250,"pm10":430,"no2":400,"so2":1600,"co":34,"o3":748,"nh3":1800}
    vals  = [min(100, round(pollutants[k]/maxv[k]*100, 1)) for k in pollutants]
    cats += [cats[0]]; vals += [vals[0]]
    fig   = go.Figure(go.Scatterpolar(
        r=vals, theta=cats, fill="toself",
        fillcolor="rgba(29,78,216,0.10)",
        line=dict(color="#1D4ED8", width=2.5),
        marker=dict(color="#3B82F6", size=8, line=dict(color="#FFFFFF", width=2)),
    ))
    fig.update_layout(
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font=LO_FONT, margin=LO_MARGIN, height=310,
        polar=dict(
            bgcolor="#F8FAFC",
            radialaxis=dict(visible=True, range=[0,100], gridcolor="#E2E8F0",
                            tickfont=dict(size=10, color="#94A3B8"), ticksuffix="%"),
            angularaxis=dict(gridcolor="#E2E8F0",
                             tickfont=dict(family="Nunito Sans", size=12, color="#475569")),
        ),
    )
    return fig


# ═══════════════════════════════════════════════════════════════════════════
# PDF REPORT GENERATION
# ═══════════════════════════════════════════════════════════════════════════
def generate_pdf_report(city, aqi, category, color_hex, pollutants, sub_indices,
                         weather, impacts, remedies):
    """Generate a professional AQI PDF report using ReportLab."""
    if not REPORTLAB_OK:
        return None

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm,
        title=f"VAYU AQI Report — {city.title()}",
    )

    styles = getSampleStyleSheet()
    W = A4[0] - 4*cm   # content width

    # Custom styles
    title_style = ParagraphStyle("VTitle", parent=styles["Title"],
        fontSize=22, textColor=colors.HexColor("#1D4ED8"),
        spaceAfter=4, alignment=TA_CENTER, fontName="Helvetica-Bold")
    sub_style  = ParagraphStyle("VSub", parent=styles["Normal"],
        fontSize=11, textColor=colors.HexColor("#64748B"),
        spaceAfter=12, alignment=TA_CENTER)
    h2_style   = ParagraphStyle("VH2", parent=styles["Normal"],
        fontSize=14, textColor=colors.HexColor("#1D4ED8"),
        spaceBefore=16, spaceAfter=6, fontName="Helvetica-Bold")
    body_style = ParagraphStyle("VBody", parent=styles["Normal"],
        fontSize=10, textColor=colors.HexColor("#334155"),
        spaceAfter=4, leading=15)
    bullet_style = ParagraphStyle("VBullet", parent=styles["Normal"],
        fontSize=10, textColor=colors.HexColor("#334155"),
        spaceAfter=4, leading=15, leftIndent=12, bulletIndent=0)

    # Category colour
    try:
        cat_color = colors.HexColor(color_hex)
    except Exception:
        cat_color = colors.HexColor("#CA8A04")

    story = []

    # ── Header ──────────────────────────────────────────────────────────
    story.append(Paragraph("🍃 VAYU — Air Quality Intelligence", title_style))
    story.append(Paragraph("Real-Time AQI Report | India CPCB Standard", sub_style))
    story.append(HRFlowable(width=W, thickness=2, color=colors.HexColor("#1D4ED8"),
                             spaceAfter=12))

    # ── City & AQI summary ───────────────────────────────────────────────
    story.append(Paragraph(f"City: {city.title()}", h2_style))
    story.append(Paragraph(
        f"Generated: {datetime.datetime.now().strftime('%d %B %Y, %H:%M IST')}", body_style))

    aqi_data = [
        ["AQI Value", "Category", "Temperature", "Humidity", "Wind", "Pressure"],
        [str(aqi), category,
         f"{weather.get('temp', '-')} °C",
         f"{weather.get('humidity', '-')} %",
         f"{weather.get('wind', '-')} m/s",
         f"{weather.get('pressure', '-')} hPa"],
    ]
    aqi_table = Table(aqi_data, colWidths=[W/6]*6)
    aqi_table.setStyle(TableStyle([
        ("BACKGROUND",   (0,0), (-1,0), colors.HexColor("#1D4ED8")),
        ("TEXTCOLOR",    (0,0), (-1,0), colors.white),
        ("FONTNAME",     (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",     (0,0), (-1,0), 10),
        ("BACKGROUND",   (0,1), (-1,1), colors.HexColor("#EFF6FF")),
        ("TEXTCOLOR",    (0,1), (-1,1), colors.HexColor("#1E293B")),
        ("FONTNAME",     (0,1), (-1,1), "Helvetica-Bold"),
        ("FONTSIZE",     (0,1), (-1,1), 11),
        ("ALIGN",        (0,0), (-1,-1), "CENTER"),
        ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
        ("ROWBACKGROUNDS",(0,0),(-1,-1),[colors.HexColor("#1D4ED8"), colors.HexColor("#EFF6FF")]),
        ("GRID",         (0,0), (-1,-1), 0.5, colors.HexColor("#BFDBFE")),
        ("ROWHEIGHT",    (0,0), (-1,-1), 22),
        ("TOPPADDING",   (0,0), (-1,-1), 6),
        ("BOTTOMPADDING",(0,0), (-1,-1), 6),
    ]))
    story.append(aqi_table)
    story.append(Spacer(1, 14))

    # ── Pollutant table ──────────────────────────────────────────────────
    story.append(Paragraph("Pollutant Concentrations & Sub-Indices", h2_style))
    POLL_LABELS = {
        "pm2_5": ("PM2.5",  "µg/m³"),
        "pm10":  ("PM10",   "µg/m³"),
        "no2":   ("NO2",    "µg/m³"),
        "so2":   ("SO2",    "µg/m³"),
        "co":    ("CO",     "mg/m³"),
        "o3":    ("O3",     "µg/m³"),
        "nh3":   ("NH3",    "µg/m³"),
    }
    poll_rows = [["Pollutant", "Concentration", "Unit", "Sub-Index (SI)"]]
    for k, v in pollutants.items():
        lbl, unit = POLL_LABELS.get(k, (k, "-"))
        si = sub_indices.get(k, "-")
        poll_rows.append([lbl, str(round(v, 3) if v else "-"), unit, str(si)])

    poll_table = Table(poll_rows, colWidths=[W*0.28, W*0.25, W*0.22, W*0.25])
    poll_table.setStyle(TableStyle([
        ("BACKGROUND",   (0,0), (-1,0), colors.HexColor("#1E293B")),
        ("TEXTCOLOR",    (0,0), (-1,0), colors.white),
        ("FONTNAME",     (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",     (0,0), (-1,0), 10),
        ("ALIGN",        (0,0), (-1,-1), "CENTER"),
        ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white, colors.HexColor("#F8FAFC")]),
        ("GRID",         (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ("ROWHEIGHT",    (0,0), (-1,-1), 20),
        ("TOPPADDING",   (0,0), (-1,-1), 5),
        ("BOTTOMPADDING",(0,0), (-1,-1), 5),
    ]))
    story.append(poll_table)
    story.append(Spacer(1, 14))

    # ── Health impacts ───────────────────────────────────────────────────
    story.append(HRFlowable(width=W, thickness=1, color=colors.HexColor("#E2E8F0"),
                             spaceAfter=10))
    story.append(Paragraph(f"Health Impacts — {category} AQI", h2_style))
    for imp in impacts:
        # strip emoji for PDF compatibility
        clean = imp.encode("ascii", "ignore").decode()
        story.append(Paragraph(f"• {clean.strip()}", bullet_style))

    story.append(Spacer(1, 10))

    # ── Remedies ─────────────────────────────────────────────────────────
    story.append(Paragraph(f"Recommended Precautions — {category} AQI", h2_style))
    for rem in remedies:
        clean = rem.encode("ascii", "ignore").decode()
        story.append(Paragraph(f"• {clean.strip()}", bullet_style))

    story.append(Spacer(1, 14))

    # ── CPCB classification reference table ──────────────────────────────
    story.append(HRFlowable(width=W, thickness=1, color=colors.HexColor("#E2E8F0"),
                             spaceAfter=10))
    story.append(Paragraph("CPCB AQI Classification Reference", h2_style))
    cpcb = [
        ["AQI Range", "Category",    "Health Implication"],
        ["0 – 50",    "Good",         "Minimal impact on health"],
        ["51 – 100",  "Satisfactory", "Minor discomfort to sensitive people"],
        ["101 – 200", "Moderate",     "Discomfort to lung/heart patients"],
        ["201 – 300", "Poor",         "Discomfort on prolonged exposure"],
        ["301 – 400", "Very Poor",    "Respiratory illness risk"],
        ["401 – 500", "Severe",       "Serious health effects for all"],
    ]
    cpcb_colors = [
        colors.HexColor("#1E293B"),
        colors.HexColor("#16A34A"),
        colors.HexColor("#65A30D"),
        colors.HexColor("#CA8A04"),
        colors.HexColor("#EA580C"),
        colors.HexColor("#DC2626"),
        colors.HexColor("#7C3AED"),
    ]
    cpcb_table = Table(cpcb, colWidths=[W*0.22, W*0.22, W*0.56])
    cpcb_style_cmds = [
        ("BACKGROUND",  (0,0), (-1,0), colors.HexColor("#1E293B")),
        ("TEXTCOLOR",   (0,0), (-1,0), colors.white),
        ("FONTNAME",    (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",    (0,0), (-1,-1), 9),
        ("ALIGN",       (0,0), (-1,-1), "CENTER"),
        ("VALIGN",      (0,0), (-1,-1), "MIDDLE"),
        ("GRID",        (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ("ROWHEIGHT",   (0,0), (-1,-1), 18),
        ("TOPPADDING",  (0,0), (-1,-1), 4),
        ("BOTTOMPADDING",(0,0),(-1,-1), 4),
    ]
    for i, cat_col in enumerate(cpcb_colors[1:], start=1):
        cpcb_style_cmds.append(("BACKGROUND", (0,i), (1,i),
                                  colors.Color(cat_col.red, cat_col.green, cat_col.blue, alpha=0.18)))
        cpcb_style_cmds.append(("TEXTCOLOR",  (0,i), (1,i), cat_col))
        cpcb_style_cmds.append(("FONTNAME",   (0,i), (1,i), "Helvetica-Bold"))
    cpcb_table.setStyle(TableStyle(cpcb_style_cmds))
    story.append(cpcb_table)
    story.append(Spacer(1, 16))

    # ── Footer ───────────────────────────────────────────────────────────
    story.append(HRFlowable(width=W, thickness=1, color=colors.HexColor("#E2E8F0"),
                             spaceAfter=8))
    story.append(Paragraph(
        "Generated by VAYU — Real-Time AQI Intelligence Platform | "
        "India CPCB Standard | Data from OpenWeatherMap | "
        "For informational purposes only.",
        ParagraphStyle("footer", parent=styles["Normal"],
                       fontSize=8, textColor=colors.HexColor("#94A3B8"),
                       alignment=TA_CENTER)
    ))

    doc.build(story)
    buf.seek(0)
    return buf.read()

# ═══════════════════════════════════════════════════════════════════════════
# SESSION STATE
# ═══════════════════════════════════════════════════════════════════════════
if "result" not in st.session_state:
    st.session_state.result = None

# ═══════════════════════════════════════════════════════════════════════════
# NAVBAR
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("""
<div class="navbar fu">
  <div class="brand">
    <div class="brand-icon">🍃</div>
    <div>
      <div class="brand-name">VAYU</div>
      <div class="brand-tag">Live Air Quality Monitor</div>
    </div>
  </div>
  <div class="nav-pills">
    <span class="np np-live"><span class="ldot"></span>Live Data</span>
    <span class="np">🇮🇳 CPCB India</span>
    <span class="np">🧪 7 Pollutants</span>
    <span class="np">📈 5-Day Forecast</span>
    <span class="np">👥 Age-Group Risk</span>
    <span class="np">v3.0</span>
  </div>
</div>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ═══════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### ⚙️ Configuration")
    api_key = st.text_input(
        "🔑 OpenWeatherMap API Key",
        type="password",
        placeholder="Paste your free API key here…",
        help="Get a free key at openweathermap.org/api"
    )
    st.markdown("---")
    st.markdown("### 📖 About")
    st.info("Calculates AQI using **India CPCB** standard for 7 pollutants: PM2.5 · PM10 · NO₂ · SO₂ · CO · O₃ · NH₃.  \nLive data from **OpenWeatherMap**.")
    st.markdown("---")
    st.markdown("### 📊 AQI Categories")
    for lo, hi, label, color, emoji in AQI_CATEGORIES:
        st.markdown(
            f"<span style='color:{color};font-size:1rem;font-weight:800;'>● </span>"
            f"<span style='font-size:0.9rem;font-weight:700;'>{lo}–{hi}</span>"
            f" &nbsp; {emoji} <span style='font-size:0.9rem;'>{label}</span>",
            unsafe_allow_html=True
        )

# ═══════════════════════════════════════════════════════════════════════════
# HERO BANNER
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("""
<div class="hero fu d1">
  <div class="hero-eyebrow">India CPCB Air Quality Intelligence Platform</div>
  <div class="hero-h1">Know Your Air.<br>Guard Your Health.</div>
  <div class="hero-p">
    Enter any Indian city to get <strong>real-time AQI</strong>, pollutant breakdown,
    5-day forecasts and personalised health guidance — powered by
    <strong>OpenWeatherMap</strong>, calibrated to <strong>India CPCB standards</strong>.
  </div>
  <div class="hchips">
    <span class="hchip">🏛️ CPCB Certified</span>
    <span class="hchip">🧪 PM2.5 · PM10 · NO₂ · SO₂ · CO · O₃ · NH₃</span>
    <span class="hchip">📡 Live API Data</span>
    <span class="hchip">📈 5-Day AQI Forecast</span>
    <span class="hchip">👥 Age-Group Risk Analysis</span>
    <span class="hchip">📋 CPCB Breakpoints</span>
  </div>
</div>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════
# SEARCH STRIP
# ═══════════════════════════════════════════════════════════════════════════
# ── Search strip wrapper + input inside one native Streamlit section ──
st.markdown("""
<div style="background:#FFFFFF;border-bottom:1.5px solid #E2E8F0;
     padding:0.9rem 2.4rem 0.5rem;width:100%;
     box-shadow:0 2px 8px rgba(0,0,0,0.05);">
  <div style="font-size:1rem;font-weight:800;color:#334155;
       text-transform:uppercase;letter-spacing:0.09em;
       display:flex;align-items:center;gap:0.45rem;margin-bottom:0.55rem;">
    🔍 &nbsp;Search Any Indian City
  </div>
</div>
""", unsafe_allow_html=True)

# Suppress Streamlit's extra top-padding around columns
st.markdown("<div style='background:#FFFFFF;padding:0 2.4rem 1rem;border-bottom:1.5px solid #E2E8F0;margin-top:-0.5rem;'>",
            unsafe_allow_html=True)
s1, s2 = st.columns([5, 1])
with s1:
    city_input = st.text_input(
        "city_search",
        placeholder="🏙️  Enter city — Delhi, Mumbai, Bengaluru, Hyderabad, Chandigarh, Lucknow…",
        label_visibility="collapsed",
    )
with s2:
    st.markdown("<div style='padding-top:0.3rem;'></div>", unsafe_allow_html=True)
    search_clicked = st.button("🔍  Analyse")
st.markdown("</div>", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════
# AQI SCALE BAR
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("""
<div class="scale-bar fu d2">
  <span class="scale-hdr">AQI Scale</span>
  <span class="sc"><span class="scd" style="background:#22C55E;"></span>Good (0–50)</span>
  <span class="sc"><span class="scd" style="background:#84CC16;"></span>Satisfactory (51–100)</span>
  <span class="sc"><span class="scd" style="background:#EAB308;"></span>Moderate (101–200)</span>
  <span class="sc"><span class="scd" style="background:#F97316;"></span>Poor (201–300)</span>
  <span class="sc"><span class="scd" style="background:#EF4444;"></span>Very Poor (301–400)</span>
  <span class="sc"><span class="scd" style="background:#9333EA;"></span>Severe (401–500)</span>
</div>
""", unsafe_allow_html=True)

# Info message
if not api_key:
    st.markdown('<div style="padding:0.8rem 2.4rem;">', unsafe_allow_html=True)
    st.info("💡 **Enter your OpenWeatherMap API key** in the sidebar to start. Get a free key at [openweathermap.org/api](https://openweathermap.org/api)")
    st.markdown("</div>", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════
# FETCH & COMPUTE
# ═══════════════════════════════════════════════════════════════════════════
if search_clicked:
    if not api_key:
        st.error("⚠️ Please enter your OpenWeatherMap API key in the sidebar.")
    elif not city_input.strip():
        st.warning("⚠️ Please enter a city name to analyse.")
    else:
        with st.spinner(f"Fetching live air quality data for **{city_input.title()}**…"):
            data, _, err = fetch_air_quality(city_input.strip(), api_key)
        if err:
            st.error(f"❌ {err}")
        else:
            pollutants   = parse_pollutants(data)
            weather      = parse_weather(data["wx"])
            aqi, sub_idx = calculate_aqi(pollutants)
            category, color, emoji = get_aqi_category(aqi)
            forecast_df  = parse_forecast(data["fc"])
            st.session_state.result = {
                "city":       city_input.strip(),
                "country":    data["country"],
                "state":      data["state"],
                "pollutants": pollutants,
                "weather":    weather,
                "aqi":        aqi,
                "sub_idx":    sub_idx,
                "category":   category,
                "color":      color,
                "emoji":      emoji,
                "forecast_df": forecast_df,
                "fetched_at": datetime.datetime.now().strftime("%d %b %Y, %H:%M"),
            }

# ═══════════════════════════════════════════════════════════════════════════
# RESULTS
# ═══════════════════════════════════════════════════════════════════════════
R = st.session_state.result
if R:
    aqi      = R["aqi"]
    category = R["category"]
    color    = R["color"]
    emoji    = R["emoji"]
    city     = R["city"]
    wx       = R["weather"]

    # AQI card gradient bg & text colour per category
    card_bg = {
        "Good":        ("linear-gradient(135deg,#DCFCE7,#ECFCCB)", "#14532D"),
        "Satisfactory":("linear-gradient(135deg,#ECFCCB,#FEF9C3)", "#3F6212"),
        "Moderate":    ("linear-gradient(135deg,#FEF9C3,#FFEDD5)", "#78350F"),
        "Poor":        ("linear-gradient(135deg,#FFEDD5,#FEE2E2)", "#7C2D12"),
        "Very Poor":   ("linear-gradient(135deg,#FEE2E2,#FCE7F3)", "#7F1D1D"),
        "Severe":      ("linear-gradient(135deg,#F3E8FF,#EDE9FE)", "#3B0764"),
    }.get(category, ("linear-gradient(135deg,#F8FAFC,#F1F5F9)", "#1E293B"))
    cbg, ctxt = card_bg

    pct  = min(100, round(aqi / 500 * 100))
    pm25 = R["pollutants"].get("pm2_5", "—")
    pm10 = R["pollutants"].get("pm10",  "—")

    st.markdown('<div class="main-wrap">', unsafe_allow_html=True)

    # ── CITY HEADER ──────────────────────────────────────────────────────
    st.markdown(f"""
    <div class="city-hdr fu">
      <div class="city-img-box">🏙️</div>
      <div>
        <div class="city-name-big">{city.title()} Air Quality Index (AQI)</div>
        <div class="city-meta">
          Real-time PM2.5, PM10 &amp; air pollution levels in {city.title()}
          &nbsp;·&nbsp; {(R['state'] + ', ') if R['state'] else ''}{R['country']}
        </div>
        <span class="live-badge">
          <span class="ldot" style="background:#22C55E;box-shadow:0 0 6px #22C55E;"></span>
          LIVE
        </span>
      </div>
      <div class="ts-block">
        <div class="ts-top">Last Updated</div>
        <div class="ts-val">⏱ {R['fetched_at']}</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── ROW A: AQI Card (left 42%)  +  Weather Panel (right 58%) ──────────
    col_aqi, col_wx = st.columns([2.1, 2.9], gap="medium")

    with col_aqi:
        st.markdown(f"""
        <div class="aqi-card fu" style="background:{cbg};color:{ctxt};">
          <div class="aqi-live-row" style="color:{ctxt};">
            <span class="aqi-ldot" style="background:{color};box-shadow:0 0 8px {color};"></span>
            LIVE AQI READING
          </div>
          <div style="display:flex;align-items:flex-end;gap:2rem;margin-bottom:0.2rem;">
            <div>
              <div class="aqi-num" style="color:{color};">{aqi}</div>
              <div class="aqi-unit">AQI (CPCB Scale)</div>
            </div>
            <div style="padding-bottom:0.5rem;">
              <div class="aqi-qlbl">Air Quality is</div>
              <div class="aqi-qval">{category}</div>
              <span class="aqi-badge" style="background:rgba(0,0,0,0.10);
                    color:{ctxt};border:1.5px solid rgba(0,0,0,0.15);">
                {emoji} &nbsp;{category}
              </span>
            </div>
          </div>
          <div class="pbar-wrap">
            <div class="pbar-labs" style="color:{ctxt};">
              <span>Good</span><span>Moderate</span><span>Poor</span>
              <span>Unhealthy</span><span>Hazardous</span>
            </div>
            <div class="pbar-track">
              <div class="pbar-tick" style="left:{pct}%;"></div>
            </div>
            <div style="display:flex;justify-content:space-between;
                 font-size:0.72rem;opacity:0.6;margin-top:0.28rem;">
              <span>0</span><span>50</span><span>100</span>
              <span>200</span><span>300</span><span>400</span><span>500</span>
            </div>
          </div>
          <div class="pm-row" style="color:{ctxt};">
            <div class="pm-it">PM2.5 : <b>{pm25}</b> <span>µg/m³</span></div>
            <div class="pm-it">PM10 : <b>{pm10}</b> <span>µg/m³</span></div>
          </div>
        </div>
        """, unsafe_allow_html=True)

    with col_wx:
        # Weather card — heading + tiles in one pure HTML block (no open/close div gap)
        wx_html = f"""
        <div class="wcard fu d1" style="margin-bottom:1.3rem;">
          <div class="slbl">🌤️ Current Weather Conditions</div>
          <div style="display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:0.75rem;margin-bottom:0.85rem;">
            <div class="wtile">
              <span class="wi">🌡️</span>
              <span class="wv">{wx['temp']}°C</span>
              <span class="wl">Temperature</span>
            </div>
            <div class="wtile">
              <span class="wi">💧</span>
              <span class="wv">{wx['humidity']}%</span>
              <span class="wl">Humidity</span>
            </div>
            <div class="wtile">
              <span class="wi">🌬️</span>
              <span class="wv">{wx['wind']} m/s</span>
              <span class="wl">Wind Speed</span>
            </div>
            <div class="wtile">
              <span class="wi">🔵</span>
              <span class="wv">{wx['pressure']} hPa</span>
              <span class="wl">Pressure</span>
            </div>
          </div>
          <div class="sky-row">
            ☁️ &nbsp; Sky Conditions: <strong style="margin-left:0.3rem;">{wx['desc']}</strong>
          </div>
        </div>
        """
        st.markdown(wx_html, unsafe_allow_html=True)

    # ── ROW B: Full-width Pollutant Grid ────────────────────────────────
    # Render heading as styled standalone element — no open div needed
    st.markdown(f"""
    <div style="background:#FFFFFF;border:1.5px solid #E2E8F0;border-radius:18px 18px 0 0;
         padding:1.4rem 1.8rem 0.85rem;margin-bottom:0;
         box-shadow:0 2px 14px rgba(0,0,0,0.06);">
      <div class="slbl" style="margin-bottom:0;">🧪 Major Air Pollutants — {city.title()}</div>
    </div>
    <div style="background:#FFFFFF;border:1.5px solid #E2E8F0;border-top:none;
         border-radius:0 0 18px 18px;padding:0.9rem 1.8rem 1.3rem;
         margin-bottom:1.3rem;box-shadow:0 2px 14px rgba(0,0,0,0.06);">
    """, unsafe_allow_html=True)

    poll_items = list(R["pollutants"].items())

    def render_pollutant_row(items):
        cols = st.columns(len(items), gap="small")
        for col, (key, conc) in zip(cols, items):
            lbl, unit, icon, fullname = POLLUTANT_META[key]
            si = R["sub_idx"].get(key, 0)
            _, sc, _ = get_aqi_category(si)
            col.markdown(f"""
            <div class="pcard" style="border-left-color:{sc};">
              <div class="pleft">
                <div class="picon-box">{icon}</div>
                <div>
                  <div class="pname">{lbl}</div>
                  <div class="pfull">{fullname}</div>
                </div>
              </div>
              <div class="pright">
                <div class="pval" style="color:{sc};">{conc}</div>
                <div class="punit">{unit}</div>
                <span class="psi" style="background:{sc}18;color:{sc};border:1px solid {sc}44;">
                  SI: {si}
                </span>
              </div>
            </div>
            """, unsafe_allow_html=True)

    # Row 1: first 4 pollutants — PM2.5, PM10, NO₂, SO₂
    render_pollutant_row(poll_items[:4])
    st.markdown("<div style='margin-top:0.6rem;'></div>", unsafe_allow_html=True)
    # Row 2: remaining 3 pollutants — CO, O₃, NH₃ — padded to avoid stretching
    if len(poll_items) > 4:
        pc1, pc2, pc3, pc4 = st.columns(4, gap="small")
        remaining = poll_items[4:]
        for col, (key, conc) in zip([pc1, pc2, pc3], remaining):
            lbl, unit, icon, fullname = POLLUTANT_META[key]
            si = R["sub_idx"].get(key, 0)
            _, sc, _ = get_aqi_category(si)
            col.markdown(f"""
            <div class="pcard" style="border-left-color:{sc};">
              <div class="pleft">
                <div class="picon-box">{icon}</div>
                <div>
                  <div class="pname">{lbl}</div>
                  <div class="pfull">{fullname}</div>
                </div>
              </div>
              <div class="pright">
                <div class="pval" style="color:{sc};">{conc}</div>
                <div class="punit">{unit}</div>
                <span class="psi" style="background:{sc}18;color:{sc};border:1px solid {sc}44;">
                  SI: {si}
                </span>
              </div>
            </div>
            """, unsafe_allow_html=True)
        # 4th column empty — keeps 3 pollutants at same width as the 4 above
        pc4.markdown("", unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)

    # ── ROW 2: Charts 2×2 ─────────────────────────────────────────────────
    st.markdown("""
    <style>
    div[data-testid="stHorizontalBlock"]:has(.chart-col-wrapper) { gap:1.2rem!important; }
    </style>""", unsafe_allow_html=True)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        st.markdown("""<div class="chcard"><div class="chhdr">
          <span>📊</span> AQI Gauge — CPCB Standard</div></div>""",
          unsafe_allow_html=True)
        st.plotly_chart(gauge_chart(aqi), use_container_width=True,
                        config={"displayModeBar": False})

    with c2:
        st.markdown("""<div class="chcard"><div class="chhdr">
          <span>📉</span> Sub-Index by Pollutant</div></div>""",
          unsafe_allow_html=True)
        st.plotly_chart(sub_index_bar(R["sub_idx"]), use_container_width=True,
                        config={"displayModeBar": False})

    c3, c4 = st.columns(2, gap="medium")
    with c3:
        st.markdown("""<div class="chcard"><div class="chhdr">
          <span>📈</span> 5-Day AQI Forecast Trend</div></div>""",
          unsafe_allow_html=True)
        if not R["forecast_df"].empty:
            st.plotly_chart(trend_chart(R["forecast_df"]), use_container_width=True,
                            config={"displayModeBar": False})
        else:
            st.info("Forecast data unavailable for this location.")

    with c4:
        st.markdown("""<div class="chcard"><div class="chhdr">
          <span>🕸️</span> Pollutant Radar Map</div></div>""",
          unsafe_allow_html=True)
        st.plotly_chart(pollutant_radar(R["pollutants"]), use_container_width=True,
                        config={"displayModeBar": False})

    # ── HEALTH / REMEDIES / AGE RISKS / CRITERIA TABS ───────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    impacts  = IMPACTS.get(category, [])
    remedies = REMEDIES.get(category, [])

    tab1, tab2, tab3, tab4 = st.tabs([
        "⚠️  Health Impacts",
        "💊  Remedies & Precautions",
        "👥  Age Group Risks",
        "📋  AQI Criteria",
    ])

    with tab1:
        st.markdown(f"""
        <div style="padding:0.75rem 1.2rem;background:{color}14;border-radius:14px;
             border-left:4px solid {color};margin-bottom:1.1rem;">
            <strong style="color:{color};font-size:1.05rem;">{emoji} {category} AQI ({aqi})</strong>
            &nbsp;—&nbsp; <span style="font-size:0.95rem;">Health Impact Summary</span>
        </div>
        """, unsafe_allow_html=True)
        for imp in impacts:
            st.markdown(f'<div class="hcard">{imp}</div>', unsafe_allow_html=True)

    with tab2:
        st.markdown(f"""
        <div style="padding:0.75rem 1.2rem;background:#F0FDF4;border-radius:14px;
             border-left:4px solid #22C55E;margin-bottom:1.1rem;">
            <strong style="color:#16A34A;font-size:1.05rem;">
              ✅ Recommended Actions for {category} AQI
            </strong>
        </div>
        """, unsafe_allow_html=True)
        for rem in remedies:
            st.markdown(f'<div class="rcard">{rem}</div>', unsafe_allow_html=True)

    with tab3:
        age_data = AGE_RISKS.get(category, {})
        age_meta = {
            "children": ("👧", "Children (0–14 yrs)"),
            "adults":   ("🧑", "Adults (15–59 yrs)"),
            "elderly":  ("👴", "Elderly (60+ yrs)"),
            "patients": ("🏥", "Patients / Sensitive"),
        }
        a1, a2, a3, a4 = st.columns(4, gap="medium")
        for (key, (icon, title)), col in zip(age_meta.items(), [a1, a2, a3, a4]):
            rl, rc, desc = age_data.get(key, ("N/A", "#94A3B8", ""))
            with col:
                st.markdown(f"""
                <div class="acard">
                  <span class="a-ico">{icon}</span>
                  <div class="a-ttl">{title}</div>
                  <div class="a-pill"
                       style="background:{rc}18;color:{rc};border:1.5px solid {rc}55;">
                    {rl}
                  </div>
                  <div class="a-desc">{desc}</div>
                </div>
                """, unsafe_allow_html=True)

    with tab4:
        st.markdown('<div class="slbl">CPCB AQI Classification Table</div>', unsafe_allow_html=True)
        df_c = pd.DataFrame({
            "AQI Range":         ["0–50","51–100","101–200","201–300","301–400","401–500"],
            "Category":          ["Good","Satisfactory","Moderate","Poor","Very Poor","Severe"],
            "Indicator":         ["🟢","🟡","🟠","🔴","🟣","⚫"],
            "Health Implication":["Minimal impact","Minor discomfort to sensitive people",
                                  "Discomfort to lung/heart patients",
                                  "Discomfort on prolonged exposure",
                                  "Respiratory illness risk",
                                  "Serious health effects for all"],
        })
        st.dataframe(df_c, use_container_width=True, hide_index=True)

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div class="slbl">Pollutant Breakpoints — CPCB Standard</div>',
                    unsafe_allow_html=True)
        bp_rows = []
        for k, bps in BREAKPOINTS.items():
            lbl, unit = POLLUTANT_META[k][:2]
            for (cl, ch, il, ih) in bps:
                bp_rows.append({"Pollutant": lbl, "Unit": unit,
                                 "Conc Low": cl, "Conc High": ch,
                                 "AQI Low": il, "AQI High": ih})
        st.dataframe(pd.DataFrame(bp_rows), use_container_width=True, hide_index=True)

    # ── PDF DOWNLOAD SECTION ─────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""
    <div style="background:#FFFFFF;border:1.5px solid #E2E8F0;border-radius:18px;
         padding:1.5rem 1.8rem;box-shadow:0 2px 14px rgba(0,0,0,0.06);
         margin-bottom:1.3rem;">
      <div class="slbl" style="margin-bottom:0.5rem;">📄 Download AQI Report</div>
      <div style="font-size:0.95rem;color:#64748B;margin-bottom:1rem;line-height:1.6;">
        Download a complete PDF report including AQI analysis, pollutant data,
        health impacts, recommended precautions, and CPCB classification reference.
      </div>
    </div>
    """, unsafe_allow_html=True)

    if REPORTLAB_OK:
        pdf_cache_key = f"pdf_{city}_{aqi}"
        if pdf_cache_key not in st.session_state:
            with st.spinner("Generating PDF report…"):
                impacts_list  = IMPACTS.get(category, [])
                remedies_list = REMEDIES.get(category, [])
                st.session_state[pdf_cache_key] = generate_pdf_report(
                    city, aqi, category, color,
                    R["pollutants"], R["sub_idx"], R["weather"],
                    impacts_list, remedies_list,
                )
        pdf_bytes = st.session_state.get(pdf_cache_key)
        if pdf_bytes:
            fname = f"VAYU_AQI_{city.title()}_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
            dl_col, _ = st.columns([2, 3])
            with dl_col:
                st.download_button(
                    label="📥 Download PDF Report",
                    data=pdf_bytes,
                    file_name=fname,
                    mime="application/pdf",
                    use_container_width=True,
                )
    else:
        st.info("📄 PDF generation requires the `reportlab` library. "
                "Install it with: `pip install reportlab`")

    st.markdown("</div>", unsafe_allow_html=True)  # close main-wrap

# ═══════════════════════════════════════════════════════════════════════════
# FOOTER
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("""
<div class="footer">
  <div style="font-size:1.5rem;margin-bottom:0.35rem;">🍃</div>
  <strong class="hl">VAYU</strong> — Real-Time Air Quality Intelligence Platform<br>
  Powered by <span class="hl">OpenWeatherMap API</span> &nbsp;·&nbsp;
  Calibrated to <span class="hl">India CPCB Standard</span> &nbsp;·&nbsp;
  7 Pollutants &nbsp;·&nbsp; 5-Day Forecast &nbsp;·&nbsp; Age-Group Risk Analysis<br>
  <span style="font-size:0.72rem;color:#CBD5E1;">
    Data is indicative. Always refer to official CPCB/SPCB advisories for authoritative readings.
  </span>
</div>
""", unsafe_allow_html=True)