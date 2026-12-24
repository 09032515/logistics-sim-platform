# -*- coding: utf-8 -*-
"""
theme.py —— NEXUS 视觉设计系统
==============================
统一管理配色、字体、CSS 注入、Plotly 主题与可复用 HTML 组件。
所有页面只调用这里的组件，保证视觉语言一致。
"""

import html

import streamlit as st
import plotly.graph_objects as go
import plotly.io as pio

# ==================== 设计令牌 ====================
COLORS = {
    "bg": "#05080F",
    "panel": "rgba(17,24,39,.55)",
    "line": "rgba(148,163,184,.14)",
    "text": "#E7ECF5",
    "muted": "#8A97AB",
    "cyan": "#22D3EE",
    "violet": "#8B5CF6",
    "lime": "#A3E635",
    "amber": "#FBBF24",
    "rose": "#FB7185",
    "green": "#4ADE80",
}

FONT_STACK = "'Inter','HarmonyOS Sans SC','PingFang SC','Microsoft YaHei',system-ui,sans-serif"

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"], .stApp {
  font-family: 'Inter','HarmonyOS Sans SC','PingFang SC','Microsoft YaHei',system-ui,sans-serif;
  -webkit-font-smoothing: antialiased;
}

.stApp {
  background:
    radial-gradient(1100px 520px at 12% -8%, rgba(34,211,238,.13), transparent 62%),
    radial-gradient(900px 520px at 88% -4%, rgba(124,58,237,.16), transparent 60%),
    radial-gradient(700px 500px at 50% 112%, rgba(34,197,94,.06), transparent 60%),
    #05080F;
  color: #E7ECF5;
}
[data-testid="stHeader"] { background: transparent; height: 0; }
[data-testid="stAppDeployButton"] { display: none; }
[data-testid="stToolbar"] { right: .8rem; top: .4rem; }
footer { visibility: hidden; }

.block-container { padding: 1.2rem 2.4rem 4.5rem; max-width: 1460px; }

/* ---------------- 侧边栏 ---------------- */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, rgba(11,18,32,.97), rgba(5,8,15,.99));
  border-right: 1px solid rgba(148,163,184,.12);
  min-width: 306px;
}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
  padding: 1rem 1rem 2.4rem;
}
[data-testid="stSidebar"] .stButton > button {
  justify-content: flex-start;
  text-align: left;
  padding: .62rem .9rem;
  font-size: .92rem;
}

/* ---------------- 按钮 ---------------- */
.stButton > button, .stDownloadButton > button {
  border-radius: 12px;
  border: 1px solid rgba(148,163,184,.18);
  background: rgba(148,163,184,.06);
  color: #CBD5E1;
  font-weight: 500;
  transition: all .18s ease;
  box-shadow: none;
}
.stButton > button:hover, .stDownloadButton > button:hover {
  border-color: rgba(34,211,238,.55);
  background: rgba(34,211,238,.10);
  color: #F8FAFC;
  transform: translateY(-1px);
}
.stButton > button:focus:not(:active), .stDownloadButton > button:focus:not(:active) {
  border-color: rgba(34,211,238,.55); color: #F8FAFC;
}
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
  background: linear-gradient(120deg, #22D3EE 0%, #6366F1 100%);
  border: none;
  color: #04101F;
  font-weight: 700;
  letter-spacing: .02em;
  box-shadow: 0 10px 26px -12px rgba(34,211,238,.9);
}
.stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover {
  filter: brightness(1.08);
  color: #04101F;
}

/* ---------------- 输入控件 ---------------- */
[data-testid="stNumberInput"] input,
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stDateInput"] input {
  background: rgba(148,163,184,.07) !important;
  border: 1px solid rgba(148,163,184,.16) !important;
  border-radius: 10px !important;
  color: #E7ECF5 !important;
}
[data-baseweb="select"] > div {
  background: rgba(148,163,184,.07) !important;
  border-color: rgba(148,163,184,.16) !important;
  border-radius: 10px !important;
}
[data-baseweb="popover"] li { font-family: 'Inter','PingFang SC',sans-serif; }
[data-testid="stWidgetLabel"] p, .stSelectbox label p, .stSlider label p {
  color: #9AA8BC !important;
  font-size: .82rem !important;
  letter-spacing: .01em;
}
[data-testid="stSlider"] [data-baseweb="slider"] div[role="slider"] {
  box-shadow: 0 0 0 2px rgba(34,211,238,.9), 0 4px 12px rgba(0,0,0,.5);
}

/* ---------------- 折叠面板 / 表格 / 提示 ---------------- */
[data-testid="stExpander"] {
  border: 1px solid rgba(148,163,184,.14);
  border-radius: 14px;
  background: rgba(17,24,39,.42);
  overflow: hidden;
}
[data-testid="stExpander"] summary {
  font-size: .86rem;
  color: #AEBACD;
  font-weight: 500;
}
[data-testid="stExpander"] summary:hover { color: #22D3EE; }
[data-testid="stDataFrame"] {
  border: 1px solid rgba(148,163,184,.14);
  border-radius: 14px;
  overflow: hidden;
}
[data-testid="stDataFrame"] [role="columnheader"] {
  background: rgba(148,163,184,.08) !important;
}
[data-testid="stAlert"] {
  border-radius: 14px;
  border: 1px solid rgba(148,163,184,.16);
  background: rgba(17,24,39,.65);
  color: #CBD5E1;
}
[data-testid="stAlert"] p { color: #CBD5E1; }
[data-testid="stProgress"] > div > div > div {
  background: linear-gradient(90deg, #22D3EE, #6366F1);
}
hr { border-color: rgba(148,163,184,.12); }
[data-testid="stFileUploader"] section {
  background: rgba(148,163,184,.05);
  border: 1px dashed rgba(148,163,184,.25);
  border-radius: 12px;
}
[data-testid="stTabs"] [data-baseweb="tab-list"] {
  gap: 6px;
  background: rgba(148,163,184,.06);
  padding: 5px;
  border-radius: 12px;
}
[data-testid="stTabs"] button[role="tab"] {
  border-radius: 9px;
  padding: .35rem .9rem;
  color: #93A2B8;
  font-size: .85rem;
}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
  background: rgba(34,211,238,.14);
  color: #E7ECF5;
}
[data-testid="stTabs"] [data-baseweb="tab-highlight"],
[data-testid="stTabs"] [data-baseweb="tab-border"] { display: none; }

/* ---------------- 品牌 ---------------- */
.nx-brand {
  display: flex; align-items: center; gap: 12px;
  padding: 8px 4px 18px;
}
.nx-logo {
  width: 42px; height: 42px; border-radius: 13px;
  display: grid; place-items: center;
  background: linear-gradient(140deg, rgba(34,211,238,.95), rgba(99,102,241,.95));
  color: #04101F; font-size: 20px; font-weight: 800;
  box-shadow: 0 8px 22px -8px rgba(34,211,238,.8);
}
.nx-brand-name {
  font-size: 19px; font-weight: 700; letter-spacing: .18em; color: #F1F5F9;
}
.nx-brand-sub { font-size: 11px; letter-spacing: .16em; color: #6B7A90; margin-top: 2px; }

.nx-side-label {
  font-size: 10.5px; letter-spacing: .22em; text-transform: uppercase;
  color: #5C6B82; margin: 18px 6px 8px;
}

/* ---------------- 主视觉 ---------------- */
.nx-hero {
  position: relative; overflow: hidden;
  border-radius: 26px; border: 1px solid rgba(148,163,184,.16);
  padding: 34px 38px;
  background:
    radial-gradient(720px 320px at 90% 6%, rgba(99,102,241,.34), transparent 62%),
    radial-gradient(560px 300px at 4% 104%, rgba(34,211,238,.20), transparent 60%),
    linear-gradient(140deg, rgba(30,41,59,.86), rgba(9,14,26,.94));
  box-shadow: 0 30px 80px -50px rgba(34,211,238,.55), inset 0 1px 0 rgba(255,255,255,.06);
  margin-bottom: 22px;
}
.nx-hero::after {
  content: ""; position: absolute; inset: 0;
  background-image: linear-gradient(rgba(148,163,184,.05) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(148,163,184,.05) 1px, transparent 1px);
  background-size: 46px 46px;
  mask-image: radial-gradient(620px 260px at 78% 10%, #000 0%, transparent 78%);
  pointer-events: none;
}
.nx-hero-inner { position: relative; display: flex; gap: 28px; justify-content: space-between; flex-wrap: wrap; }
.nx-hero-main { max-width: 760px; }
.nx-eyebrow {
  font-size: 11px; letter-spacing: .26em; text-transform: uppercase;
  color: #22D3EE; margin-bottom: 14px;
}
.nx-hero h1 {
  font-size: 33px; line-height: 1.28; margin: 0 0 12px;
  font-weight: 650; letter-spacing: -.015em; color: #F4F7FC;
}
.nx-hero h1 em { font-style: normal; background: linear-gradient(100deg,#22D3EE,#8B5CF6); -webkit-background-clip: text; background-clip: text; color: transparent; }
.nx-hero p { color: #93A2B8; font-size: 14px; line-height: 1.75; margin: 0 0 18px; }
.nx-chips { display: flex; flex-wrap: wrap; gap: 8px; }
.nx-chip {
  font-size: 11.5px; padding: 4px 11px; border-radius: 99px;
  border: 1px solid rgba(148,163,184,.22); color: #AEBACD;
  background: rgba(148,163,184,.07);
}
.nx-hero-side {
  min-width: 230px; display: flex; flex-direction: column; gap: 12px;
  padding-left: 26px; border-left: 1px solid rgba(148,163,184,.14);
}
.nx-live {
  display: inline-flex; align-items: center; gap: 8px;
  font-size: 11.5px; letter-spacing: .12em; color: #4ADE80;
}
.nx-pulse {
  width: 7px; height: 7px; border-radius: 50%; background: #4ADE80;
  box-shadow: 0 0 0 0 rgba(74,222,128,.6); animation: nxpulse 2.4s infinite;
}
@keyframes nxpulse {
  0% { box-shadow: 0 0 0 0 rgba(74,222,128,.55); }
  70% { box-shadow: 0 0 0 9px rgba(74,222,128,0); }
  100% { box-shadow: 0 0 0 0 rgba(74,222,128,0); }
}
.nx-side-stat { display: flex; align-items: baseline; justify-content: space-between; gap: 10px; }
.nx-side-stat span { font-size: 11.5px; color: #6B7A90; }
.nx-side-stat b { font-size: 15px; color: #DCE5F2; font-weight: 600; font-variant-numeric: tabular-nums; }

/* ---------------- 版块标题 ---------------- */
.nx-sec { display: flex; align-items: center; gap: 12px; margin: 30px 0 4px; }
.nx-sec-idx {
  font-size: 11px; letter-spacing: .12em; color: #22D3EE;
  border: 1px solid rgba(34,211,238,.35); border-radius: 6px;
  padding: 2px 7px; font-variant-numeric: tabular-nums;
}
.nx-sec h3 { font-size: 17px; font-weight: 600; color: #E7ECF5; margin: 0; letter-spacing: .01em; }
.nx-sec-line { flex: 1; height: 1px; background: linear-gradient(90deg, rgba(148,163,184,.28), transparent); }
.nx-sec-desc { color: #6B7A90; font-size: 12.5px; margin: 2px 0 10px 42px; }

/* ---------------- KPI 卡 ---------------- */
.nx-kpi {
  position: relative;
  border-radius: 18px; border: 1px solid rgba(148,163,184,.14);
  background: linear-gradient(158deg, rgba(30,41,59,.62), rgba(15,23,42,.42));
  padding: 16px 18px 15px;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.05);
  min-height: 132px;
  transition: border-color .2s ease, transform .2s ease;
}
.nx-kpi:hover { border-color: rgba(34,211,238,.34); transform: translateY(-2px); }
.nx-kpi-label {
  display: flex; align-items: center; gap: 7px;
  font-size: 11px; letter-spacing: .1em; text-transform: uppercase; color: #7D8CA3;
}
.nx-dot { width: 6px; height: 6px; border-radius: 50%; }
.nx-kpi-value {
  font-size: 29px; font-weight: 650; letter-spacing: -.02em; color: #F4F7FC;
  margin-top: 10px; font-variant-numeric: tabular-nums; line-height: 1.1;
}
.nx-kpi-unit { font-size: 12px; font-weight: 400; color: #6B7A90; margin-left: 5px; letter-spacing: 0; }
.nx-kpi-foot { font-size: 11.5px; color: #6B7A90; margin-top: 7px; display: flex; gap: 7px; align-items: center; }
.nx-kpi-foot b { color: #AEBACD; font-weight: 500; }
.nx-track { height: 3px; border-radius: 99px; background: rgba(148,163,184,.16); margin-top: 13px; overflow: hidden; }
.nx-fill { height: 100%; border-radius: 99px; background: linear-gradient(90deg, #22D3EE, #6366F1); }

/* ---------------- 洞察卡 ---------------- */
.nx-insight {
  position: relative; height: 100%; min-height: 152px;
  border-radius: 16px; border: 1px solid rgba(148,163,184,.14);
  background: linear-gradient(150deg, rgba(22,32,49,.75), rgba(12,18,30,.55));
  padding: 16px 18px; overflow: hidden;
}
.nx-insight::before {
  content: ""; position: absolute; left: 0; top: 14px; bottom: 14px; width: 2px;
  border-radius: 2px; background: var(--accent, #22D3EE);
}
.nx-insight-head { display: flex; align-items: center; gap: 8px; font-size: 12px; color: #8A97AB; letter-spacing: .08em; text-transform: uppercase; }
.nx-insight-tag {
  margin-left: auto; font-size: 10px; padding: 2px 8px; border-radius: 99px;
  color: var(--accent, #22D3EE); border: 1px solid currentColor; opacity: .85;
}
.nx-insight-title { margin: 9px 0 6px; font-size: 15px; font-weight: 600; color: #E7ECF5; line-height: 1.45; }
.nx-insight-text { font-size: 12.5px; line-height: 1.7; color: #8A97AB; }
.nx-insight-text b { color: #CBD5E1; font-weight: 600; }

/* ---------------- 建议条目 ---------------- */
.nx-advice {
  border-left: 2px solid var(--accent, #22D3EE);
  background: rgba(148,163,184,.05);
  border-radius: 0 14px 14px 0;
  padding: 13px 16px; margin-bottom: 10px;
}
.nx-advice-top { display: flex; align-items: center; gap: 10px; }
.nx-advice-title { font-size: 14px; font-weight: 600; color: #E7ECF5; }
.nx-badge {
  font-size: 10px; padding: 2px 8px; border-radius: 99px;
  border: 1px solid currentColor; letter-spacing: .06em;
}
.nx-advice-body { font-size: 12.5px; color: #8A97AB; line-height: 1.7; margin-top: 6px; }
.nx-advice-body b { color: #CBD5E1; }
.nx-advice-bound { font-size: 11.5px; color: #6B7A90; margin-top: 6px; }

/* ---------------- 通用面板 ---------------- */
.nx-panel {
  border: 1px solid rgba(148,163,184,.14);
  border-radius: 18px;
  background: linear-gradient(160deg, rgba(21,30,46,.6), rgba(11,17,28,.45));
  padding: 18px 20px;
}
.nx-note { font-size: 12px; color: #6B7A90; line-height: 1.7; margin: 4px 0 14px; }
.nx-empty {
  border: 1px dashed rgba(148,163,184,.25); border-radius: 16px;
  padding: 26px; text-align: center; color: #6B7A90; font-size: 13px;
  background: rgba(148,163,184,.03);
}
.nx-footer {
  margin-top: 44px; padding-top: 18px; border-top: 1px solid rgba(148,163,184,.12);
  display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px;
  font-size: 11.5px; color: #4E5C71; letter-spacing: .04em;
}
"""


def inject():
    """注入全局 CSS"""
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def register_plotly():
    """注册 Plotly 主题模板"""
    tpl = go.layout.Template()
    tpl.layout = go.Layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT_STACK, size=12, color="#8A97AB"),
        title=dict(font=dict(size=14, color="#E7ECF5"), x=0, xanchor="left"),
        colorway=["#22D3EE", "#8B5CF6", "#A3E635", "#FBBF24", "#FB7185"],
        margin=dict(l=10, r=10, t=46, b=10),
        hoverlabel=dict(bgcolor="#0B1220", bordercolor="rgba(148,163,184,.3)",
                        font=dict(color="#E7ECF5", size=12)),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0,
                    bgcolor="rgba(0,0,0,0)", font=dict(size=11)),
        xaxis=dict(gridcolor="rgba(148,163,184,.10)", zeroline=False,
                   linecolor="rgba(148,163,184,.18)", tickfont=dict(size=11)),
        yaxis=dict(gridcolor="rgba(148,163,184,.10)", zeroline=False,
                   linecolor="rgba(148,163,184,.18)", tickfont=dict(size=11)),
    )
    pio.templates["nexus_dark"] = tpl
    pio.templates.default = "nexus_dark"


# ==================== HTML 组件 ====================
def brand():
    st.markdown(
        '<div class="nx-brand"><div class="nx-logo">◈</div><div>'
        '<div class="nx-brand-name">NEXUS</div>'
        '<div class="nx-brand-sub">LOGISTICS SIM OS</div></div></div>',
        unsafe_allow_html=True,
    )


def side_label(text: str):
    st.markdown(f'<div class="nx-side-label">{html.escape(text)}</div>', unsafe_allow_html=True)


def hero(eyebrow: str, title: str, desc: str, chips=None, stats=None):
    chip_html = "".join(f'<span class="nx-chip">{html.escape(c)}</span>' for c in (chips or []))
    stat_html = "".join(
        f'<div class="nx-side-stat"><span>{html.escape(k)}</span><b>{html.escape(str(v))}</b></div>'
        for k, v in (stats or []))
    st.markdown(
        f'<div class="nx-hero"><div class="nx-hero-inner">'
        f'<div class="nx-hero-main"><div class="nx-eyebrow">{html.escape(eyebrow)}</div>'
        f'<h1>{title}</h1><p>{desc}</p><div class="nx-chips">{chip_html}</div></div>'
        f'<div class="nx-hero-side"><div class="nx-live"><span class="nx-pulse"></span>仿真引擎在线</div>'
        f'{stat_html}</div></div></div>',
        unsafe_allow_html=True,
    )


def section(idx: str, title: str, desc: str = ""):
    st.markdown(
        f'<div class="nx-sec"><span class="nx-sec-idx">{html.escape(idx)}</span>'
        f'<h3>{html.escape(title)}</h3><span class="nx-sec-line"></span></div>'
        + (f'<div class="nx-sec-desc">{html.escape(desc)}</div>' if desc else ""),
        unsafe_allow_html=True,
    )


def kpi(col, label: str, value: str, unit: str = "", foot: str = "",
        progress: float = None, accent: str = "#22D3EE"):
    """在指定列中渲染一张 KPI 卡"""
    unit_html = f'<span class="nx-kpi-unit">{html.escape(unit)}</span>' if unit else ""
    foot_html = f'<div class="nx-kpi-foot">{foot}</div>' if foot else ""
    track = ""
    if progress is not None:
        pct = max(0.0, min(1.0, float(progress))) * 100
        track = (f'<div class="nx-track"><div class="nx-fill" '
                 f'style="width:{pct:.1f}%;background:linear-gradient(90deg,{accent},#6366F1)"></div></div>')
    col.markdown(
        f'<div class="nx-kpi"><div class="nx-kpi-label">'
        f'<span class="nx-dot" style="background:{accent}"></span>{html.escape(label)}</div>'
        f'<div class="nx-kpi-value">{value}{unit_html}</div>{foot_html}{track}</div>',
        unsafe_allow_html=True,
    )


def insight(col, title: str, text: str, tag: str = "洞察", accent: str = "#22D3EE"):
    col.markdown(
        f'<div class="nx-insight" style="--accent:{accent}">'
        f'<div class="nx-insight-head"><span class="nx-dot" style="background:{accent}"></span>'
        f'智能洞察<span class="nx-insight-tag">{html.escape(tag)}</span></div>'
        f'<div class="nx-insight-title">{html.escape(title)}</div>'
        f'<div class="nx-insight-text">{text}</div></div>',
        unsafe_allow_html=True,
    )


def advice_item(level: str, title: str, finding: str, action: str, boundary: str = ""):
    color = {"高": "#FB7185", "中": "#FBBF24", "低": "#4ADE80"}.get(level, "#22D3EE")
    bound = (f'<div class="nx-advice-bound">失效边界 · {html.escape(boundary)}</div>'
             if boundary else "")
    st.markdown(
        f'<div class="nx-advice" style="--accent:{color}">'
        f'<div class="nx-advice-top"><span class="nx-badge" style="color:{color}">{html.escape(level)}风险</span>'
        f'<span class="nx-advice-title">{html.escape(title)}</span></div>'
        f'<div class="nx-advice-body">{html.escape(finding)}<br><b>建议 · </b>{html.escape(action)}</div>'
        f'{bound}</div>',
        unsafe_allow_html=True,
    )


def note(text: str):
    st.markdown(f'<div class="nx-note">{text}</div>', unsafe_allow_html=True)


def empty(text: str):
    st.markdown(f'<div class="nx-empty">{html.escape(text)}</div>', unsafe_allow_html=True)


def footer():
    st.markdown(
        '<div class="nx-footer"><span>NEXUS · 物流系统智能仿真决策中枢</span>'
        '<span>SimPy 离散事件内核 · 实时联动 · 自动洞察</span></div>',
        unsafe_allow_html=True,
    )
