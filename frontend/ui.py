"""Harbour operations console design system: white panels on a cool ground, one teal action colour, dot status pills.
Tokens are mirrored in frontend/charts.py and .streamlit/config.toml."""
import html

import pandas as pd
import streamlit as st

from client import denied, role
from shared.rbac import ROLES

CSS = """
<style>
:root {
  --ink:#0f1b2d; --ink2:#475569; --ink3:#64748b; --ground:#eef2f6; --stock:#ffffff; --rule:#e2e8f0; --rule2:#eef2f6;
  --act:#0f766e; --act-h:#115e59; --act-tint:#e6f4f1; --live:#0369a1; --live-fill:#0284c7; --live-tint:#e0f2fe;
  --alarm:#dc2626; --alarm-ink:#b91c1c; --alarm-tint:#fef2f2; --ok:#15803d; --ok-tint:#ecfdf3; --wait:#b45309; --wait-tint:#fffbeb;
  --appr:#6d28d9; --appr-tint:#f3f0ff; --hl:#fff7e0;
  --r:14px; --r-sm:9px;
  --sh: 0 1px 2px rgba(15,27,45,.06), 0 4px 14px rgba(15,27,45,.05);
  --sh-lift: 0 2px 4px rgba(15,27,45,.08), 0 10px 28px rgba(3,105,161,.16);
}
::selection {background:#c7ece6; color:var(--ink);}
html {scrollbar-color: #b6c2d1 var(--ground);}
.block-container {padding-top:2rem; padding-bottom:3rem; max-width:1560px;}
[data-testid="stAppViewContainer"] * {font-variant-numeric: tabular-nums;}
h1 {font-size:1.7rem !important; font-weight:750 !important; letter-spacing:-0.025em; padding:0 !important; margin:0 !important;}
h2, h3 {font-weight:700 !important; letter-spacing:-0.01em;}
h3 {font-size:1.02rem !important;}
a {text-underline-offset:3px; color:var(--act);}
:focus-visible {outline:2px solid var(--act) !important; outline-offset:2px;}

/* page head: deep harbour-navy band with a serif title */
.ph {position:relative; padding:26px 30px 22px; margin:0 0 22px; border-radius:16px; color:#e8f0f6; overflow:hidden;
     background:#0c2233; box-shadow:0 8px 24px rgba(12,34,51,.16);}
.ph .tl {display:flex; align-items:center; flex-wrap:wrap; gap:6px 14px;}
.ph h1 {font-family:Fraunces, Georgia, serif !important; font-size:2.05rem !important; font-weight:600 !important; line-height:1.2 !important;
        letter-spacing:-0.01em; color:#fff !important; overflow:visible;}
.ph .sub {font-size:.93rem; color:#b9cddb; margin-top:8px; max-width:80ch;}
.ph .flag {font-size:.7rem; font-weight:650; color:#f3dfb8; background:rgba(201,164,106,.16); border:1px solid rgba(201,164,106,.45);
           border-radius:999px; padding:2px 10px; white-space:nowrap; line-height:1.4;}

/* top bar: notifications and profile, fixed at the top right like any web app */
.st-key-topbar {position:fixed; top:12px; right:64px; z-index:999991; width:auto !important; gap:8px !important;}
.st-key-topbar button {background:#fff !important; border:1px solid var(--rule) !important; border-radius:999px !important;
     box-shadow:0 1px 3px rgba(15,27,45,.08); min-height:36px; padding:2px 14px !important; font-weight:600;}
.st-key-topbar button:hover {border-color:var(--act) !important;}
.st-key-topbar [data-testid="stPopoverButton"] div[aria-hidden="true"] {display:none;}  /* no chevron: these are menus, not selects */
.st-key-bell button {padding:2px 10px !important; min-width:40px;}
.st-key-bell button [data-testid="stMarkdownContainer"] p {background:var(--alarm); color:#fff; font-size:.68rem; font-weight:700; line-height:1;
     min-width:18px; padding:3px 5px; border-radius:999px; text-align:center; margin:0 0 0 -2px;}
/* notification panel (the popover body is rendered in a portal, so it is found by its content) */
[data-testid="stPopoverBody"]:has(.ntf) {width:380px; background:#fff; border:1px solid var(--rule); border-radius:12px;
     box-shadow:0 12px 32px rgba(15,27,45,.16); padding:6px 6px 4px;}
.ntf .nt-head {display:flex; justify-content:space-between; align-items:baseline; padding:6px 10px 10px; border-bottom:1px solid var(--rule);}
.ntf .nt-head span:first-child {font-family:Fraunces, Georgia, serif; font-size:1.05rem; font-weight:600; color:var(--ink);}
.ntf .nt-count {font-size:.75rem; color:var(--ink3);}
.ntf .nt-row {display:flex; gap:10px; align-items:flex-start; padding:10px; border-bottom:1px solid var(--rule2);}
.ntf .nt-row .mk {margin-top:6px;} .ntf .m-live {background:var(--live-fill);}
.ntf .nt-text {font-size:.88rem; color:var(--ink); line-height:1.4;}
.ntf .nt-meta {font-size:.74rem; color:var(--ink3); margin-top:2px;}
[data-testid="stPopoverBody"]:has(.ntf) [data-testid="stPageLink"] a {background:transparent !important; padding:8px 10px;}
[data-testid="stPopoverBody"]:has(.ntf) [data-testid="stPageLink"] a span, [data-testid="stPopoverBody"]:has(.ntf) [data-testid="stPageLink"] a p {color:var(--act) !important; font-weight:600;}
.ntf .nt-empty {padding:18px 10px; font-size:.86rem; color:var(--ink3);}
[data-testid="stHeader"] {background:transparent;}

/* section head */
.sec {display:flex; align-items:baseline; justify-content:space-between; gap:12px; padding:26px 0 0; margin-bottom:12px;}
.sec .t {font-family:Fraunces, Georgia, serif; font-size:1.22rem; font-weight:600; color:var(--ink); letter-spacing:-0.01em;}
.sec .c {font-size:.8rem; color:var(--ink3); text-align:right;}

/* KPI band: one panel, fields divided by hairlines */
.ledger {margin-bottom:16px; display:grid; grid-auto-flow:column; grid-auto-columns:1fr; background:var(--stock); border-radius:var(--r); box-shadow:var(--sh); overflow:hidden;}
.ledger .f {padding:12px 16px; border-left:1px solid var(--rule); min-width:0;}
.ledger .f:first-child {border-left:0;}
.lbl {font-size:.74rem; font-weight:600; color:var(--ink3); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.ledger .v {display:block; font-family:Fraunces, Georgia, serif; font-size:1.7rem; font-weight:600; line-height:1.2; color:var(--ink); letter-spacing:-0.02em; white-space:nowrap; margin:2px 6px 1px 0;}
.ledger .s {display:block; font-size:.74rem; color:var(--ink3); white-space:normal; line-height:1.3;}
.ledger .f.bad .v {color:var(--alarm-ink);} .ledger .f.warn .v {color:var(--wait);} .ledger .f.appr .v {color:var(--appr);}

/* status pills: dot + word */
.mk {display:inline-block; width:8px; height:8px; border-radius:50%; background:#a3b1c2; margin-right:6px; flex:0 0 auto;}
.m-ok {background:var(--ok);}
.m-run {background:var(--live-fill); animation: pulse 1.6s ease-out infinite;}
.m-wait {background:var(--wait);}
.m-appr {background:var(--appr);}
.m-fail {background:var(--alarm);}
.m-idle {background:#a3b1c2;}
@keyframes pulse {0% {box-shadow:0 0 0 0 rgba(2,132,199,.45);} 100% {box-shadow:0 0 0 7px rgba(2,132,199,0);}}
.st {display:inline-flex; align-items:center; font-size:.74rem; font-weight:650; color:var(--ink2); white-space:nowrap; background:#f1f5f9; border-radius:999px; padding:2px 9px 2px 8px;}
.st.s-ok {color:var(--ok); background:var(--ok-tint);}
.st.s-fail {color:var(--alarm-ink); background:var(--alarm-tint);} .st.s-run {color:var(--live); background:var(--live-tint);}
.st.s-appr {color:var(--appr); background:var(--appr-tint);} .st.s-wait {color:var(--wait); background:var(--wait-tint);}
.struck {text-decoration:line-through; text-decoration-thickness:1px; color:var(--ink3);}

/* enterprise chips */
.ec {display:inline-block; font-size:.66rem; font-weight:750; letter-spacing:.06em; padding:1px 7px; border-radius:6px; line-height:1.5; vertical-align:1px; white-space:nowrap;
  background:color-mix(in srgb, currentColor 11%, white);}
.tag {display:inline-block; white-space:normal; font-size:.7rem; font-weight:600; color:var(--ink2); background:#f1f5f9; border-radius:6px; padding:1px 7px; margin-left:6px; vertical-align:1px;}

/* dispatch run */
.dk-head {display:flex; flex-wrap:wrap; justify-content:space-between; gap:8px 24px; align-items:center; background:#0c2233; color:#fff; padding:14px 18px; border-radius:var(--r) var(--r) 0 0;}
.dk-head .no {font-size:1.35rem; font-weight:750; letter-spacing:-0.01em; line-height:1.2;}
.dk-head .lbl {color:#8fb3c9;}
.dk-head .meta {display:flex; gap:22px; justify-content:flex-end; flex-wrap:wrap;}
.dk-head .meta > div {display:flex; align-items:baseline; gap:6px;}
.dk-head .meta b {font-size:.92rem; font-weight:650; color:#fff;}
.dk-head .st {background:rgba(255,255,255,.12); color:#e0f2fe;}
.dk-row {display:grid; gap:12px; background:var(--stock); padding:14px; border-radius:0 0 var(--r) var(--r); box-shadow:var(--sh);}
.dk-row .box {box-shadow:none; border:1px solid var(--rule);}
.dk-note {font-size:.8rem; color:var(--live); padding:8px 2px 12px;}
.box {background:var(--stock); border-radius:var(--r); box-shadow:var(--sh); padding:12px 14px 10px; height:100%; display:flex; flex-direction:column; gap:8px; transition: opacity .25s ease-out, box-shadow .25s ease-out, border-color .25s ease-out;}
.box .bh {display:flex; flex-direction:column; gap:4px;}
.box .bh .top {display:flex; justify-content:space-between; align-items:center; gap:8px;}
.bn {font-size:.68rem; font-weight:700; color:var(--ink3); margin-right:6px; background:#f1f5f9; border-radius:6px; padding:1px 6px;}
.box.short {height:auto; margin-bottom:10px;}
.auth-h {display:flex; flex-wrap:wrap; gap:4px 12px; justify-content:space-between; align-items:baseline; padding-bottom:6px; margin-bottom:2px; border-bottom:1px solid var(--rule);}
.auth-h .bt {font-size:1rem; font-weight:700; white-space:nowrap;}
.auth-row {border-top:1px solid var(--rule); padding-top:8px; margin-bottom:1rem; font-size:.86rem; line-height:1.4;}
.box .bt {font-size:.95rem; font-weight:700; color:var(--ink); line-height:1.25;}
.box .body {font-size:.84rem; color:var(--ink2); line-height:1.5; flex:1;}
.box .body ul {padding-left:16px; margin:0;}
.box .body li {margin:0 0 3px 0;}
.box .sig {border-top:1px solid var(--rule); padding-top:7px; font-size:.74rem; color:var(--ink3); display:flex; justify-content:space-between; gap:6px; flex-wrap:wrap;}
.box .sig i {font-style:normal; color:var(--ink); font-weight:600;}
.box.empty .body {color:var(--ink3);}
.dim .box:not(.live) {opacity:.55;}
.box.live {border-color:var(--live-fill) !important; box-shadow:var(--sh-lift);}
.par-tag {font-size:.72rem; font-weight:650; color:var(--live); margin:4px 0 6px;}

/* tables */
table.rt {border-collapse:separate; border-spacing:0; width:100%; font-size:.85rem; background:var(--stock); border-radius:var(--r); box-shadow:var(--sh); overflow:hidden;}
table.rt th {font-size:.74rem; font-weight:650; color:var(--ink3); text-align:left; background:#f8fafc; border-bottom:1px solid var(--rule); padding:9px 12px; white-space:nowrap;}
table.rt td {border-bottom:1px solid var(--rule2); padding:8px 12px; color:var(--ink); vertical-align:top;}
table.rt tr:last-child td {border-bottom:0;}
table.rt tr:hover td {background:#f8fafc;}
table.rt td.n, table.rt th.n {text-align:right;}
table.rt tr.chg td {background:var(--hl);}
.late {color:var(--alarm-ink); font-weight:650;}
table.rt th, table.rt td {border-left:0 !important; border-right:0 !important; border-top:0 !important;}
table.rt td {white-space:nowrap;} table.rt td:last-child {white-space:normal; min-width:180px;}
.box table.rt, .ent table.rt {box-shadow:none; border:1px solid var(--rule);}

/* stamps: the signature moment */
.stamp {display:inline-block; border:2px solid currentColor; border-radius:8px; padding:3px 12px; font-size:.8rem; font-weight:800; letter-spacing:.12em; text-transform:uppercase;
  transform:rotate(-3deg); color:var(--act); background:color-mix(in srgb, currentColor 8%, white); animation: land .45s cubic-bezier(.16,1,.3,1) both;}
.stamp.rej {color:var(--alarm-ink);} .stamp.sup {color:var(--ink3);}
@keyframes land {from {transform:rotate(-3deg) scale(1.5); opacity:0;} to {transform:rotate(-3deg) scale(1); opacity:1;}}
@media (prefers-reduced-motion: reduce) {.stamp, .m-run {animation:none;}}
@media (max-width: 640px) {
  .ledger {grid-auto-flow:row; grid-template-columns:1fr 1fr;}
  .ledger .f {border-left:0; border-top:1px solid var(--rule);}
  .dk-head .meta {justify-content:flex-start;}
  .box {min-height:0;}
  .block-container {padding-top:3.6rem !important;}
  .dk-row {grid-template-columns:1fr !important;}
}

/* message log */
.log {background:var(--stock); border-radius:var(--r); box-shadow:var(--sh); padding:4px 14px;}
.lg {display:grid; grid-template-columns: 62px minmax(0,1fr); gap:10px; padding:9px 0; border-bottom:1px solid var(--rule2); font-size:.82rem;}
.lg:last-child {border-bottom:0;}
.lg .tm {color:var(--ink3); font-size:.74rem; padding-top:1px;}
.lg .rt2 {color:var(--ink2); font-size:.76rem; margin-bottom:3px;}
.lg .rt2 b {color:var(--ink); font-weight:650;}
.lg .tx {color:var(--ink); line-height:1.45; overflow-wrap:anywhere;}
.lg.negotiation .tx {font-weight:600;}
.lg.error .tx {color:var(--alarm-ink);}

/* agent cards */
.slips {display:grid; grid-template-columns:repeat(auto-fill, minmax(240px, 1fr)); gap:12px;}
.slip {background:var(--stock); border-radius:var(--r); box-shadow:var(--sh); padding:12px 14px; display:flex; flex-direction:column; gap:6px; min-width:0;}
.slip .nm {font-weight:700; font-size:.9rem; color:var(--ink); line-height:1.3; display:flex; align-items:center;}
.slip .rl {font-size:.78rem; color:var(--ink3); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.slip .ln {display:flex; justify-content:space-between; align-items:center; gap:6px; font-size:.76rem; color:var(--ink2);}

/* pipeline */
.pipe {display:flex; align-items:center; overflow-x:auto; padding:4px 0 10px;}
.pipe .ar {flex:0 0 18px; height:2px; background:#cbd5e1; margin:0 2px;}
.pipe .par {display:flex; flex-direction:column; gap:6px; padding:22px 8px 8px; border-radius:var(--r); background:var(--live-tint); position:relative;}
.pipe .par::before {content:"parallel"; position:absolute; top:5px; left:10px; font-size:.68rem; font-weight:650; color:var(--live);}
.step {flex:0 0 auto; min-width:128px; max-width:170px; background:var(--stock); border-radius:var(--r-sm); box-shadow:var(--sh); padding:7px 10px; font-size:.76rem; line-height:1.4;}
.step .n {font-weight:700; color:var(--ink); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.step .d {color:var(--ink3); display:flex; justify-content:space-between; gap:6px;}

/* enterprise cards */
.ent {background:var(--stock); border-radius:var(--r); box-shadow:var(--sh); padding:12px 14px; display:flex; flex-direction:column; gap:5px;}
.ent .nm {font-weight:700; font-size:.95rem; color:var(--ink);}
.ent .ln {display:flex; justify-content:space-between; align-items:center; gap:8px; font-size:.78rem; color:var(--ink2);}

/* notices */
.notice {background:var(--wait-tint); border:1px solid #fde4b0; border-radius:var(--r-sm); padding:9px 12px; margin-bottom:8px; font-size:.84rem; color:var(--ink);}
.notice.critical {background:var(--alarm-tint); border-color:#fecaca;}
.notice.info {background:var(--stock); border-color:var(--rule);}
.notice .t {font-weight:700;}
.subtle {color:var(--ink3); font-size:.84rem;}

/* Streamlit widgets in the console grammar */
[class*="st-key-auth"] {background:var(--stock); border-radius:var(--r); box-shadow:var(--sh); padding:14px 16px 16px !important; gap:8px !important;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius:var(--r) !important;}
.stButton button, .stDownloadButton button, [data-testid="stPageLink"] a {border-radius:var(--r-sm) !important; font-weight:650;}
.stButton button[kind="secondary"] {background:var(--stock); border:1px solid #cbd5e1; color:var(--ink);}
.stButton button[kind="secondary"]:hover {border-color:var(--act); color:var(--act);}
.stButton button[kind="primary"] {background:var(--act); border:1px solid var(--act);}
.stButton button[kind="primary"]:hover {background:var(--act-h); border-color:var(--act-h);}
[data-testid="stTabs"] [data-baseweb="tab-list"] {gap:20px; border-bottom:1px solid var(--rule);}
[data-testid="stTabs"] button p {font-weight:600; font-size:.9rem;}
[data-testid="stMetric"] {background:var(--stock); border-radius:var(--r); box-shadow:var(--sh); padding:10px 14px;}
[data-testid="stExpander"] details {border-radius:var(--r) !important; background:var(--stock); border-color:var(--rule) !important;}
[data-testid="stAlert"] {border-radius:var(--r-sm) !important;}
[data-testid="stDataFrame"] {border-radius:var(--r); overflow:hidden; box-shadow:var(--sh);}
[data-testid="stPlotlyChart"] {background:var(--stock); border-radius:var(--r); box-shadow:var(--sh); padding:8px 10px 4px; overflow:hidden;}
[data-testid="stButtonGroup"] > div {flex-wrap:wrap !important; overflow:visible !important;}
[data-testid="stButtonGroup"] button {border-radius:var(--r-sm) !important;}

/* sidebar */
section[data-testid="stSidebar"] [data-testid="stNavSectionHeader"] {color:#7fa3ba; font-size:.78rem; text-transform:none; letter-spacing:0; font-weight:650;}
section[data-testid="stSidebar"] a[data-testid="stSidebarNavLink"] {border-radius:var(--r-sm) !important;}
section[data-testid="stSidebar"] a[aria-current="page"] {background:#17465f !important;}
section[data-testid="stSidebar"] a[aria-current="page"] span {color:#fff !important; font-weight:650;}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {color:#a7c0d0;}
/* ponytail: brand drawn in the sidebar header via CSS so it sits above the page nav without an image logo */
section[data-testid="stSidebar"] [data-testid="stLogoSpacer"] {display:flex; flex-direction:column; justify-content:center; min-width:0; flex:1 1 auto;}
section[data-testid="stSidebar"] [data-testid="stLogoSpacer"]::before {content:"Cement Dispatch Control"; font-size:1rem; font-weight:700; color:#fff; white-space:nowrap; line-height:1.25;}
section[data-testid="stSidebar"] [data-testid="stLogoSpacer"]::after {content:"Multi-enterprise decision support"; font-size:.74rem; color:#a7c0d0; white-space:nowrap; line-height:1.3;}
</style>
"""

STATUS = {"Completed": "ok", "online": "ok", "Approved": "ok", "synced": "ok", "Running": "run", "Waiting for response": "wait",
          "Requires human approval": "appr", "stale": "wait", "degraded": "wait", "Failed": "fail", "offline": "fail",
          "Rejected": "fail", "Idle": "idle", "Superseded": "idle", "not synced": "idle"}
ENT = {"manufacturer": ("MFG", "#1d4ed8"), "shipping": ("SHP", "#0369a1"), "distribution": ("DST", "#92400e"),
       "supplier": ("SUP", "#5b21b6"), "global": ("GLB", "#0b1b33"), "orchestrator": ("GLB", "#0b1b33"),
       "management": ("MGT", "#3b4a63"), "event-bus": ("EVT", "#b45309")}
ENT_NAME = {"manufacturer": "Cement Manufacturing", "shipping": "Shipping & Logistics", "distribution": "Distribution",
            "supplier": "Supplier & Procurement", "global": "Global Orchestrator", "orchestrator": "Global Orchestrator",
            "management": "Management", "event-bus": "Event bus"}
PARALLEL = {"Stock Monitoring Agent", "ML Forecasting Agent", "Fleet Tracking Agent", "Demand & Priority Agent",
            "Distribution Agent (extension)", "Procurement Agent (extension)"}


def e(x):
    return html.escape(str(x if x is not None else ""))


def mark(status):
    return f'<span class="mk m-{STATUS.get(status, "idle")}"></span>'


def badge(text):
    return f'<span class="st s-{STATUS.get(text, "idle")}">{mark(text)}{e(text)}</span>'


def chip(enterprise):
    code, color = ENT.get(enterprise, (str(enterprise or "")[:3].upper(), "#3b4a63"))
    return f'<span class="ec" style="color:{color}" title="{e(ENT_NAME.get(enterprise, enterprise))}">{code}</span>'


def stamp(status):
    cls = {"Approved": "", "Rejected": "rej"}.get(status, "sup")
    return f'<span class="stamp {cls}">{e(status)}</span>'


def hhmmss(ts):
    ts = str(ts or "")
    return ts[11:19] if len(ts) > 11 else (ts or "-")


def header(title, subtitle="", synthetic=True):
    from i18n import T
    title, subtitle = T(title), T(subtitle)
    flag = f'<span class="flag">{T("Synthetic data")}</span>' if synthetic else ""
    st.markdown(f'<div class="ph"><div class="tl"><h1>{e(title)}</h1>{flag}</div><div class="sub">{subtitle}</div></div>', unsafe_allow_html=True)


def kpis(items, cols=None):
    """Ledger strip. items: (label, value, sub, tone[, icon]); tone bad | warn | appr, anything else plain."""
    cells = []
    for it in items:
        label, value, sub, tone = (list(it) + ["", ""])[:4]
        cells.append(f'<div class="f {e(tone)}"><div class="lbl" title="{e(label)}">{e(label)}</div>'
                     f'<div class="v">{e(value)}</div><div class="s" title="{e(sub)}">{e(sub)}</div></div>')
    st.markdown(f'<div class="ledger">{"".join(cells)}</div>', unsafe_allow_html=True)


def section(title, caption=""):
    from i18n import T
    title, caption = T(title), T(caption)
    st.markdown(f'<div class="sec"><span class="t">{e(title)}</span><span class="c">{caption}</span></div>', unsafe_allow_html=True)


def alert(title, body="", source="", severity="warning"):
    sev = severity if severity in ("critical", "info") else ""
    st.markdown(f'<div class="notice {sev}"><span class="t">{e(title)}</span> {e(body)} <span class="subtle">{e(source)}</span></div>',
                unsafe_allow_html=True)


BADGE = {"Orchestrator Agent": "orchestrator", "Stock Monitoring Agent": "stock_monitoring", "ML Forecasting Agent": "ml_forecasting",
         "Demand & Priority Agent": "demand_priority", "Fleet Tracking Agent": "fleet_tracking", "Dispatch Planner Agent": "dispatch_planner",
         "Narrator Agent": "narrator", "Distribution Agent (extension)": "distribution", "Procurement Agent (extension)": "procurement"}


def agent_icon(name, size=34):
    """ChatGPT-drawn badge that shows what the agent does (static files in frontend/static)."""
    src = f"app/static/agents/{BADGE[name]}.png" if name in BADGE else ("app/static/icons/weather.png" if "Weather" in name else "")
    return f'<img src="{src}" width="{size}" height="{size}" style="vertical-align:middle;margin-right:8px;border-radius:6px">' if src else ""


def agent_card(a):
    ext = '<span class="tag">extension</span>' if a.get("origin") not in (None, "", "proposal") else ""
    ms = a.get("last_duration_ms")
    note = a.get("last_log") or a.get("role")
    return (f'<div class="slip"><div class="ln"><span>{chip(a.get("host"))}{ext}</span>{badge(a.get("status") or "Idle")}</div>'
            f'<div class="nm">{agent_icon(a.get("name"))}{e(a.get("name"))}</div><div class="rl" title="{e(note)}">{e(note)}</div>'
            f'<div class="ln"><span>Last run {e(hhmmss(a.get("last_run")))}</span>'
            f'<span>{f"{ms:,.0f} ms" if isinstance(ms, (int, float)) else "not run"}</span></div></div>')


def agent_grid(agents):
    return '<div class="slips">' + "".join(agent_card(a) for a in agents) + "</div>"


def _step(s):
    ms = s.get("duration_ms")
    return (f'<div class="step" title="{e(s.get("agent"))}"><div class="n">{e(s.get("agent"))}</div>'
            f'<div class="d"><span>{chip(s.get("enterprise"))}</span><span>{f"{ms:,.0f} ms" if isinstance(ms, (int, float)) else ""}</span></div>'
            f'{badge(s.get("status") or "Idle")}</div>')


def pipeline(steps):
    """Route slip: Event > Orchestrator > [parallel workers] > Planner > Narrator > Approval."""
    out, group = [], []
    for s in list(steps) + [None]:
        if s is not None and s.get("agent") in PARALLEL:
            group.append(_step(s))
            continue
        if group:
            out.append(f'<div class="par">{"".join(group)}</div>')
            group = []
        if s is not None:
            out.append(_step(s))
    return '<div class="pipe">' + '<div class="ar"></div>'.join(out) + "</div>"


def segments(steps):
    """Split a run's steps into planning cycles (a replanning run has two)."""
    segs, cur = [], []
    for s in steps:
        if s["agent"] == "Event Detected" and any(x["agent"] == "Orchestrator Agent" for x in cur):
            segs.append(cur)
            cur = []
        cur.append(s)
    return segs + ([cur] if cur else [])


def message_bubble(m):
    return (f'<div class="lg {e(m.get("type"))}"><div class="tm">{e(hhmmss(m.get("ts")))}</div><div>'
            f'<div class="rt2">{chip(m.get("from_enterprise"))} <b>{e(m.get("from"))}</b> &rarr; {chip(m.get("to_enterprise"))} '
            f'<b>{e(m.get("to"))}</b> &middot; {e(m.get("type"))}</div><div class="tx">{e(m.get("content"))}</div></div></div>')


def message_log(msgs):
    return '<div class="log">' + "".join(message_bubble(m) for m in msgs) + "</div>"


def guard(view):
    r = role()
    if view not in ROLES[r]["views"]:
        st.warning(f"Role **{r}** is not authorised to view this environment. Switch role in the sidebar.")
        st.stop()


def tab_allowed(name):
    tabs = ROLES[role()]["tabs"]
    return tabs == "all" or name in tabs


def check(data):
    if data is None:
        st.stop()
    if denied(data):
        st.error(f"Access denied by enterprise data-sharing policy: {data['__denied__']}")
        return False
    return True


def df(rows, cols=None):
    d = pd.DataFrame(rows)
    return d[cols] if cols and len(d) else d


def fmt(v, nd=1, pct=False):
    if v is None:
        return "n/a"
    return f"{v * 100:.{nd}f}%" if pct else (f"{v:,.{nd}f}" if isinstance(v, float) else f"{v:,}")
