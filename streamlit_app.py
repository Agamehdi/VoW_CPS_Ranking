"""Rumaila | Pattern Waterflood and Value of Water.

Run locally:      streamlit run streamlit_app.py
Streamlit Cloud:  push streamlit_app.py + requirements.txt to GitHub.
No field data is stored here. Every file is uploaded in the sidebar.
"""
from __future__ import annotations

import functools
import io
import re
import zipfile
from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import shapefile  # pyshp
import streamlit as st
from shapely.geometry import LineString, Point, box as shapely_box, shape
from shapely.ops import unary_union

st.set_page_config(page_title="Rumaila | Value of Water", page_icon="💧", layout="wide")

# ----------------------------------------------------------------------------
# Rumaila Light
# ----------------------------------------------------------------------------
BG, CARD, NAVY, TEXT = "#F5F6F1", "#FFFFFF", "#12324A", "#4A5B6A"
GREEN, RED, BLUE, BAND, LINE = "#14784F", "#C93A30", "#1F5F8B", "#E0EDE5", "#E3E7E1"
HEAD_FONT = "'Space Grotesk', 'Inter', sans-serif"
BODY_FONT = "'Inter', 'Segoe UI', sans-serif"
RES_COLORS = {"Mishrif": "#1C9A6C", "Main Pay": "#7C5CC4", "Upper Shale": "#C9761A"}
OTHER_COLOR = "#8A97A1"
SEQ = [[0, "#EAF3EC"], [0.25, "#BBDCC7"], [0.5, "#7DBB97"], [0.75, "#3C9268"], [1, "#0B5135"]]
DIV = [[0, RED], [0.25, "#E6A39D"], [0.5, "#EEF0EC"], [0.75, "#94B6CE"], [1, BLUE]]

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;700&display=swap');
.stApp {{background:{BG};}}
[data-testid="stHeader"] {{background:transparent;}}
.block-container {{padding-top:2.2rem; padding-bottom:2rem; max-width:1480px;}}
.stApp p, .stApp label, .stApp li, .stApp input, .stApp button, .stApp td, .stApp th {{font-family:{BODY_FONT};}}
[data-testid="stSidebar"] {{background:{CARD}; border-right:1px solid {LINE};}}
.top {{color:{GREEN}; font:600 12.5px {BODY_FONT}; letter-spacing:.17em; text-transform:uppercase;}}
.head {{display:flex; justify-content:space-between; align-items:flex-end; gap:32px; margin:18px 0 16px;}}
.head > div:first-child {{flex:1;}}
.stApp .head h1 {{font:700 28px/1.2 {HEAD_FONT}; color:{NAVY}; margin:6px 0 0; padding:0; letter-spacing:-.01em; }}
.head .note {{color:{TEXT}; font:400 12.5px/1.5 {BODY_FONT}; text-align:right; max-width:310px;}}
.card {{background:{CARD}; border-radius:14px; box-shadow:0 2px 12px rgba(18,50,74,.07); padding:18px 20px; margin-bottom:16px;}}
.ct {{font:700 16px/1.3 {HEAD_FONT}; color:{NAVY};}}
.cs {{font:400 12.5px/1.5 {BODY_FONT}; color:{TEXT}; margin:2px 0 10px;}}
.kpis {{display:grid; grid-template-columns:repeat(auto-fit,minmax(165px,1fr)); gap:14px; margin-bottom:16px;}}
.kpi {{background:{CARD}; border-radius:14px; box-shadow:0 2px 12px rgba(18,50,74,.07); padding:14px 18px;}}
.kpi .l {{font:500 12px {BODY_FONT}; color:{TEXT};}}
.kpi .v {{font:700 24px/1.35 {HEAD_FONT}; color:{NAVY};}}
.kpi .v small {{font:500 13px {BODY_FONT}; color:{TEXT};}}
.kpi .n {{font:400 12px {BODY_FONT}; color:{TEXT};}}
.wrap {{overflow-x:auto;}}
table.r {{width:100%; border-collapse:collapse; margin:0; border:0;}}
table.r th {{font:600 11.5px/1.35 {BODY_FONT}; color:{TEXT}; text-align:right; padding:6px 10px; border:0; border-bottom:1.5px solid {NAVY}; vertical-align:bottom; white-space:nowrap;}}
table.r td {{font:500 13px {BODY_FONT}; color:{NAVY}; text-align:right; padding:10px 8px; border:0; border-bottom:1px solid {LINE}; white-space:nowrap; font-variant-numeric:tabular-nums;}}
table.r .left {{text-align:left;}}
table.r tr:last-child td {{border-bottom:0;}}
table.r tr.total td {{background:{BAND}; font-weight:700;}}
table.r td.rank {{font:700 19px {HEAD_FONT}; color:{GREEN}; text-align:left; width:34px;}}
table.r td.name {{font:700 15px {HEAD_FONT}; text-align:left;}}
.halves {{display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,450px),1fr)); gap:0 28px; align-items:start;}}
.halves table.r td {{padding:8px 3px; font-size:12px;}}
.halves .pill {{padding:3px 7px;}}
.halves table.r th {{padding:6px 3px; font-size:11px;}}
.halves table.r td.rank {{font-size:16px; width:28px;}}
.bar {{display:flex; align-items:center; gap:10px;}}
.bar i {{display:block; flex:none; height:14px; border-radius:0 4px 4px 0; background:{GREEN};}}
.bar b {{font:700 15px {HEAD_FONT}; color:{NAVY};}}
.pill {{display:inline-block; border-radius:20px; padding:3px 10px; font:600 11.5px {BODY_FONT}; color:#fff;}}
.pd {{background:{RED};}} .po {{background:{GREEN};}} .pe {{background:{BLUE};}} .pn {{background:#6E7C87;}}
.msg {{font:700 14.5px/1.45 {BODY_FONT}; color:{NAVY}; margin:8px 0 2px;}}
.band {{background:{BAND}; border-radius:10px; padding:9px 16px; margin:0 0 16px; font:400 12.5px/1.7 {BODY_FONT}; color:{NAVY};}}
.band > span {{margin-right:20px;}}
.foot {{display:flex; justify-content:space-between; color:{TEXT}; font:400 12px {BODY_FONT}; border-top:1px solid {LINE}; padding-top:10px; margin-top:22px;}}
.it {{display:flex; justify-content:space-between; align-items:center; gap:10px; padding:7px 0; border-bottom:1px solid {LINE}; font:500 13px {BODY_FONT}; color:{NAVY};}}
.it:last-child {{border-bottom:0;}}
.it em {{font-style:normal; color:{TEXT}; font-size:12px;}}
.st-key-cards [data-testid="stPlotlyChart"], [class*="st-key-card_"] {{background:{CARD}; border-radius:14px; box-shadow:0 2px 12px rgba(18,50,74,.07); padding:16px 18px;}}
[class*="st-key-card_"] {{margin-bottom:4px;}}
</style>
"""

# ----------------------------------------------------------------------------
# Input definitions: matched without regard to case or punctuation
# ----------------------------------------------------------------------------
FIELDS = {
    "Pattern": ["Pattern Name", "Pattern", "Pattern ID"],
    "Reservoir": ["Reservoir", "Reservoir Name", "Resevoir", "Resevoir Name", "Reservior", "Reservoir Type"],
    "Manifold": ["Manifold", "Manifold Name", "Injection Manifold", "Manifold ID"],
    "PWRI": ["PWRI", "PWRI Name", "PWRI System", "PWRI Station"],  # optional
    "Oil": ["Produced Oil (stb)", "Produced Oil", "Oil Production (stb)", "Oil Volume"],
    "Water": ["Produced Water (stb)", "Produced Water", "Water Production (stb)"],
    "Injection": ["Injected Water (stb)", "Injected Water", "Water Injection (stb)", "Water Injected"],
    "VRR": ["VRR", "Voidage Replacement Ratio"],
    "Pressure": ["Average of Res P", "Average Reservoir Pressure", "Reservoir Pressure"],
    "Psat": ["Average of P Sat", "Average Saturation Pressure", "Bubble Point Pressure"],
    "FBHP trend": ["Avg. FBHP Trend (psi/day)", "FBHP Trend (psi/day)", "Average FBHP Trend"],
    "Agreed": ["Agreed Target (stb)", "Agreed Target"],
    "RMT": ["RMT Target (stb)", "RMT Target"],
}
REQUIRED = ["Pattern", "Oil", "Water", "Injection"]
TEXT_FIELDS = ("Pattern", "Reservoir", "Manifold", "PWRI")
RESERVOIRS = {"mishrif": "Mishrif", "mish": "Mishrif", "mainpay": "Main Pay", "mp": "Main Pay",
              "uppershale": "Upper Shale", "us": "Upper Shale", "nahrumr": "Nahr Umr", "nu": "Nahr Umr",
              "4thpay": "4th Pay", "fourthpay": "4th Pay", "4p": "4th Pay"}
DEFAULT_BO = {"Mishrif": 1.25, "Main Pay": 1.43, "Upper Shale": 1.36}


def keyify(s: object) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(s).lower())


def find_col(frame: pd.DataFrame, names: list[str]) -> str | None:
    have = {keyify(c): c for c in reversed(list(frame.columns))}
    return next((have[keyify(n)] for n in names if keyify(n) in have), None)


def reservoir_name(v: object) -> str:
    if pd.isna(v) or not str(v).strip():
        return "Unspecified"
    return RESERVOIRS.get(keyify(v), str(v).strip())


def to_num(s: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(s):
        return s.astype(float)
    return pd.to_numeric(s.astype("string").str.replace(r"[,%\s]", "", regex=True), errors="coerce").astype(float)


def pattern_cps(name: str) -> str:
    # CSP is a known spelling slip of CPS in the source list (B-CSP4-i9-R-856)
    m = re.search(r"(?<![A-Z0-9])(?:CPS|CSP)[\s_-]*(\d+)", name.upper())
    return f"CPS{int(m.group(1))}" if m else "Unassigned"


def clean_manifold(v: object) -> str:
    m = re.fullmatch(r"CPS[\s_-]*(\d+)\s*[/\\]\s*([A-Z0-9-]+)", "" if pd.isna(v) else str(v).strip().upper())
    return f"CPS-{int(m.group(1))}/{m.group(2)}" if m else "Unmapped"


def clean_pwri(v: object) -> str:
    """PWRI1, pwri-1, 1 and 1.0 all give PWRI1. Empty cells and other text give no PWRI."""
    m = re.fullmatch(r"(?:PWRI)?[\s_-]*0*([1-9]\d*)(?:\.0)?", "" if pd.isna(v) else str(v).strip().upper())
    return f"PWRI{m.group(1)}" if m else ""


def pwri_manifold(pwri: str, manifold: str) -> str:
    """PWRI1 with CPS-1/SM01 = PWRI1-SM. Other manifolds keep their number: PWRI1-FM05."""
    part = manifold.split("/")[-1]
    return f"{pwri}-{'SM' if part == 'SM01' else part}"


def well_key(v: object) -> str:
    """R-024 = R24, Ru-061 = RU61. R and Ru stay separate; so do sidetracks."""
    m = re.fullmatch(r"(RU|R)0*(\d+)([A-Z]{0,2})", re.sub(r"[^A-Z0-9]", "", str(v).upper()))
    return "".join(m.groups()) if m else ""


def pattern_well(name: str) -> str:
    hit = re.findall(r"(?<![A-Z0-9])(?:RU|R)[-_ ]?\d{1,4}[A-Z]{0,2}(?![A-Z0-9])", name.upper())
    return well_key(hit[0]) if len(hit) == 1 else ""


# ----------------------------------------------------------------------------
# Loading
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def read_book(data: bytes, name: str) -> dict[str, pd.DataFrame]:
    if name.lower().endswith(".csv"):
        return {"CSV": pd.read_csv(io.BytesIO(data))}
    return pd.read_excel(io.BytesIO(data), sheet_name=None)


def usable_sheets(book: dict[str, pd.DataFrame]) -> list[str]:
    return [n for n, f in book.items() if all(find_col(f, FIELDS[k]) is not None for k in REQUIRED)]


def standardise(raw: pd.DataFrame) -> pd.DataFrame:
    cols = {k: find_col(raw, a) for k, a in FIELDS.items()}
    if cols["Reservoir"] is None:  # header overwritten, e.g. 'Mishrif' instead of 'Reservoir'
        for c in raw.columns:
            v = raw[c].dropna().astype(str).map(keyify)
            if len(v) and v.isin(RESERVOIRS).mean() >= 0.8:
                cols["Reservoir"] = c
                break
    d = pd.DataFrame(index=raw.index)
    for k, c in cols.items():
        d[k] = (raw[c] if c is not None else np.nan) if k in TEXT_FIELDS else (to_num(raw[c]) if c is not None else np.nan)
    d["Excel row"] = np.arange(len(d)) + 2
    d = d[d["Pattern"].notna() & d["Pattern"].astype(str).str.strip().ne("")].copy()
    d["Pattern"] = d["Pattern"].astype(str).str.strip()
    d["Reservoir"] = d["Reservoir"].map(reservoir_name)
    d["Manifold source"] = d["Manifold"].fillna("").astype(str)
    d["Manifold"] = d["Manifold"].map(clean_manifold)
    d["PWRI"] = d["PWRI"].map(clean_pwri).astype(object)
    d["CPS"] = d["Pattern"].map(pattern_cps)
    d["Panel"] = d["Pattern"].str.extract(r"^([A-H])-C[PS]{2}", expand=False).fillna("")
    d["Well"] = d["Pattern"].map(pattern_well)
    # A pressure of 0 in the list means "no survey", not 0 psi
    for c in ("Pressure", "Psat"):
        d[c] = d[c].where(d[c] > 0)
    d["Margin"] = d["Pressure"] - d["Psat"]
    return d.reset_index(drop=True)


@st.cache_data(show_spinner=False)
def read_shapes(files: tuple[tuple[str, bytes], ...]) -> list[dict]:
    """Every polygon of every layer in the ZIP(s) as {layer, kind, name, id, res, rings}."""
    out = []
    for _, blob in files:
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            names = {n.lower(): n for n in z.namelist() if "__MACOSX" not in n}
            for low, real in names.items():
                if not low.endswith(".shp"):
                    continue
                part = {e: names.get(low[:-3] + e) for e in ("shx", "dbf")}
                if part["dbf"] is None:
                    raise ValueError(f"{real}: the matching .dbf is missing from the ZIP")
                rd = shapefile.Reader(shp=io.BytesIO(z.read(real)), dbf=io.BytesIO(z.read(part["dbf"])),
                                      shx=io.BytesIO(z.read(part["shx"])) if part["shx"] else None)
                fields = [f[0] for f in rd.fields if f[0] != "DeletionFlag"]
                look = {keyify(f): f for f in fields}
                layer = real.rsplit("/", 1)[-1][:-4]
                panel_f = look.get("panel")
                res_f, id_f = look.get("reservoir"), look.get("id")
                name_f = next((look[k] for k in ("patternname", "pattern", "patternid", "name") if k in look), None)
                for i, sr in enumerate(rd.iterShapeRecords(), 1):
                    if sr.shape.shapeType not in (5, 15, 25):
                        continue
                    rec = sr.record.as_dict()
                    g = shape(sr.shape.__geo_interface__)
                    g = g if g.is_valid else g.buffer(0)
                    res = reservoir_name(rec[res_f]) if res_f else next(
                        (v for k, v in RESERVOIRS.items() if len(k) > 3 and k in keyify(layer)), "Unspecified")
                    out.append(dict(layer=layer, kind="panel" if panel_f else "pattern", res=res,
                                    id=int(rec[id_f]) if id_f and rec[id_f] is not None else i,
                                    name=str(rec[panel_f] if panel_f else (rec[name_f] if name_f else "") or "").strip(),
                                    geo=g))
    return out


def read_link_file(book: dict[str, pd.DataFrame]):
    """Returns (wells, cps, mapping) from a coordinate register or a Pattern-to-Shape table."""
    wells = cps = mapping = None
    for sheet, f in book.items():
        pat, sid = find_col(f, FIELDS["Pattern"]), find_col(f, ["Shape ID", "ShapeID", "Polygon ID"])
        if pat is not None and sid is not None:
            mapping = pd.DataFrame({"Pattern": f[pat].astype(str).str.strip(), "Shape ID": to_num(f[sid])}).dropna()
            continue
        x, y = find_col(f, ["X", "Easting", "UTM X"]), find_col(f, ["Y", "Northing", "UTM Y"])
        n = find_col(f, ["Coordinate ID", "UNIQUE_ID", "Well", "Well Name", "Well ID", "Name", "CPS"])
        if x is None or y is None or n is None:
            continue
        t = pd.DataFrame({"id": f[n].astype(str).str.strip(), "X": to_num(f[x]), "Y": to_num(f[y])}).dropna()
        is_cps = t["id"].str.upper().str.match(r"CPS[\s_-]*\d+$")
        if is_cps.any():
            c = t[is_cps].copy()
            c["CPS"] = c["id"].map(pattern_cps)
            cps = c if cps is None else pd.concat([cps, c])
        w = t[~is_cps].copy()
        split = w["id"].str.rsplit("_", n=1)
        w["Well"] = split.str[0].map(well_key)
        w["Reservoir"] = [reservoir_name(s[1]) if len(s) > 1 else "" for s in split]
        w = w[w["Well"].ne("")]
        if len(w):
            wells = w if wells is None else pd.concat([wells, w])
    return wells, cps, mapping


def link_patterns(d: pd.DataFrame, shapes: list[dict], wells, mapping) -> pd.DataFrame:
    """Shape ID for each Pattern: name in shapefile > mapping table > well location inside polygon."""
    d = d.copy()
    d["Shape ID"], d["Link"], d["X"], d["Y"] = np.nan, "", np.nan, np.nan
    polys = [s for s in shapes if s["kind"] == "pattern"]
    by_res = {r: [s for s in polys if s["res"] == r] for r in {s["res"] for s in polys}}
    by_name = {(s["res"], keyify(s["name"])): s["id"] for s in polys if s["name"]}
    maps = dict(zip(mapping["Pattern"].map(keyify), mapping["Shape ID"])) if mapping is not None else {}
    exact, anyres = {}, {}
    if wells is not None:
        exact = wells.groupby(["Well", "Reservoir"])[["X", "Y"]].median().to_dict("index")
        anyres = wells.groupby("Well")[["X", "Y"]].median().to_dict("index")
    for i, r in d.iterrows():
        k, layer = keyify(r["Pattern"]), by_res.get(r["Reservoir"], [])
        base = re.sub(r"[XYZ]$", "", r["Well"])
        xy = exact.get((r["Well"], r["Reservoir"])) or anyres.get(r["Well"]) or \
            exact.get((base, r["Reservoir"])) or anyres.get(base)
        if xy and r["Well"]:
            d.at[i, "X"], d.at[i, "Y"] = xy["X"], xy["Y"]
        if (r["Reservoir"], k) in by_name:
            d.at[i, "Shape ID"], d.at[i, "Link"] = by_name[(r["Reservoir"], k)], "Name in shapefile"
        elif k in maps:
            if maps[k] in {s["id"] for s in layer}:
                d.at[i, "Shape ID"], d.at[i, "Link"] = maps[k], "Mapping table"
        elif xy and r["Well"]:
            p = Point(xy["X"], xy["Y"])
            hit = next((s for s in layer if s["geo"].covers(p)), None)
            if hit:
                d.at[i, "Shape ID"], d.at[i, "Link"] = hit["id"], "Well location"
    return d


# ----------------------------------------------------------------------------
# Value of Water
# ----------------------------------------------------------------------------
def add_vow(d: pd.DataFrame, bo: dict, bwi: float, bwp: float, dgor: float, bg: float) -> pd.DataFrame:
    """VoW = Bwi*Qo / (Bo*Qo + Bwp*Qw + Bg*(Rp-Rs)*Qo)."""
    d = d.copy()
    oil, wat = d["Oil"].fillna(0), d["Water"].fillna(0)
    d["Bo"] = d["Reservoir"].map(bo)
    d["Offtake"] = oil * (d["Bo"] + dgor * bg) + wat * bwp
    d["Injecting"] = d["Injection"].fillna(0) > 0
    on = d["Injecting"]
    d["n_oil"], d["n_off"] = (bwi * oil).where(on, 0.0), d["Offtake"].where(on, 0.0)
    d["n_qo"], d["n_qw"] = oil.where(on, 0.0), wat.where(on, 0.0)
    # Reported VRR already holds the pattern voidage: voidage = injection / VRR
    ok = on & (d["VRR"] > 0)
    d["v_inj"], d["v_void"] = d["Injection"].where(ok, 0.0), (d["Injection"] / d["VRR"]).where(ok, 0.0)
    return d


def roll(d: pd.DataFrame, keys: list[str], days: float, target: str) -> pd.DataFrame:
    """Sum volumes first, then divide. Pattern ratios are never averaged."""
    g = d.groupby(keys, dropna=False)
    o = g[["Oil", "Water", "Injection", "Agreed", "RMT", "n_oil", "n_off", "n_qo", "n_qw", "v_inj", "v_void"]].sum()
    o["Patterns"], o["Injecting"] = g.size(), g["Injecting"].sum()
    o["Pressure"], o["Margin"], o["FBHP trend"] = g["Pressure"].mean(), g["Margin"].mean(), g["FBHP trend"].mean()
    o = o.reset_index()
    nz = lambda s: s.where(s > 0)
    o["VoW"] = o["n_oil"] / nz(o["n_off"])
    o["Water cut"] = o["n_qw"] / nz(o["n_qo"] + o["n_qw"])
    o["VRR"] = o["v_inj"] / nz(o["v_void"])
    for c in ("Oil", "Water", "Injection", "Agreed", "RMT"):
        o[c + " mbd"] = o[c] / days / 1000
    o["Target mbd"] = o[target + " mbd"]
    o["Delivery"] = o["Injection mbd"] / nz(o["Target mbd"])
    o["Gap mbd"] = o["Injection mbd"] - o["Target mbd"]
    o["Supported mbd"] = o["VoW"] * o["Injection mbd"]
    o["Oil on gap mbd"] = o["VoW"] * (-o["Gap mbd"]).clip(lower=0)
    return o


def cps_no(c: object) -> int:
    m = re.search(r"\d+", str(c))
    return int(m.group()) if m else 999


# ----------------------------------------------------------------------------
# Presentation helpers
# ----------------------------------------------------------------------------
def html(s: str):
    st.markdown(s, unsafe_allow_html=True)


def fmt(v, d=1, suffix="", sign=False) -> str:
    if v is None or pd.isna(v):
        return "–"
    v = 0.0 if abs(v) < 0.5 * 10 ** -d else v
    return f"{v:{'+' if sign else ''},.{d}f}{suffix}"


def head(top: str, title: str, note: str = ""):
    html(f'<div class="head"><div><div class="top">{escape(top)}</div><h1>{escape(title)}</h1></div>'
         f'<div class="note">{escape(note)}</div></div>')


def kpis(items: list[tuple]):
    html('<div class="kpis">' + "".join(
        f'<div class="kpi"><div class="l">{escape(l)}</div><div class="v">{escape(v)} <small>{escape(u)}</small></div>'
        f'<div class="n">{escape(n)}</div></div>' for l, v, u, n in items) + "</div>")


def status(delivery) -> tuple[str, str]:
    if pd.isna(delivery):
        return "No target", "pn"
    return ("Deficit", "pd") if delivery < 0.95 else (("Excess", "pe") if delivery > 1.05 else ("On target", "po"))


def pill(txt: str, cls: str) -> str:
    return f'<span class="pill {cls}">{escape(txt)}</span>'


def table(headers: list[str], rows: list[list[str]], left: int = 1, classes: dict[int, str] | None = None,
          total: bool = False) -> str:
    """Cells are ready HTML: callers escape anything that comes from a file."""
    classes = classes or {}
    th = "".join(f'<th class="{"left" if i < left else ""}">{h}</th>' for i, h in enumerate(headers))
    body = ""
    for n, r in enumerate(rows):
        last = total and n == len(rows) - 1
        body += f'<tr class="{"total" if last else ""}">' + "".join(
            f'<td class="{("left " if i < left else "") + classes.get(i, "")}">{c}</td>' for i, c in enumerate(r)) + "</tr>"
    return f'<div class="wrap"><table class="r"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def card(title: str, sub: str, body: str):
    html(f'<div class="card"><div class="ct">{escape(title)}</div><div class="cs">{escape(sub)}</div>{body}</div>')


def vow_bar(v: float, ceiling: float, width: int = 150) -> str:
    w = 0 if pd.isna(v) else max(2, width * min(v / ceiling, 1))
    return f'<div class="bar"><i style="width:{w:.0f}px"></i><b>{fmt(v, 3)}</b></div>'


def style(fig: go.Figure, x="", y="", height=420, legend=True) -> go.Figure:
    fig.update_layout(height=height, paper_bgcolor=CARD, plot_bgcolor=CARD, margin=dict(l=8, r=16, t=34 if legend else 12, b=8),
                      font=dict(family="Inter, Segoe UI, sans-serif", size=12.5, color=TEXT), showlegend=legend,
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, title_text="", itemsizing="constant"),
                      hoverlabel=dict(bgcolor=NAVY, font=dict(color="#fff", family="Inter, Segoe UI, sans-serif", size=12.5)),
                      bargap=0.28, bargroupgap=0.06, barcornerradius=4)
    ax = dict(gridcolor=LINE, zeroline=False, linecolor=LINE, automargin=True, title_font=dict(size=12.5, color=TEXT))
    fig.update_xaxes(title_text=x, **ax)
    fig.update_yaxes(title_text=y, **ax)
    return fig


def show(fig: go.Figure, key: str):
    st.plotly_chart(fig, width="stretch", theme=None, key=key, config={
        "displaylogo": False, "toImageButtonOptions": {"format": "png", "filename": key, "scale": 3}})


def footer(page: str, n: int, total: int):
    html(f'<div class="foot"><span>Rumaila · Pattern waterflood · {escape(page)}</span><span>{n} / {total}</span></div>')


LEGEND = (f'<div class="band"><span>{pill("Deficit", "pd")} injection below 95% of target</span>'
          f'<span>{pill("On target", "po")} 95 to 105%</span><span>{pill("Excess", "pe")} above 105%</span>'
          '<span><b>VoW</b> = oil supported per barrel of injected water</span><span>Rates in mbd</span></div>')

# ----------------------------------------------------------------------------
# Sidebar: inputs
# ----------------------------------------------------------------------------
html(CSS)
with st.sidebar:
    html('<div class="top">Input files</div>')
    up_data = st.file_uploader("1 · Pattern workbook", type=["xlsx", "csv"], help="The sheet with the pattern list is found automatically.")
    up_shp = st.file_uploader("2 · Map shapes (ZIP)", type=["zip"], accept_multiple_files=True,
                              help="ZIP with Panels and pattern shapefiles (.shp, .shx, .dbf).")
    up_link = st.file_uploader("3 · Well coordinates or pattern-to-shape table", type=["xlsx", "csv"],
                               help="Coordinate register (UNIQUE_ID, X, Y) or a table with Pattern and Shape ID. "
                                    "Needed only to colour the map pattern by pattern.")

if up_data is None:
    head("Rumaila · Pattern waterflood", "Where does the next barrel of water bring the most oil?",
         "Files stay in this session only. Nothing is stored in the app or in GitHub.")
    a, b, c = st.columns(3)
    for col, t, s, body in [
        (a, "1 · Pattern workbook", "Required", "Pattern Name, Reservoir, Manifold, produced oil, produced water, injected water, targets, VRR and pressures."),
        (b, "2 · Map shapes", "For the VoW map", "One ZIP with the Panels, Mishrif and Upper Shale pattern shapefiles."),
        (c, "3 · Well coordinates", "For pattern-by-pattern colours", "Coordinate register with UNIQUE_ID, X and Y, or a table with Pattern and Shape ID."),
    ]:
        with col:
            card(t, s, f'<div style="color:{TEXT};font-size:13px;line-height:1.55">{body}</div>')
    html('<div class="band">Start with the Pattern workbook in the left panel.</div>')
    st.stop()

try:
    book = read_book(up_data.getvalue(), up_data.name)
except Exception as e:
    st.error(f"The Pattern workbook could not be opened: {e}")
    st.stop()
sheets = usable_sheets(book)
if not sheets:
    st.error("No sheet has the four required columns: Pattern Name, Produced Oil (stb), Produced Water (stb), Injected Water (stb). "
             "Sheets found: " + ", ".join(book))
    st.stop()

with st.sidebar:
    sheet = st.selectbox("Worksheet", sheets) if len(sheets) > 1 else sheets[0]
    base = standardise(book[sheet])
    html('<div class="top" style="margin-top:14px">Basis</div>')
    days = st.number_input("Days in the reporting period", 1, 3660, 92,
                           help="Volumes in the workbook are period totals. They are divided by this number to give mbd. VoW does not depend on it.")
    target_name = st.radio("Compare injection with", ["Agreed target", "RMT target"], horizontal=True)
    target = "Agreed" if target_name.startswith("Agreed") else "RMT"
    html('<div class="top" style="margin-top:14px">Filters</div>')
    all_res = sorted(base["Reservoir"].unique())
    all_cps = sorted(base["CPS"].unique(), key=cps_no)
    f_res = st.multiselect("Reservoir", all_res, all_res)
    f_cps = st.multiselect("CPS", all_cps, all_cps)
    with st.expander("Fluid inputs for VoW"):
        bo = {r: st.number_input(f"Bo {r} (rb/stb)", 0.5, 5.0, DEFAULT_BO.get(r, 1.30), 0.01, format="%.3f", key=f"bo_{r}")
              for r in all_res}
        bwi = st.number_input("Bwi injected water (rb/stb)", 0.5, 2.0, 1.0, 0.01, format="%.3f")
        bwp = st.number_input("Bwp produced water (rb/stb)", 0.5, 2.0, 1.0, 0.01, format="%.3f")
        dgor = st.number_input("Free gas, Rp − Rs (scf/stb)", 0.0, 50000.0, 0.0, 10.0,
                               help="Leave at 0 when no gas data is available.")
        bg = st.number_input("Bg (rb/scf)", 0.0, 1.0, 0.005, 0.001, format="%.4f")

unknown = [r for r in all_res if r not in DEFAULT_BO]
if unknown:
    st.warning(f"No default Bo for {', '.join(unknown)}: 1.30 is used. Set it under Fluid inputs.")

shapes, wells, cps_xy, mapping = [], None, None, None
if up_shp:
    try:
        shapes = read_shapes(tuple((f.name, f.getvalue()) for f in up_shp))
    except Exception as e:
        st.error(f"The shape ZIP could not be read: {e}")
if up_link:
    try:
        wells, cps_xy, mapping = read_link_file(read_book(up_link.getvalue(), up_link.name))
        if wells is None and mapping is None:
            st.error("File 3 needs either UNIQUE_ID (or Well), X, Y columns or Pattern and Shape ID columns.")
    except Exception as e:
        st.error(f"File 3 could not be read: {e}")

work = base[base["Reservoir"].isin(f_res) & base["CPS"].isin(f_cps)]
if work.empty:
    st.warning("No patterns match the filters.")
    st.stop()
work = add_vow(link_patterns(work, shapes, wells, mapping), bo, bwi, bwp, dgor, bg)
CEIL = bwi / min(bo.values())  # highest possible VoW: dry oil with the lowest Bo

# One set of weights ranks the CPS, the manifolds and the slides. It is kept outside the widgets so every page uses it.
PRIO_NAMES = {"VoW": "VoW", "Margin": "Low pressure margin", "Supported mbd": "Supported oil", "VRR": "Low VRR"}
BASES = ["Priority score", "VoW only"]
ORDERS = ["CPS by CPS", "All manifolds together"]
kept = st.session_state.setdefault("kept", {"basis": BASES[0], "order": ORDERS[0], "use_pwri": False, "hide_del": False, "pw_VoW": 30, "pw_Margin": 30, "pw_Supported mbd": 25, "pw_VRR": 15})
for k_ in kept:
    if st.session_state.get(k_) is not None:
        kept[k_] = st.session_state[k_]
    else:
        st.session_state[k_] = kept[k_]
HAS_PWRI = bool(base["PWRI"].ne("").any())
USE_PWRI = HAS_PWRI and bool(kept["use_pwri"])  # no PWRI in the workbook: manifold names stay as they are
SHOW_DEL = not kept["hide_del"]
VOW_ONLY = kept["basis"] == BASES[1]
PRIO_W = {k: (100 if k == "VoW" else 0) if VOW_ONLY else kept[f"pw_{k}"] for k in PRIO_NAMES}
if not sum(PRIO_W.values()):
    PRIO_W = {k: 25 for k in PRIO_W}
WEIGHT_TEXT = "VoW only" if VOW_ONLY else ", ".join(f"{n} {100 * PRIO_W[k] / sum(PRIO_W.values()):.0f}%" for k, n in PRIO_NAMES.items() if PRIO_W[k])


def scored(g: pd.DataFrame) -> pd.DataFrame:
    """Score 0-100: weighted percentile rank on the four measures; ties go to the higher VoW."""
    num, den = 0.0, 0.0
    for k, wt in PRIO_W.items():
        q = g[k].rank(pct=True, ascending=k in ("VoW", "Supported mbd"))
        num, den = num + q.fillna(0) * wt, den + q.notna() * wt
    g["Score"] = 100 * num / den.where(den > 0)
    g["Missing"] = den < sum(PRIO_W.values())
    return g.sort_values(["Score", "VoW"], ascending=False).reset_index(drop=True)


def ranking_logic(n: int) -> list[tuple[str, str]]:
    """The ranking in three steps, in words that follow the current weights and order."""
    used = [k for k in PRIO_NAMES if PRIO_W[k]]
    why = {"VoW": "high VoW", "Margin": "low pressure above bubble point", "Supported mbd": "high supported oil (VoW × injection)", "VRR": "low VRR"}
    words = [why[k] for k in used]
    listed = " and ".join([", ".join(words[:-1]), words[-1]] if len(words) > 1 else words)
    by_cps = kept["order"] == ORDERS[0]
    return [
        ("1. Compare", f"Each row is one CPS, manifold and reservoir. The {n} rows are ranked against each other. Water goes first to {listed}."),
        ("2. Weight", f"{WEIGHT_TEXT}. The score is the {'rank' if len(used) == 1 else 'weighted average of these ranks'}, up to 100. Delivery is not in the score."),
        ("3. Order", ("CPS are ranked first, with the same weights. Inside each CPS the highest score comes first, so 1.2 is the second row of the first CPS."
                      if by_cps else "All rows are in one list, highest score first.") + " Equal scores: higher VoW first."),
    ]


def priority_groups() -> pd.DataFrame:
    g = roll(work, ["CPS", "Manifold", "Reservoir"], days, target)
    g = scored(g[g["VoW"].notna()].copy())
    g["Shown"] = g["Manifold"]
    if USE_PWRI:  # names only: groups and scores do not change
        on = work[work["Injecting"]].groupby(["CPS", "Manifold", "Reservoir"])["PWRI"].agg(lambda v: v.iloc[0] if v.nunique() == 1 else "")
        g["Shown"] = [pwri_manifold(on[k], k[1]) if on.get(k, "") and k[1] != "Unmapped" else k[1] for k in zip(g["CPS"], g["Manifold"], g["Reservoir"])]
    if kept["order"] == ORDERS[0]:  # CPS in ranking order, best group first inside each CPS
        g["C"] = g["CPS"].map(dict(zip(cps["CPS"], cps["Rank"])))
        g = g.sort_values(["C", "Score", "VoW"], ascending=[True, False, False]).reset_index(drop=True)
        g["No"] = g["C"].astype(int).astype(str) + "." + (g.groupby("C").cumcount() + 1).astype(str)
    else:
        g["No"] = [str(i + 1) for i in g.index]
    return g


field = roll(work.assign(All="All CPS"), ["All"], days, target).iloc[0]
cps = roll(work, ["CPS"], days, target)
cps = scored(cps[cps["VoW"].notna()].copy())
cps.insert(0, "Rank", cps.index + 1)
pat = roll(work, ["Pattern", "Reservoir", "CPS", "Manifold", "Panel"], days, target)
man = roll(work[work["Manifold"].ne("Unmapped")], ["Manifold"], days, target) if work["Manifold"].ne("Unmapped").any() else pat.iloc[0:0]
if len(man):
    man["CPS"] = man["Manifold"].str.extract(r"CPS-(\d+)", expand=False).map(lambda n: f"CPS{n}")
idle = int((~work["Injecting"]).sum())
if cps.empty:
    st.warning("None of the selected patterns has injection, so VoW cannot be calculated.")
    st.stop()

PAGES = ["Overview", "CPS Ranking", "VoW Map", "Manifolds", "Patterns", "Diagnostics", "Data & Method"]
nav_slot, deck_slot = st.columns([4, 1], vertical_alignment="center")
page = nav_slot.segmented_control("Page", PAGES, default="CPS Ranking", key="page", label_visibility="collapsed") or "CPS Ranking"
PN = PAGES.index(page) + 1
best, worst = cps.loc[cps["VoW"].idxmax()], cps.loc[cps["VoW"].idxmin()]
first, last = cps.iloc[0], cps.iloc[-1]
most = "the most: " if len(cps) > 1 else ""


# ----------------------------------------------------------------------------
def page_overview():
    head("Rumaila · Pattern waterflood",
         f"Injection is at {fmt(field['Delivery'] * 100, 0)}% of the {target_name}: {fmt(abs(field['Gap mbd']), 0)} mbd {'short' if field['Gap mbd'] < 0 else 'above'}" if pd.notna(field["Delivery"])
         else "Pattern waterflood overview",
         f"{len(work)} patterns, {int(field['Injecting'])} with injection. Average rates over {days} days.")
    wc_all = field["Water"] / (field["Oil"] + field["Water"]) if field["Oil"] + field["Water"] else np.nan
    kpis([
        ("Produced oil", fmt(field["Oil mbd"], 0), "mbd", "all patterns"),
        ("Water cut", fmt(wc_all * 100), "%", f"{fmt(field['Water mbd'], 0)} mbd water"),
        ("Injected water", fmt(field["Injection mbd"], 0), "mbd", f"{int(field['Injecting'])} patterns"),
        ("Agreed target", fmt(field["Agreed mbd"], 0), "mbd", f"{fmt(100 * field['Injection'] / field['Agreed'] if field['Agreed'] else np.nan, 0)}% delivered"),
        ("RMT target", fmt(field["RMT mbd"], 0), "mbd", f"{fmt(100 * field['Injection'] / field['RMT'] if field['RMT'] else np.nan, 0)}% delivered"),
        ("Value of Water", fmt(field["VoW"], 3), "stb/stb", "all injecting patterns"),
    ])
    with st.container(key="card_ov"):
        html('<div class="ct">Oil, produced water and injection by CPS</div><div class="cs">Average rate, mbd, all patterns</div>')
        c = roll(work, ["CPS"], days, target).sort_values("CPS", key=lambda s: s.map(cps_no))
        fig = go.Figure()
        for col, name, colr in [("Oil mbd", "Produced oil", GREEN), ("Water mbd", "Produced water", "#7FB2D6"), ("Injection mbd", "Injected water", BLUE)]:
            fig.add_bar(x=c["CPS"], y=c[col], name=name, marker_color=colr, text=c[col].map(lambda v: fmt(v, 0)), textposition="outside",
                        cliponaxis=False, hovertemplate="%{x}<br>" + name + ": %{y:,.1f} mbd<extra></extra>")
        show(style(fig, "", "mbd", 390).update_xaxes(showgrid=False), "overview_cps")
    r = roll(work, ["Reservoir"], days, target).sort_values("Oil", ascending=False)
    rows = [[escape(x["Reservoir"]), f"{x['Injecting']} of {x['Patterns']}", fmt(x["Oil mbd"]), fmt(x["Injection mbd"]), fmt(x["Target mbd"]),
             pill(*status(x["Delivery"])) + f" {fmt(x['Delivery'] * 100, 0, '%')}", fmt(x["Water cut"] * 100, 0, "%"), fmt(x["VRR"], 2),
             fmt(x["Margin"], 0), fmt(x["VoW"], 3)] for _, x in r.iterrows()]
    card("By reservoir", "Water cut, VRR and VoW use patterns with injection only",
         table(["Reservoir", "Patterns<br>injecting", "Oil<br>mbd", "Injection<br>mbd", f"{target_name}<br>mbd", "Delivered", "Water cut", "VRR",
                "Pressure above<br>bubble point, psi", "VoW<br>stb/stb"], rows))
    html(LEGEND)


# ----------------------------------------------------------------------------
def cps_title() -> str:
    if len(cps) < 2:
        return f"{first['CPS']}: VoW {first['VoW']:.3f}"
    if VOW_ONLY:
        return f"{first['CPS']} gives the most oil per barrel of water, {last['CPS']} the least"
    return f"{first['CPS']} comes first for water, then {cps.iloc[1]['CPS']}" + (f" and {cps.iloc[2]['CPS']}" if len(cps) > 2 else "")


def page_cps():
    head("CPS ranking · for Operations",
         cps_title(),
         f"Patterns with injection only. {idle} patterns without injection are left out of VoW.")
    short = cps.loc[cps["Gap mbd"].idxmin()]
    lost = cps.loc[cps["Oil on gap mbd"].idxmax()]
    kpis([
        ("First priority", first["CPS"], "", f"score {fmt(first['Score'], 0)}"),
        ("Highest VoW", best["CPS"], "", f"{best['VoW']:.3f} stb/stb"),
        ("Lowest VoW", worst["CPS"], "", f"{worst['VoW']:.3f} stb/stb"),
        ("All CPS", fmt(field["VoW"], 3), "stb/stb", f"{fmt(field['VoW'] * 10)} mbd oil per 10 mbd water"),
        ("Largest injection deficit", short["CPS"] if short["Gap mbd"] < 0 else "None", "", f"{fmt(-short['Gap mbd'])} mbd" if short["Gap mbd"] < 0 else ""),
        ("Most oil behind the deficit", lost["CPS"] if lost["Oil on gap mbd"] > 0 else "None", "", f"{fmt(lost['Oil on gap mbd'])} mbd oil"),
    ])

    with st.container(key="card_rank"):
        html('<div class="ct">Ranking basis</div><div class="cs">The same choice ranks the CPS table, the manifold table and the slides. '
             'High VoW, high supported oil, low pressure margin and low VRR raise the score.</div>')
        c = st.columns([1.5, 1, 1, 1, 1], vertical_alignment="bottom")
        c[0].radio("Rank by", BASES, horizontal=True, key="basis")
        for q, (k, name) in zip(c[1:], PRIO_NAMES.items()):
            q.number_input(f"{name}, weight", 0, 100, step=5, key=f"pw_{k}", disabled=VOW_ONLY)
    st.write("")

    def row(r, rank, name):
        return [rank, name, f"<b>{fmt(r['Score'], 0)}</b>" if "Score" in r else "", vow_bar(r["VoW"], CEIL, 120), fmt(r["Margin"], 0), fmt(r["Water cut"] * 100, 0, "%"),
                f"{r['Injecting']} of {r['Patterns']}", fmt(r["Injection mbd"]), fmt(r["Target mbd"]),
                pill(*status(r["Delivery"])) + f" {fmt(r['Delivery'] * 100, 0, '%')}", fmt(r["Gap mbd"], 1, sign=True),
                fmt(r["Oil on gap mbd"]), fmt(r["VRR"], 2)]
    rows = [row(r, str(r["Rank"]), escape(r["CPS"])) for _, r in cps.iterrows()]
    rows.append(row(field, "", "All CPS"))
    card("CPS ranking", f"Ranked by: {WEIGHT_TEXT}. Injection is compared with the {target_name}.",
         table(["", "CPS", "Score", "VoW, stb oil per stb water", "Margin<br>psi", "Water<br>cut", "Patterns<br>injecting", "Injection<br>mbd", "Target<br>mbd",
                "Delivered", "Excess / deficit<br>mbd", "Oil behind<br>deficit, mbd", "VRR"], rows, left=4, classes={0: "rank", 1: "name"}, total=True)
         + (f'<div class="msg">Closing the {escape(lost["CPS"])} deficit of {fmt(-lost["Gap mbd"])} mbd is worth {most}about '
            f'{fmt(lost["Oil on gap mbd"])} mbd of supported oil (deficit × VoW).</div>' if lost["Oil on gap mbd"] > 0 else ""))
    html(LEGEND)

    a, b = st.columns([1, 1], gap="medium")
    order = list(cps["CPS"])
    with a:
        cr = roll(work, ["CPS", "Reservoir"], days, target)
        res = [r for r in ["Mishrif", "Main Pay", "Upper Shale"] if r in set(cr["Reservoir"])] + sorted(set(cr["Reservoir"]) - {"Mishrif", "Main Pay", "Upper Shale"})
        look = {(x["CPS"], x["Reservoir"]): x for _, x in cr.iterrows()}

        def cell(c, r):
            x = look.get((c, r))
            if x is None or pd.isna(x["VoW"]):
                return '<span style="color:#9AA6AE">–</span>'
            return f'<b>{x["VoW"]:.3f}</b> <span style="color:{TEXT};font-size:11.5px">· {fmt(x["Injection mbd"], 0)} mbd</span>'
        card("What drives each CPS", "VoW and injection rate by reservoir",
             table(["CPS"] + res, [[escape(c)] + [cell(c, r) for r in res] for c in order], classes={0: "name"}))
    with b:
        with st.container(key="card_gap"):
            html(f'<div class="ct">Injection against {escape(target_name)}</div><div class="cs">Excess or deficit, mbd, in ranking order</div>')
            q = cps.iloc[::-1]
            fig = go.Figure(go.Bar(x=q["Gap mbd"], y=q["CPS"], orientation="h", marker_color=[RED if v < 0 else BLUE for v in q["Gap mbd"]],
                                   text=q["Gap mbd"].map(lambda v: fmt(v, 1, sign=True)), textposition="outside", cliponaxis=False,
                                   hovertemplate="%{y}: %{x:+.1f} mbd<extra></extra>"))
            style(fig, "mbd", "", 352, False).add_vline(x=0, line_color=NAVY, line_width=1)
            lo, hi = min(q["Gap mbd"].min(), 0), max(q["Gap mbd"].max(), 0)
            pad = max((hi - lo) * .16, .5)
            show(fig.update_xaxes(range=[lo - pad, hi + pad]).update_yaxes(showgrid=False), "cps_gap")

    st.write("")
    sel = st.selectbox("Open one CPS", order, index=order.index(lost["CPS"]), key="cps_open")
    s = cps[cps["CPS"] == sel].iloc[0]
    p = pat[(pat["CPS"] == sel)].copy()
    m = priority_groups()
    m = m[m["CPS"] == sel].sort_values(["Score", "VoW"], ascending=False)
    a, b = st.columns([1.12, 1], gap="medium")
    with a:
        card(f"{sel}: manifolds", "Same order as in the priority table",
             '<div class="halves">' + table(["Manifold", "Reservoir", "VoW", "Injection<br>mbd", "Delivered", "Oil behind<br>deficit, mbd"],
                   [[escape(x["Shown"]), escape(x["Reservoir"]), f"<b>{fmt(x['VoW'], 3)}</b>", fmt(x["Injection mbd"]),
                     pill(*status(x["Delivery"])) + f" {fmt(x['Delivery'] * 100, 0, '%')}", fmt(x["Oil on gap mbd"])] for _, x in m.iterrows()], left=3) + '</div>')
    with b:
        w = p[(p["Oil on gap mbd"] > 0)].nlargest(8, "Oil on gap mbd")
        body = table(["Pattern", "Reservoir", "VoW", "Deficit<br>mbd", "VRR", "Oil behind<br>deficit, mbd"],
                     [[escape(x["Pattern"]), escape(x["Reservoir"]), fmt(x["VoW"], 3), fmt(-x["Gap mbd"]), fmt(x["VRR"], 2), f"<b>{fmt(x['Oil on gap mbd'], 2)}</b>"]
                      for _, x in w.iterrows()], left=2)
        card(f"{sel}: patterns to bring back to target first", "Deficit × VoW, largest first",
             f'<div class="halves">{body}</div>' if len(w) else '<div class="cs">No injecting pattern is below target.</div>')
    priority()
    dl = cps[["Rank", "CPS", "Score", "VoW", "Water cut", "Injecting", "Patterns", "Oil mbd", "Injection mbd", "Agreed mbd", "RMT mbd", "Gap mbd", "Delivery", "Oil on gap mbd", "VRR", "Margin"]]
    st.download_button("Download CPS ranking (CSV)", dl.to_csv(index=False).encode("utf-8-sig"), "CPS_VoW_ranking.csv", "text/csv")


def priority():
    g = priority_groups()
    if g.empty:
        return
    c1, c2, c3, c4 = st.columns([1.5, .8, 1.25, .9], vertical_alignment="bottom")
    c3.toggle("PWRI names in Manifold", key="use_pwri", disabled=not HAS_PWRI,
              help="Shows PWRI1-SM in place of CPS-1/SM01 where the workbook has a PWRI. Ranking does not change. The slides follow this choice."
              if HAS_PWRI else "The workbook has no PWRI column, or it is empty. The manifold names are shown as they are.")
    c4.toggle("Hide Delivered", key="hide_del", help="Hides the Delivered column in this table and on the priority slide.")
    c1.radio("Manifold table order", ORDERS, horizontal=True, key="order")
    n = c2.radio("Rows", ["All", "Top 10"], horizontal=True, key="prio_n")
    view = g.head(10) if n == "Top 10" else g
    area = st.container()

    def half(q):
        return table(["", "CPS", "Manifold", "Reservoir", "Score", "VoW", "Oil<br>mbd", "Margin<br>psi", "VRR"] + ["Delivered"] * SHOW_DEL,
                     [[x["No"], escape(x["CPS"]), escape(x["Shown"]), escape(x["Reservoir"]), f"<b>{fmt(x['Score'], 0)}{'*' if x['Missing'] else ''}</b>",
                       fmt(x["VoW"], 3), fmt(x["Supported mbd"]), fmt(x["Margin"], 0), fmt(x["VRR"], 2)]
                      + ([pill(fmt(x["Delivery"] * 100, 0, "%"), status(x["Delivery"])[1])] if SHOW_DEL else []) for _, x in q.iterrows()], left=4, classes={0: "rank"})
    cut = (len(view) + 1) // 2
    with area:
        card("Water injection priority: CPS, manifold and reservoir",
             (f"Same CPS order as the ranking above; 1.2 = second manifold of the first CPS. " if kept["order"] == ORDERS[0] else "All manifolds in one list, highest score first. ")
             + f"Ranked by: {WEIGHT_TEXT}. Score 0 to 100 compares the {len(g)} groups. Oil = supported oil. Margin = pressure above bubble point."
             + (" Delivered: red deficit, green on target, blue excess." if SHOW_DEL else ""),
             f'<div class="halves">{half(view.iloc[:cut])}{half(view.iloc[cut:]) if len(view) > 1 else ""}</div>'
             + ('<div class="cs">* Pressure or VRR is missing; the score uses the remaining measures.</div>' if view["Missing"].any() else "")
             + '<div class="cs" style="margin:8px 0 0">A screening order. Check injectivity, fracture pressure, well integrity and manifold capacity before changing rates.</div>')


# ----------------------------------------------------------------------------
MAP_METRICS = {"Value of Water": ("VoW", 1, "", 3), "Injection excess / deficit (mbd)": ("Gap mbd", 1, " mbd", 1),
               "Water cut (%)": ("Water cut", 100, "%", 0), "VRR": ("VRR", 1, "", 2), "Pressure above bubble point (psi)": ("Margin", 1, " psi", 0)}


def scale_rgb(scale, t: float) -> str:
    t = float(np.clip(t, 0, 1))
    for (a, ca), (b, cb) in zip(scale[:-1], scale[1:]):
        if t <= b:
            f = (t - a) / (b - a)
            x, y = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (ca, cb))
            return "#" + "".join(f"{round(p + (q - p) * f):02X}" for p, q in zip(x, y))
    return scale[-1][1]


def rings(g):
    """One x/y path per geometry; None separates parts."""
    xs, ys = [], []
    for p in getattr(g, "geoms", [g]):
        x, y = p.exterior.xy
        xs += list(x) + [None]
        ys += list(y) + [None]
    return xs[:-1], ys[:-1]


def cps_points(polys: list[dict]) -> pd.DataFrame:
    """CPS in the filter that stand on the mapped area or within 6 km of it."""
    if cps_xy is None or not len(cps_xy) or not polys:
        return pd.DataFrame(columns=["CPS", "X", "Y"])
    x0, y0, x1, y1 = unary_union([s["geo"].envelope for s in polys]).bounds
    z = cps_xy[cps_xy["CPS"].isin(f_cps)].drop_duplicates("CPS")
    return z[z["X"].between(x0 - 6000, x1 + 6000) & z["Y"].between(y0 - 6000, y1 + 6000)]


def place_tags(points: pd.DataFrame, polys: list[dict], width: float):
    """CPS name tags sit on the nearest border between two pattern rows, so the values stay readable.
    Returns [(cps, x, y, tag y)] and the zones (x from, x to, y) that values must avoid."""
    tags, block = [], []
    for _, q in points.iterrows():
        ty = q["Y"]
        inside = next((s["geo"] for s in polys if s["geo"].covers(Point(q["X"], q["Y"]))), None)
        if inside is not None:
            ty = min((inside.bounds[1], inside.bounds[3]), key=lambda v: abs(v - q["Y"]))
        tags.append((q["CPS"], q["X"], q["Y"], ty))
        block += [(q["X"] - 500, q["X"] + 500, q["Y"]), (q["X"], q["X"] + width, ty)]
    return tags, block


def label_shift(g, panels: list[dict], block: list[tuple], need: float = .28) -> float:
    """Move a value up or down inside its polygon (share of the height) when a panel border or a CPS mark would cross it."""
    x0, y0, x1, y1 = g.bounds
    h, cx, cy = y1 - y0, g.centroid.x, g.centroid.y
    marks = [y for s in panels for y in (s["geo"].bounds[1], s["geo"].bounds[3]) if y0 < y < y1]
    marks += [y for a, b, y in block if a - .15 * h < cx < b + .15 * h and y0 - .2 * h < y < y1 + .2 * h]
    room = lambda o: min((abs(cy + o * h - y) / h for y in marks), default=1)
    return 0.0 if room(0) >= need else max((.25, -.25), key=room)


def page_map():
    if not shapes:
        head("Value of Water map", "Add the map shapes to see VoW by panel and pattern", "")
        html('<div class="band">Upload the ZIP with the Panels and pattern shapefiles in the left panel (input 2).</div>')
        return
    panels = [s for s in shapes if s["kind"] == "panel"]
    layers = [r for r in ["Mishrif", "Upper Shale"] if any(s["kind"] == "pattern" and s["res"] == r for s in shapes)]
    layers += sorted({s["res"] for s in shapes if s["kind"] == "pattern"} - set(layers))
    title_area = st.container()
    c1, c2, c3, c4 = st.columns([1.1, 1.5, 1.2, 1.2], vertical_alignment="bottom")
    res = c1.radio("Reservoir", layers, horizontal=True, key="map_res")
    label = c2.selectbox("Colour by", list(MAP_METRICS), key="map_metric")
    col, mul, unit, dec = MAP_METRICS[label]
    here = work[work["Reservoir"] == res]
    polys = [s for s in shapes if s["kind"] == "pattern" and s["res"] == res]
    linked = here[here["Shape ID"].notna()]
    level = c3.radio("Show by", ["Pattern", "Panel"], index=0 if len(linked) else 1, horizontal=True, key=f"map_level_{len(linked) > 0}")
    labels = c4.checkbox("Values on map", True, key="map_labels")
    if here.empty:
        st.info(f"No {res} patterns in the current filters.")
        return
    if level == "Pattern" and linked.empty:
        with title_area:
            head("Value of Water map", f"{res}: patterns are not linked to the shapes yet", "")
        html('<div class="band"><b>The pattern shapefile has only a number (ID) for each polygon, no pattern name.</b> Add the well coordinate register '
             'as input 3 and each pattern is placed in the polygon that contains its well. Or fill the Shape ID column in the table below and upload it as input 3.</div>')

    ids = roll(linked, ["Shape ID"], days, target).set_index("Shape ID") if len(linked) else pd.DataFrame()
    names = linked.groupby("Shape ID")["Pattern"].agg(", ".join) if len(linked) else {}
    pan = roll(here[here["Panel"].ne("")], ["Panel"], days, target).set_index("Panel") if here["Panel"].ne("").any() else pd.DataFrame()
    data = ids if level == "Pattern" else pan
    vals = (data[col] * mul).dropna() if len(data) else pd.Series(dtype=float)
    div = col == "Gap mbd"
    if len(vals):
        # 2nd-98th percentile keeps one odd pattern from washing out the rest
        lo, hi = (vals.min(), vals.max()) if len(vals) < 12 else (vals.quantile(.02), vals.quantile(.98))
        if div:
            hi = max(abs(lo), abs(hi), .01)
            lo = -hi
        if col == "VoW" and hi - lo < .1:  # nearly equal values must not look far apart
            lo, hi = (lo + hi) / 2 - .05, (lo + hi) / 2 + .05
        if hi - lo < 1e-9:
            hi = lo + 1e-6 + abs(lo) * .01
    else:
        lo, hi = 0, 1
    scale = DIV if div else SEQ
    if level == "Panel" and len(vals):
        t, b_ = vals.idxmax(), vals.idxmin()
        title = f"{res}: Panel {t} has the highest VoW, Panel {b_} the lowest" if col == "VoW" and t != b_ else f"{res}: {label} by panel"
        with title_area:
            head("Value of Water map" if col == "VoW" else "Pattern waterflood map", title, f"{len(pan)} panels with {res} patterns. Panel is the first letter of the pattern name.")
    elif len(vals):
        good = int((vals >= field["VoW"]).sum()) if col == "VoW" else 0
        title = f"{res}: {good} of {len(vals)} mapped polygons are above the field VoW of {field['VoW']:.3f}" if col == "VoW" else f"{res}: {label} by pattern"
        with title_area:
            head("Value of Water map" if col == "VoW" else "Pattern waterflood map", title, f"{len(linked)} of {len(here)} {res} patterns are placed on the map.")

    def fill(v):
        return "#F3F4F0" if v is None or pd.isna(v) else scale_rgb(scale, (v - lo) / (hi - lo))

    def tip(title_, r):
        return (f"<b>{escape(title_)}</b><br>VoW {fmt(r['VoW'], 3)}<br>Injection {fmt(r['Injection mbd'])} of {fmt(r['Target mbd'])} mbd<br>"
                f"Oil {fmt(r['Oil mbd'])} mbd, water cut {fmt(r['Water cut'] * 100, 0, '%')}<br>VRR {fmt(r['VRR'], 2)}, {fmt(r['Margin'], 0)} psi above bubble point")
    fig = go.Figure()
    px_, py_, tips, txt, tcol = [], [], [], [], []
    small = level == "Pattern"
    stars = cps_points(polys if small else panels or polys)
    tags, block = place_tags(stars, polys if small else [], 2600)

    def add_poly(g, color, line, width):
        x, y = rings(g)
        fig.add_scatter(x=x, y=y, mode="lines", fill="toself" if color else None, fillcolor=color, line=dict(color=line, width=width),
                        hoverinfo="skip", showlegend=False)

    def add_tip(g, title_, r, v):
        q = g.representative_point() if not g.contains(g.centroid) else g.centroid
        px_.append(q.x)
        py_.append(q.y + (label_shift(g, panels, block, .2 if res != "Mishrif" else .28) * (g.bounds[3] - g.bounds[1]) if small else 0))
        tips.append(tip(title_, r) if r is not None else f"<b>{escape(title_)}</b>")
        t = fmt(v, 2 if small and col == "VoW" else dec, "", div) if labels and v is not None and not pd.isna(v) else ""
        txt.append(re.sub(r"^0(?=\.)", "", t) if small else t)  # .57 fits inside a pattern, 0.572 does not
        t_ = 0 if v is None or pd.isna(v) else (v - lo) / (hi - lo)
        tcol.append("#FFFFFF" if (t_ > .62 if not div else abs(t_ - .5) > .36) else NAVY)
    if level == "Panel":
        for s in panels:
            v = vals.get(s["name"])
            add_poly(s["geo"], fill(v), NAVY, 1.4)
            if s["name"] in pan.index:
                add_tip(s["geo"], f"Panel {s['name']}", pan.loc[s["name"]], v)
        for s in polys:
            add_poly(s["geo"], None, "rgba(18,50,74,.28)", .8)
    else:
        for s in polys:
            v = vals.get(s["id"])
            add_poly(s["geo"], fill(v), "#FFFFFF" if v is not None else "#C9D0CC", 1.2)
            has = s["id"] in ids.index if len(ids) else False
            add_tip(s["geo"], names[s["id"]] if has else f"Shape {s['id']}: no pattern linked", ids.loc[s["id"]] if has else None, v)
        for s in panels:
            add_poly(s["geo"], None, NAVY, 1.4)
    fig.add_scatter(x=px_, y=py_, mode="markers+text", text=txt, hovertext=tips, hovertemplate="%{hovertext}<extra></extra>", showlegend=False,
                    textfont=dict(family="Space Grotesk, Inter", size=10 if small else 17, color=tcol),
                    marker=dict(size=26, color=[lo] * len(px_), opacity=0, colorscale=scale, cmin=lo, cmax=hi, showscale=bool(len(vals)),
                                colorbar=dict(title=dict(text=label, side="top", font=dict(size=12)), orientation="h", thickness=11, len=.72, y=-.01, yanchor="top", x=.5, outlinewidth=0)))
    box = unary_union([s["geo"].envelope for s in (polys if small else panels or polys)] + [Point(t[1], t[2]) for t in tags]).bounds
    for s in panels:  # panel letters: outside the west edge, or inside it when zoomed to the patterns
        x0, y0, _, y1 = s["geo"].bounds
        cut = s["geo"].centroid.y
        if small:
            top_, low_ = min(y1, box[3]), max(y0, box[1])
            if top_ - low_ > 1500:
                fig.add_annotation(x=box[0] - 700, y=(top_ + low_) / 2, text=f"<b>{escape(s['name'])}</b>", showarrow=False, xanchor="right",
                                   font=dict(family="Space Grotesk, Inter", size=15, color=NAVY))
            continue
        west = min((x for x, y in zip(*rings(s["geo"])) if x is not None and abs(y - cut) < (y1 - y0)), default=x0)
        fig.add_annotation(x=west, y=cut, text=f"<b>{escape(s['name'])}</b>", showarrow=False, xanchor="right", xshift=-6, font=dict(family="Space Grotesk, Inter", size=15, color=NAVY))
    if tags:
        fig.add_scatter(x=[t[1] for t in tags], y=[t[2] for t in tags], mode="markers", text=[t[0] for t in tags], showlegend=False,
                        marker=dict(symbol="star", size=16, color=BLUE, line=dict(color="#fff", width=1.2)), hovertemplate="%{text}<extra></extra>")
        for name, x, _, ty in tags:
            fig.add_annotation(x=x, y=ty, text=f"<b>{escape(name)}</b>", showarrow=False, xanchor="left", xshift=9, bgcolor="rgba(255,255,255,.94)", borderpad=1,
                               font=dict(family="Inter", size=11, color=BLUE))
    style(fig, height=1180 if small else 980, legend=False).update_layout(dragmode="pan", margin=dict(l=8, r=8, t=8, b=70))
    fig.update_xaxes(visible=False, range=[box[0] - 3500, box[2] + 1500])
    fig.update_yaxes(visible=False, range=[box[1] - 800, box[3] + 800], scaleanchor="x", scaleratio=1)

    left, right = st.columns([1.35, 1], gap="medium")
    with left:
        with st.container(key="card_map"):
            show(fig, f"VoW_map_{keyify(res)}_{level.lower()}")
        st.download_button("Download map (interactive HTML)", fig.to_html(include_plotlyjs=True).encode(), f"{keyify(res)}_{keyify(col)}_map.html", "text/html")
    with right:
        src = roll(here[here["Panel"].ne("")], ["Panel"], days, target).sort_values("VoW", ascending=False)
        card(f"{res} by panel", "Highest VoW first",
             table(["Panel", "VoW", "Water<br>cut", "Injection<br>mbd", "Delivered"],
                   [[escape(x["Panel"]), vow_bar(x["VoW"], CEIL, 70), fmt(x["Water cut"] * 100, 0, "%"), fmt(x["Injection mbd"]),
                     pill(*status(x["Delivery"])) + f" {fmt(x['Delivery'] * 100, 0, '%')}"] for _, x in src.iterrows()], left=2, classes={0: "name"}))
        pp = pat[(pat["Reservoir"] == res) & pat["VoW"].gt(0)].sort_values("VoW", ascending=False)

        def items(q):
            return "".join(f'<div class="it"><span>{escape(x["Pattern"])}<br><em>{fmt(x["Injection mbd"])} mbd injected, water cut {fmt(x["Water cut"] * 100, 0, "%")}</em></span>'
                           f'<span><b>{x["VoW"]:.3f}</b> &nbsp;{pill(*status(x["Delivery"]))}</span></div>' for _, x in q.iterrows())
        k = min(5, len(pp) // 2)
        if k:
            card(f"Highest VoW patterns", res, items(pp.head(k)))
            card(f"Lowest VoW patterns", res, items(pp.tail(k).iloc[::-1]))
    html(LEGEND)
    mp = int((work["Reservoir"] == "Main Pay").sum())
    if mp:
        st.caption(f"Main Pay is a line drive and has no pattern polygons: its {mp} areas are in the CPS Ranking and Patterns pages, not on this map.")
    if level == "Panel" and linked.empty:
        st.caption("Pattern outlines are shown without their own colour: the shapefile gives each polygon an ID but no pattern name. "
                   "Add the well coordinate register as input 3 to colour the map pattern by pattern.")
    with st.expander("Pattern-to-shape links"):
        show_ids = st.checkbox("Draw the Shape ID numbers", key="map_ids")
        if show_ids:
            f2 = go.Figure()
            for s in polys:
                x, y = rings(s["geo"])
                f2.add_scatter(x=x, y=y, mode="lines", line=dict(color=GREEN, width=1), hoverinfo="skip", showlegend=False)
            f2.add_scatter(x=[s["geo"].centroid.x for s in polys], y=[s["geo"].centroid.y for s in polys], text=[str(s["id"]) for s in polys], mode="text",
                           textfont=dict(size=11, color=NAVY), hoverinfo="skip", showlegend=False)
            style(f2, height=900, legend=False).update_xaxes(visible=False)
            show(f2.update_yaxes(visible=False, scaleanchor="x"), "shape_ids")
        t = work[work["Reservoir"].isin(layers)][["Pattern", "Reservoir", "Panel", "Well", "Shape ID", "Link", "X", "Y"]].copy()
        by_id = {(s["res"], s["id"]): s["geo"] for s in shapes if s["kind"] == "pattern"}
        pg = {s["name"]: s["geo"] for s in panels}

        def check(r):
            if pd.isna(r["Shape ID"]):
                if not up_link:
                    return "Input 3 is not loaded"
                return "Well is not in input 3" if pd.isna(r["X"]) else "Well is outside every polygon"
            g = by_id[(r["Reservoir"], r["Shape ID"])]
            if r["Panel"] in pg and g.intersection(pg[r["Panel"]]).area < .05 * g.area:
                return f"Polygon is outside Panel {r['Panel']}"
            return "OK"
        t["Check"] = t.apply(check, axis=1) if len(t) else ""
        t = t.sort_values("Shape ID", key=lambda c: c.notna(), kind="stable")
        if up_link and t["Shape ID"].isna().any():
            st.caption("Not on the map (listed first): " + "; ".join(f"{v} × {k_.lower()}" for k_, v in t.loc[t["Shape ID"].isna(), "Check"].value_counts().items()) + ".")
        st.dataframe(t, hide_index=True, width="stretch", height=300)
        st.download_button("Download this table (edit Shape ID, then upload as input 3)", t.to_csv(index=False).encode("utf-8-sig"), "Pattern_to_shape.csv", "text/csv")


# ----------------------------------------------------------------------------
RANK = {"VoW (stb/stb)": ("VoW", False, 3), "Oil behind deficit (mbd)": ("Oil on gap mbd", False, 2), "Injection deficit (mbd)": ("Gap mbd", True, 2),
        "Supported oil (mbd)": ("Supported mbd", False, 2), "Injection (mbd)": ("Injection mbd", False, 2), "Produced oil (mbd)": ("Oil mbd", False, 2),
        "Water cut": ("Water cut", False, 2), "VRR": ("VRR", False, 2), "Pressure above bubble point (psi)": ("Margin", True, 0)}
COLCFG = {"VoW": st.column_config.NumberColumn("VoW", format="%.3f"), "Water cut": st.column_config.NumberColumn("Water cut, %", format="%.0f"),
          "Delivery": st.column_config.NumberColumn("Delivered, %", format="%.0f"), "VRR": st.column_config.NumberColumn(format="%.2f"),
          "Pressure": st.column_config.NumberColumn("Pressure, psi", format="%.0f"), "Margin": st.column_config.NumberColumn("Above bubble point, psi", format="%.0f"),
          **{c: st.column_config.NumberColumn(n, format="%.2f") for c, n in {
              "Oil mbd": "Oil, mbd", "Water mbd": "Water, mbd", "Injection mbd": "Injection, mbd", "Agreed mbd": "Agreed target, mbd", "RMT mbd": "RMT target, mbd",
              "Gap mbd": "Excess / deficit, mbd", "Supported mbd": "Supported oil, mbd", "Oil on gap mbd": "Oil behind deficit, mbd"}.items()}}


def ranking_page(d: pd.DataFrame, name: str, keys: list[str], what: str, colour: str):
    d = d[d["VoW"].notna()]
    if d.empty:
        head(f"{what} ranking", f"No {what.lower()} with injection in this selection")
        return
    top = d.loc[d["VoW"].idxmax()]
    hurt = d.loc[d["Oil on gap mbd"].idxmax()]
    head(f"{what} ranking", f"{hurt[name]} has the most oil behind its injection deficit: {fmt(hurt['Oil on gap mbd'], 1)} mbd" if hurt["Oil on gap mbd"] > 0
         else f"{top[name]} has the highest VoW: {top['VoW']:.3f}", f"{len(d)} {what.lower()}s with injection and production. Highest VoW: {top[name]} ({top['VoW']:.3f}).")
    c1, c2, _ = st.columns([1.3, 1, 1.2])
    m = c1.selectbox("Rank by", list(RANK), index=1, key=f"rk_{what}")
    col, asc, dec = RANK[m]
    n = c2.slider("Bars shown", 5, max(6, min(60, len(d))), min(25, max(6, len(d))), key=f"n_{what}") if len(d) > 5 else len(d)
    d = d.sort_values(col, ascending=asc, na_position="last").reset_index(drop=True)
    d.insert(0, "Rank", d.index + 1)
    q = d.head(n).iloc[::-1]
    with st.container(key=f"card_{what}"):
        html(f'<div class="ct">{escape(m)}</div><div class="cs">{"Lowest" if asc else "Highest"} first. Colour shows the {"reservoir" if colour == "Reservoir" else "injection status"}.</div>')
        fig = go.Figure()
        if colour == "Reservoir":
            groups = [(r, q["Reservoir"] == r, RES_COLORS.get(r, OTHER_COLOR)) for r in dict.fromkeys(d["Reservoir"])]
        else:
            stt = q["Delivery"].map(lambda v: status(v)[0])
            groups = [(s, stt == s, c) for s, c in [("Deficit", RED), ("On target", GREEN), ("Excess", BLUE), ("No target", OTHER_COLOR)]]
        for g, mask, c in groups:
            z = q[mask]
            if len(z):
                fig.add_bar(x=z[col], y=z[name], orientation="h", name=g, marker_color=c, text=z[col].map(lambda v: fmt(v, dec)), textposition="outside", cliponaxis=False,
                            customdata=z[["VoW", "Injection mbd", "Target mbd", "Water cut"]], hovertemplate="<b>%{y}</b><br>VoW %{customdata[0]:.3f}<br>Injection %{customdata[1]:.1f} of %{customdata[2]:.1f} mbd<br>Water cut %{customdata[3]:.0%}<extra></extra>")
        style(fig, "", "", max(260, 25 * len(q) + 70)).update_layout(barmode="overlay")
        fig.update_yaxes(categoryorder="array", categoryarray=list(q[name]), showgrid=False)
        show(fig.update_xaxes(showticklabels=False, showgrid=False), f"rank_{what}")
    cols = ["Rank", *keys, "VoW", "Water cut", "Oil mbd", "Injection mbd", "Agreed mbd", "RMT mbd", "Delivery", "Gap mbd", "Supported mbd", "Oil on gap mbd", "VRR", "Pressure", "Margin"]
    st.dataframe(d[cols].assign(**{c: d[c] * 100 for c in ("Water cut", "Delivery")}), hide_index=True, width="stretch", height=420, column_config=COLCFG)
    st.download_button(f"Download {what.lower()} ranking (CSV)", d[cols].to_csv(index=False).encode("utf-8-sig"), f"{what}_VoW_ranking.csv", "text/csv")


# ----------------------------------------------------------------------------
AXES = {"VoW (stb/stb)": "VoW", "Injection (mbd)": "Injection mbd", "Produced oil (mbd)": "Oil mbd", "Supported oil (mbd)": "Supported mbd", "Produced water (mbd)": "Water mbd",
        "Water cut (fraction)": "Water cut", "VRR": "VRR", "Injection excess / deficit (mbd)": "Gap mbd", "Reservoir pressure (psi)": "Pressure",
        "Pressure above bubble point (psi)": "Margin", "FBHP trend (psi/day)": "FBHP trend"}


def scatter(d, x, y, key, height=430, lines=(), log=False):
    X, Y = AXES[x], AXES[y]
    d = d.dropna(subset=[X, Y])
    fig = go.Figure()
    big = max(d["Injection mbd"].max() if len(d) else 1, .1)
    group = "Reservoir" if "Reservoir" in d else None
    for g in ([r for r in RES_COLORS if r in set(d["Reservoir"])] + sorted(set(d["Reservoir"]) - set(RES_COLORS)) if group else ["All"]):
        z = d[d["Reservoir"] == g] if group else d
        nm = "Pattern" if "Pattern" in z else ("Manifold" if "Manifold" in z else "CPS")
        fig.add_scatter(x=z[X], y=z[Y], mode="markers" if nm != "CPS" else "markers+text", text=z[nm], textposition="top center", name=g, showlegend=bool(group),
                        marker=dict(size=8 + 18 * np.sqrt(z["Injection mbd"].clip(lower=0) / big), color=RES_COLORS.get(g, GREEN if g == "All" else OTHER_COLOR), opacity=.78, line=dict(color="#fff", width=1.5)),
                        customdata=np.stack([z["Injection mbd"], z["VoW"]], axis=-1),
                        hovertemplate=f"<b>%{{text}}</b><br>{x}: %{{x:,.3~f}}<br>{y}: %{{y:,.3~f}}<br>Injection: %{{customdata[0]:.1f}} mbd<br>VoW: %{{customdata[1]:.3f}}<extra></extra>")
    style(fig, x, y, height, bool(group))
    for a, v in lines:
        (fig.add_vline if a == "x" else fig.add_hline)(**{a: v}, line_color=TEXT, line_dash="dot", line_width=1.2)
    show(fig, key)
    return d


def page_diag():
    low = pat[(pat["VRR"] < .8) & pat["VRR"].gt(0)]
    head("Diagnostics", f"{len(low)} injecting patterns replace less than 80% of their voidage", "Bubble size is the injection rate. One bubble is one pattern.")
    p = pat[pat["VoW"].notna()]
    a, b = st.columns(2, gap="medium")
    with a, st.container(key="card_d1"):
        html('<div class="ct">Where extra water would help most</div><div class="cs">Right and low: high VoW and far below target</div>')
        scatter(p, "VoW (stb/stb)", "Injection excess / deficit (mbd)", "diag_vow_gap", lines=[("x", field["VoW"]), ("y", 0)])
    with b, st.container(key="card_d2"):
        html('<div class="ct">VRR against water cut</div><div class="cs">Dotted lines mark VRR 0.8 and 1.2</div>')
        scatter(p, "VRR", "Water cut (fraction)", "diag_vrr_wc", lines=[("x", .8), ("x", 1.2)])
    st.write("")
    with st.container(key="card_d3"):
        html('<div class="ct">Your own cross-plot</div>')
        c = st.columns(3)
        lv = c[0].selectbox("One point is a", ["Pattern", "Manifold", "CPS"])
        x = c[1].selectbox("X axis", list(AXES), index=1)
        y = c[2].selectbox("Y axis", list(AXES), index=3)
        d = scatter({"Pattern": p, "Manifold": man, "CPS": cps}[lv], x, y, "diag_custom", 500)
        if d.empty:
            st.info("No data for this pair.")
    miss = int(p["Pressure"].isna().sum())
    if miss:
        st.caption(f"Injecting patterns without reservoir pressure in the workbook, left out of pressure plots: {miss}.")


# ----------------------------------------------------------------------------
def qc_table() -> pd.DataFrame:
    man_cps = work["Manifold"].str.extract(r"CPS-(\d+)", expand=False)
    tests = [
        (~work["Injecting"], "No injection: not in VoW"),
        (~work["Injecting"] & work["Agreed"].gt(0), "Has an Agreed target but no injection"),
        (work["Injecting"] & work["Offtake"].le(0), "Injection but no production"),
        (work["Manifold"].eq("Unmapped"), "No manifold ID in the workbook"),
        (man_cps.notna() & ("CPS" + man_cps.fillna("")).ne(work["CPS"]), "Manifold belongs to another CPS than the pattern name"),
        (work["Pattern"].str.upper().str.contains("CSP"), "CPS is spelled CSP in the pattern name"),
        (work["CPS"].eq("Unassigned"), "No CPS number in the pattern name"),
        (work["Pressure"].isna(), "No reservoir pressure (0 or blank)"),
        (work["VRR"].gt(3), "VRR above 3: check allocation"),
        (work[["Oil", "Water", "Injection"]].lt(0).any(axis=1), "Negative volume"),
        (work["Pattern"].duplicated(keep=False), "Pattern is listed more than once"),
    ]
    out = [work.loc[m, ["Excel row", "Pattern", "Reservoir", "CPS", "Manifold source"]].assign(Finding=t) for m, t in tests if m.any()]
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=["Excel row", "Pattern", "Reservoir", "CPS", "Manifold source", "Finding"])


def excel_export(qc: pd.DataFrame) -> bytes:
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    keep = ["VoW", "Water cut", "Patterns", "Injecting", "Oil mbd", "Water mbd", "Injection mbd", "Agreed mbd", "RMT mbd", "Delivery", "Gap mbd", "Supported mbd", "Oil on gap mbd", "VRR", "Pressure", "Margin"]
    method = pd.DataFrame([
        ("Value of Water", "VoW = Bwi x Qo / (Bo x Qo + Bwp x Qw + Bg x (Rp - Rs) x Qo)"), ("Grouping", "Volumes are summed over injecting patterns first, then divided"),
        *[(f"Bo {k}", v) for k, v in bo.items()], ("Bwi", bwi), ("Bwp", bwp), ("Rp - Rs (scf/stb)", dgor), ("Bg (rb/scf)", bg), ("Days in period", days),
        ("Target used for deficit", target_name), ("CPS ranking basis", WEIGHT_TEXT), ("Supported oil", "VoW x injection"), ("Oil behind deficit", "VoW x (target - injection), when below target"),
        ("Group VRR", "Injection / sum of (injection / reported pattern VRR)")], columns=["Item", "Value"])
    srt = lambda d: d.sort_values("VoW", ascending=False)
    tabs = {"CPS ranking": cps[["Rank", "CPS", "Score", *keep]], "Manifolds": srt(man)[["Manifold", "CPS", *keep]] if len(man) else man,
            "Patterns": srt(pat)[["Pattern", "Reservoir", "CPS", "Manifold", "Panel", *keep]], "QC": qc, "Method": method}
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        for n, d in tabs.items():
            d.to_excel(xw, sheet_name=n, index=False)
            ws = xw.sheets[n]
            ws.freeze_panes = "A2"
            for i, c in enumerate(d.columns, 1):
                h = ws.cell(1, i)
                h.font, h.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="12324A")
                ws.column_dimensions[get_column_letter(i)].width = min(60, max(12, d[c].astype(str).str.len().max() + 2 if d[c].dtype.kind in "OUT" or str(d[c].dtype) in ("str", "string") else len(c) + 3))
                f = {"VoW": "0.000", "Water cut": "0.0%", "Delivery": "0%", "Pressure": "0", "Margin": "0"}.get(c, "0.00" if c.endswith("mbd") or c == "VRR" else None)
                if f:
                    for r in range(2, len(d) + 2):
                        ws.cell(r, i).number_format = f
    return buf.getvalue()


def page_method():
    qc = qc_table()
    head("Data and method", "How Value of Water is calculated", f"Source: {up_data.name}, sheet {sheet}")
    a, b = st.columns([1.15, 1], gap="medium")
    with a, st.container(key="card_m1"):
        html('<div class="ct">Value of Water</div>')
        st.latex(r"VoW=\frac{B_{wi}\,Q_o}{B_o\,Q_o+B_{wp}\,Q_w+B_g\,(R_p-R_s)\,Q_o}")
        st.markdown(
            "Oil produced per reservoir barrel taken out, which is the oil supported by one barrel of injected water at constant pressure.\n\n"
            "- **CPS, manifold and panel values:** oil and offtake are summed over the injecting patterns, then divided.\n"
            "- **Supported oil** = VoW × injection.\n"
            "- **Oil behind deficit** = VoW × (target − injection), for groups below target.\n"
            "- **VRR of a group** = injection ÷ total voidage, with voidage taken from the reported pattern VRR.\n\n"
            "**How to read it.** With this formula VoW depends only on water cut and Bo. It shows the quality of the offtake, not the measured response to injection, "
            "so read it together with VRR, pressure and delivery against target.")
    with b:
        card("Inputs in use", "Change them in the left panel, under Fluid inputs",
             table(["Input", "Value"], [[f"Bo {escape(k)}", f"{v:.3f} rb/stb"] for k, v in bo.items()] +
                   [["Bwi", f"{bwi:.3f} rb/stb"], ["Bwp", f"{bwp:.3f} rb/stb"], ["Rp − Rs", f"{dgor:,.0f} scf/stb"], ["Days in period", str(days)]]))
    html('<div class="ct" style="margin:6px 0 8px">Data checks</div>')
    if len(qc):
        s = qc["Finding"].value_counts()
        pick = st.selectbox("Finding", ["All findings"] + [f"{k} ({v})" for k, v in s.items()])
        st.dataframe(qc if pick.startswith("All") else qc[qc["Finding"] == pick.rsplit(" (", 1)[0]], hide_index=True, width="stretch", height=300)
    else:
        st.success("No findings.")
    st.download_button("Download everything (Excel)", excel_export(qc), "Rumaila_VoW_results.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")


# ----------------------------------------------------------------------------
# PowerPoint deck in the Rumaila Light format: native shapes, tables and charts
# ----------------------------------------------------------------------------
def build_deck(prio: pd.DataFrame) -> bytes:
    from lxml import etree
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData, XyChartData
    from pptx.dml.color import RGBColor
    from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE, XL_TICK_LABEL_POSITION
    from pptx.enum.dml import MSO_THEME_COLOR as TC
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    from pptx.oxml import parse_xml
    from pptx.oxml.ns import qn
    from pptx.util import Inches, Pt
    A = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
    L, C, R = PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.RIGHT
    THEME = {CARD: TC.BACKGROUND_1, NAVY: TC.TEXT_1, BG: TC.BACKGROUND_2, TEXT: TC.TEXT_2, GREEN: TC.ACCENT_1, RED: TC.ACCENT_2, BLUE: TC.ACCENT_3,
             RES_COLORS["Main Pay"]: TC.ACCENT_4, RES_COLORS["Upper Shale"]: TC.ACCENT_5, BAND: TC.ACCENT_6}
    HEAD = "+mj-lt"
    PILLS = {"pd": RED, "po": GREEN, "pe": BLUE, "pn": "#6E7C87"}

    def paint(colour, hex_):
        if hex_ in THEME:
            colour.theme_color = THEME[hex_]
        else:
            colour.rgb = RGBColor.from_string(hex_.lstrip("#"))

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    layout = next(x for x in prs.slide_layouts if x.name == "Title Only")
    for x in list(prs.slide_layouts):
        if x is not layout and x.name != "Title Only":
            prs.slide_layouts.remove(x)
    theme = prs.slide_master.part.part_related_by(RT.THEME)
    t = etree.fromstring(theme.blob)
    ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
    t.set("name", "Rumaila Light")
    for tag, hex_ in {"dk1": NAVY, "lt1": CARD, "dk2": TEXT, "lt2": BG, "accent1": GREEN, "accent2": RED, "accent3": BLUE, "accent4": RES_COLORS["Main Pay"],
                      "accent5": RES_COLORS["Upper Shale"], "accent6": BAND, "hlink": BLUE, "folHlink": TEXT}.items():
        e = t.find(f".//a:clrScheme/a:{tag}", ns)
        for ch in list(e):
            e.remove(ch)
        etree.SubElement(e, qn("a:srgbClr")).set("val", hex_.lstrip("#"))
    for kind, f in (("majorFont", "Space Grotesk"), ("minorFont", "Inter")):
        t.find(f".//a:{kind}/a:latin", ns).set("typeface", f)
    theme._blob = etree.tostring(t, xml_declaration=True, encoding="UTF-8", standalone=True)
    bgf = prs.slide_master.background.fill
    bgf.solid()
    paint(bgf.fore_color, BG)
    for holder in (prs.slide_master, layout):
        for ph in list(holder.placeholders):
            if ph.placeholder_format.type == 1 or "Title" in ph.name:
                ph.left, ph.top, ph.width, ph.height = Inches(.5), Inches(.66), Inches(9.4), Inches(.98)
                tf = ph.text_frame
                tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
                tf.vertical_anchor, tf.word_wrap = MSO_ANCHOR.TOP, True
            else:
                ph._element.getparent().remove(ph._element)
    rpr = prs.slide_master._element.find(".//" + qn("p:titleStyle") + "/" + qn("a:lvl1pPr"))
    rpr.set("algn", "l")
    d = rpr.find(qn("a:defRPr"))
    d.set("sz", "2800")
    d.set("b", "1")

    def put(par, text, size, colour=NAVY, bold=False, font=None, space=None):
        r = par.add_run()
        r.text, r.font.size, r.font.bold = str(text), Pt(size), bold
        paint(r.font.color, colour)
        if font:
            r.font.name = font
        if space:
            r._r.get_or_add_rPr().set("spc", str(space))
        return r

    def text(sl, x, y, w, h, s, size=12, colour=NAVY, bold=False, font=None, align=L, anchor=MSO_ANCHOR.TOP, space=None):
        b = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = b.text_frame
        tf.word_wrap, tf.vertical_anchor = True, anchor
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.paragraphs[0].alignment = align
        put(tf.paragraphs[0], s, size, colour, bold, font, space)
        return b

    def box(sl, x, y, w, h, colour=CARD, radius=.1, shadow=True, name="Card"):
        s = sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        s.adjustments[0] = min(.5, radius / min(w, h))
        s.fill.solid()
        paint(s.fill.fore_color, colour)
        s.line.fill.background()
        s.name = name
        s._element.remove(s._element.find(qn("p:style")))
        s._element.spPr.append(parse_xml(
            f'<a:effectLst {A}><a:outerShdw blurRad="127000" dist="25400" dir="5400000" rotWithShape="0"><a:srgbClr val="12324A"><a:alpha val="12000"/></a:srgbClr></a:outerShdw></a:effectLst>'
            if shadow else f"<a:effectLst {A}/>"))
        return s

    def chip(sl, x, y, label, cls, w=.9):
        s = box(sl, x, y, w, .24, PILLS[cls], .12, False, "Pill")
        tf = s.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor, tf.word_wrap = MSO_ANCHOR.MIDDLE, False
        tf.paragraphs[0].alignment = C
        put(tf.paragraphs[0], label, 11, CARD, True)

    count = [0]

    def slide(top, title, note, notes="", legend=True):
        count[0] += 1
        sl = prs.slides.add_slide(layout)
        sl.shapes.title.text_frame.text = title
        text(sl, .5, .36, 9, .26, top.upper(), 12.5, GREEN, True, HEAD, space=200)
        text(sl, 10.0, .40, 2.83, .9, note, 11, TEXT, align=R)
        if legend:
            box(sl, .5, 6.5, 12.333, .36, BAND, .08, False, "Legend")
            for x, lab, cls, desc in ((.66, "Deficit", "pd", "below 95% of target"), (3.4, "On target", "po", "95 to 105%"), (5.6, "Excess", "pe", "above 105%")):
                chip(sl, x, 6.56, lab, cls, .92)
                text(sl, x + 1.0, 6.56, 1.8, .24, desc, 11, anchor=MSO_ANCHOR.MIDDLE)
            text(sl, 7.8, 6.56, 4.9, .24, "VoW = oil supported per barrel of injected water", 11, anchor=MSO_ANCHOR.MIDDLE)
        text(sl, .5, 7.04, 9, .22, f"Rumaila  ·  Pattern waterflood  ·  {top}", 11, TEXT)
        n = text(sl, 11.8, 7.04, 1.033, .22, "", 11, TEXT, align=R)
        p = n.text_frame.paragraphs[0]._p
        for r in p.findall(qn("a:r")):
            p.remove(r)
        p.insert(1 if p.find(qn("a:pPr")) is not None else 0, parse_xml(
            f'<a:fld {A} id="{{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}}" type="slidenum"><a:rPr lang="en-GB" sz="1100"><a:solidFill><a:schemeClr val="tx2"/></a:solidFill></a:rPr><a:t>{count[0]}</a:t></a:fld>'))
        if notes:
            sl.notes_slide.notes_text_frame.text = notes
        return sl

    def heading(sl, x, y, w, s, sub=""):
        text(sl, x, y, w, .28, s, 14, NAVY, True, HEAD)
        if sub:
            text(sl, x, y + .29, w, .22, sub, 11, TEXT)

    def grid(sl, x, y, widths, headers, rows, rowh=.3, size=11.5, left=1, first=None):
        """Native table. A cell is text or (text, colour, bold)."""
        gf = sl.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(sum(widths)), Inches(.42 + rowh * len(rows)))
        tb = gf.table
        pr = tb._tbl.tblPr
        for k in ("bandRow",):
            pr.set(k, "0")
        sid = pr.find(qn("a:tableStyleId"))
        if sid is not None:
            sid.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # No Style, No Grid
        for i, w in enumerate(widths):
            tb.columns[i].width = Inches(w)
        tb.rows[0].height = Inches(.42)
        for ri, row in enumerate([headers] + rows):
            if ri:
                tb.rows[ri].height = Inches(rowh)
            for ci, v in enumerate(row):
                c = tb.cell(ri, ci)
                s, colour, bold = v if isinstance(v, tuple) else (v, TEXT if ri == 0 else NAVY, ri == 0)
                c.margin_left = c.margin_right = Inches(.04)
                c.margin_top = c.margin_bottom = Inches(.01)
                c.vertical_anchor = MSO_ANCHOR.BOTTOM if ri == 0 else MSO_ANCHOR.MIDDLE
                p = c.text_frame.paragraphs[0]
                p.alignment = L if ci < left else R
                big = ri and ci == first
                put(p, s, 11 if ri == 0 else (size + 1 if big else size), GREEN if big else colour, bold or bool(big), HEAD if big else None)
                tc = c._tc.get_or_add_tcPr()
                ln = parse_xml(f'<a:lnB {A} w="{15875 if ri == 0 else 6350}"><a:solidFill><a:srgbClr val="{(NAVY if ri == 0 else LINE)[1:]}"/></a:solidFill></a:lnB>')
                tc.insert(0, ln)
        return tb

    def tint(r):
        name, cls = status(r["Delivery"])
        return (fmt(r["Delivery"] * 100, 0, "%"), PILLS[cls], True)

    def axes(ch, vfmt="#,##0", vgrid=True, vtitle=None, ctitle=None):
        ch.font.size, ch.font.name = Pt(11), "+mn-lt"
        paint(ch.font.color, TEXT)
        for ax, ti in ((ch.value_axis, vtitle), (ch.category_axis, ctitle)):
            ax.format.line.color.rgb = RGBColor.from_string(LINE[1:])
            ax.has_major_gridlines = False
            if ti:
                ax.has_title = True
                ax.axis_title.text_frame.text = ti
                r = ax.axis_title.text_frame.paragraphs[0].runs[0]
                r.font.size, r.font.bold = Pt(11), False
        ch.value_axis.tick_labels.number_format, ch.value_axis.tick_labels.number_format_is_linked = vfmt, False
        if vgrid:
            ch.value_axis.has_major_gridlines = True
            ch.value_axis.major_gridlines.format.line.color.rgb = RGBColor.from_string(LINE[1:])

    def bars(sl, x, y, w, h, cats, series, nfmt, horizontal=False, colours=None, legend=False, gap=45):
        """series: [(name, values, colour)]; colours: one colour per point of a single series."""
        cd = CategoryChartData(number_format=nfmt)
        cd.categories = list(cats)
        for n, v, _ in series:
            cd.add_series(n, [None if pd.isna(q) else float(q) for q in v])
        gf = sl.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), cd)
        ch = gf.chart
        ch.has_title = False
        axes(ch, vgrid=False)
        ch.value_axis.visible = False
        ch.has_legend = legend
        if legend:
            ch.legend.position, ch.legend.include_in_layout = XL_LEGEND_POSITION.TOP, False
        pl = ch.plots[0]
        pl.gap_width, pl.overlap, pl.vary_by_categories = gap, -5 if len(series) > 1 else 0, False
        pl.has_data_labels = True
        dl = pl.data_labels
        dl.number_format, dl.number_format_is_linked, dl.position = nfmt, False, XL_LABEL_POSITION.OUTSIDE_END
        dl.font.size = Pt(11)
        paint(dl.font.color, NAVY)
        if horizontal:
            ch.category_axis.reverse_order = True
        ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
        for s, (_, v, colr) in zip(pl.series, series):
            s.invert_if_negative = False
            s.format.fill.solid()
            paint(s.format.fill.fore_color, colr)
            for i, c in enumerate(colours or []):
                f = s.points[i].format.fill
                f.solid()
                paint(f.fore_color, c)
        return ch

    basis = (f"Rates are averages over {days} days. Target: {target_name}. VoW counts patterns with injection only; oil and offtake are summed first, then divided. "
             "VoW depends on water cut and Bo only, so read it together with VRR, pressure and delivery against target. "
             "Bo used (rb/stb): " + ", ".join(f"{k} {v:.2f}" for k, v in bo.items()) + ".")
    tname = target_name.replace("target", "").strip()
    scope = "" if set(f_res) == set(all_res) and set(f_cps) == set(all_cps) else f" Filter: {', '.join(f_res)}; {', '.join(f_cps)}."

    # 1 Overview -------------------------------------------------------------
    title = (f"Injection is at {fmt(field['Delivery'] * 100, 0)}% of the {target_name}, {fmt(abs(field['Gap mbd']), 0)} mbd {'short' if field['Gap mbd'] < 0 else 'above'}"
             if pd.notna(field["Delivery"]) else "Pattern waterflood overview")
    sl = slide("Overview", title, f"{len(work)} patterns, {int(field['Injecting'])} with injection. Average rates over {days} days.{scope}", basis)
    wc_all = field["Water"] / (field["Oil"] + field["Water"]) if field["Oil"] + field["Water"] else np.nan
    for i, (l, v, u) in enumerate([("Produced oil", fmt(field["Oil mbd"], 0), "mbd"), ("Water cut", fmt(wc_all * 100, 0), "%"), ("Injected water", fmt(field["Injection mbd"], 0), "mbd"),
                                   ("Agreed target", fmt(field["Agreed mbd"], 0), "mbd"), ("RMT target", fmt(field["RMT mbd"], 0), "mbd"), ("Value of Water", fmt(field["VoW"], 3), "stb/stb")]):
        x = .5 + i * 2.0777
        box(sl, x, 1.75, 1.944, .98)
        text(sl, x + .16, 1.86, 1.7, .22, l, 11, TEXT)
        b = text(sl, x + .16, 2.1, 1.72, .45, v, 24, NAVY, True, HEAD)
        put(b.text_frame.paragraphs[0], " " + u, 11, TEXT)
    box(sl, .5, 2.93, 12.333, 3.38)
    heading(sl, .72, 3.07, 8, "Oil, produced water and injection by CPS", "Average rate, mbd, all patterns")
    c = roll(work, ["CPS"], days, target).sort_values("CPS", key=lambda s: s.map(cps_no))
    bars(sl, .65, 3.55, 12.0, 2.7, c["CPS"], [("Produced oil", c["Oil mbd"], GREEN), ("Produced water", c["Water mbd"], "#7FB2D6"), ("Injected water", c["Injection mbd"], BLUE)],
         "#,##0", legend=True, gap=60)

    # 2 CPS ranking ----------------------------------------------------------
    lost = cps.loc[cps["Oil on gap mbd"].idxmax()]
    sl = slide("CPS ranking", cps_title(), f"Ranked by: {WEIGHT_TEXT}.{scope}", basis)
    box(sl, .5, 1.75, 5.0, 4.56)
    heading(sl, .72, 1.9, 4.5, "Value of Water by CPS", "stb oil per stb water, in ranking order")
    bars(sl, .6, 2.4, 4.75, 3.8, cps["CPS"], [("VoW", cps["VoW"], GREEN)], "0.000", horizontal=True)
    box(sl, 5.7, 1.75, 7.133, 4.56)
    heading(sl, 5.92, 1.9, 6.6, f"Injection against the {target_name}", "Rates in mbd")
    many = len(cps) > 8
    grid(sl, 5.87, 2.32, [.4, .72, .67, .75, .9, .87, .95, .92, .62], ["", "CPS", "Score", "Water cut", "Injection", "Target", "Delivered", "Oil behind deficit", "VRR"],
         [[str(r["Rank"]), (r["CPS"], NAVY, True), (fmt(r["Score"], 0), NAVY, True), fmt(r["Water cut"] * 100, 0, "%"), fmt(r["Injection mbd"]), fmt(r["Target mbd"]), tint(r), fmt(r["Oil on gap mbd"]), fmt(r["VRR"], 2)]
          for _, r in cps.iterrows()] +
         [["", ("All", NAVY, True), ""] + [(v, NAVY, True) for v in (fmt(field["Water cut"] * 100, 0, "%"), fmt(field["Injection mbd"]), fmt(field["Target mbd"]))] + [tint(field), (fmt(field["Oil on gap mbd"]), NAVY, True), (fmt(field["VRR"], 2), NAVY, True)]],
         rowh=.27 if many else .36, size=11 if many else 12, left=2, first=0)
    if lost["Oil on gap mbd"] > 0:
        text(sl, 5.92, 5.78, 6.7, .45, f"Closing the {lost['CPS']} deficit of {fmt(-lost['Gap mbd'])} mbd is worth {most}about {fmt(lost['Oil on gap mbd'])} mbd of supported oil.",
             12.5, NAVY, True, anchor=MSO_ANCHOR.MIDDLE)

    # 3 Deficit --------------------------------------------------------------
    short = cps.loc[cps["Gap mbd"].idxmin()]
    w = pat[pat["Oil on gap mbd"] > 0].nlargest(10, "Oil on gap mbd")
    sl = slide("Injection deficit", f"{short['CPS']} has {'the largest' if len(cps) > 1 else 'an'} injection deficit{':' if len(cps) > 1 else ' of'} {fmt(-short['Gap mbd'])} mbd" if short["Gap mbd"] < 0 else f"Every CPS is at or above its {target_name}",
               f"Compared with the {target_name}. Oil behind deficit = deficit × VoW.{scope}", basis)
    box(sl, .5, 1.75, 5.0, 4.56)
    heading(sl, .72, 1.9, 4.5, f"Excess or deficit against {tname}", "mbd, in ranking order")
    bars(sl, .6, 2.4, 4.75, 3.8, cps["CPS"], [("Excess / deficit", cps["Gap mbd"], RED)], "+0.0;-0.0;0.0", horizontal=True, colours=[RED if v < 0 else BLUE for v in cps["Gap mbd"]])
    box(sl, 5.7, 1.75, 7.133, 4.56)
    heading(sl, 5.92, 1.9, 6.6, "Patterns to bring back to target first", "Largest oil behind deficit first, rates in mbd")
    if len(w):
        grid(sl, 5.87, 2.42, [.42, 1.95, 1.2, .8, .8, .68, .95], ["", "Pattern", "Reservoir", "VoW", "Deficit", "VRR", "Oil behind deficit"],
             [[str(i), (r["Pattern"], NAVY, True), r["Reservoir"], fmt(r["VoW"], 3), (fmt(-r["Gap mbd"]), RED, True), fmt(r["VRR"], 2), fmt(r["Oil on gap mbd"], 1)] for i, (_, r) in enumerate(w.iterrows(), 1)],
             rowh=.29, left=3, first=0)
        text(sl, 5.92, 5.87, 6.7, .34, f"These {len(w)} patterns hold {fmt(w['Oil on gap mbd'].sum())} mbd of supported oil.", 12.5, NAVY, True, anchor=MSO_ANCHOR.MIDDLE)
    else:
        text(sl, 5.92, 2.6, 6.5, .3, "No injecting pattern is below target.", 12)

    # 4 Reservoir mix --------------------------------------------------------
    cr = roll(work, ["CPS", "Reservoir"], days, target)
    rs = roll(work, ["Reservoir"], days, target).sort_values("VoW", ascending=False)
    rs = rs[rs["VoW"].notna()]
    if len(rs) > 1:
        sl = slide("What drives each CPS", f"{rs.iloc[0]['Reservoir']} has the highest VoW, {rs.iloc[-1]['Reservoir']} the lowest",
                   f"The reservoir mix explains much of the difference between CPS.{scope}", basis)
        box(sl, .5, 1.75, 7.6, 4.56)
        heading(sl, .72, 1.9, 7, "Value of Water by CPS and reservoir", "stb oil per stb water")
        pv = cr.pivot(index="CPS", columns="Reservoir", values="VoW").reindex(list(cps["CPS"]))
        bars(sl, .6, 2.4, 7.4, 3.8, pv.index, [(r, pv[r], RES_COLORS.get(r, OTHER_COLOR)) for r in [*[k for k in RES_COLORS if k in pv], *[k for k in pv if k not in RES_COLORS]] if pv[r].notna().any()],
             ".00", legend=True, gap=35)
        box(sl, 8.3, 1.75, 4.533, 4.56)
        heading(sl, 8.52, 1.9, 4, "By reservoir")
        y = 2.35
        for _, r in rs.head(4).iterrows():
            nm, cls = status(r["Delivery"])
            text(sl, 8.52, y, 2.6, .28, r["Reservoir"], 13, NAVY, True)
            text(sl, 11.2, y - .04, 1.43, .36, fmt(r["VoW"], 3), 19, GREEN, True, HEAD, R)
            text(sl, 8.52, y + .3, 4.1, .24, f"{fmt(r['Injection mbd'], 0)} mbd injected, water cut {fmt(r['Water cut'] * 100, 0, '%')}, VRR {fmt(r['VRR'], 2)}", 11, TEXT)
            chip(sl, 8.52, y + .58, nm, cls, .98)
            text(sl, 9.6, y + .58, 3, .24, f"{fmt(r['Delivery'] * 100, 0, '%')} of {target_name}", 11, NAVY, anchor=MSO_ANCHOR.MIDDLE)
            y += 1.0 if len(rs) > 3 else 1.28

    # 5 Maps -----------------------------------------------------------------
    panels = [s for s in shapes if s["kind"] == "panel"]
    for res in [r for r in ["Mishrif", "Upper Shale"] if any(s["kind"] == "pattern" and s["res"] == r for s in shapes)]:
        here = work[work["Reservoir"] == res]
        pan = roll(here[here["Panel"].ne("")], ["Panel"], days, target) if here["Panel"].ne("").any() else pd.DataFrame(columns=["Panel", "VoW"])
        pan = pan[pan["VoW"].notna()].sort_values("VoW", ascending=False)
        if pan.empty:
            continue
        polys = [s for s in shapes if s["kind"] == "pattern" and s["res"] == res]
        linked = here[here["Shape ID"].notna()]
        ids = roll(linked, ["Shape ID"], days, target).set_index("Shape ID")["VoW"].dropna() if len(linked) else pd.Series(dtype=float)
        by_pat = len(ids) > 0
        vals = ids if by_pat else pan.set_index("Panel")["VoW"]
        lo, hi = (vals.quantile(.02), vals.quantile(.98)) if len(vals) >= 12 else (vals.min(), vals.max())
        if hi - lo < .1:  # nearly equal values must not look far apart
            lo, hi = (lo + hi) / 2 - .05, (lo + hi) / 2 + .05
        ttl = f"{res} VoW: highest in Panel {pan.iloc[0]['Panel']}, lowest in {pan.iloc[-1]['Panel']}" if len(pan) > 1 else f"{res}: VoW is {pan.iloc[0]['VoW']:.3f} in Panel {pan.iloc[0]['Panel']}"
        sl = slide("Value of Water map", ttl, ((f"{len(linked)} of {len(here)} patterns are placed on the map." if by_pat else "Coloured by panel. Pattern outlines are shown without their own values.") + scope), basis)
        shade = lambda v: "#F3F4F0" if v is None or pd.isna(v) else scale_rgb(SEQ, (v - lo) / (hi - lo))
        dark = lambda v: (v - lo) / (hi - lo) > .62
        box(sl, .5, 1.75, 7.6, 4.56)
        base_geo = polys if by_pat else (panels or polys)
        bx0, by0, bx1, by1 = unary_union([s["geo"].envelope for s in base_geo]).bounds
        stars = cps_points(base_geo)
        if len(stars):
            bx0, by0, bx1, by1 = min(bx0, stars["X"].min()), min(by0, stars["Y"].min()), max(bx1, stars["X"].max()), max(by1, stars["Y"].max())
        # A tall field is cut at a panel border and shown as north and south side by side
        parts = [(by0, by1, "")]
        if by_pat and by1 - by0 > 3 * (bx1 - bx0):
            mid = (by0 + by1) / 2
            cut = min([s["geo"].bounds[1] for s in panels] or [mid], key=lambda y: abs(y - mid))
            cut = cut if abs(cut - mid) < .2 * (by1 - by0) else mid
            parts = [(cut, by1, "North"), (by0, cut, "South")]
        slot = 7.3 / len(parts)
        side = 2600 if by_pat else 0
        pad = 500 if by_pat else 0
        k = min(4.05 / (max(b - a for a, b, _ in parts) + 2 * pad), (slot - (1.0 if not by_pat else .6)) / (bx1 - bx0 + 2 * side))
        for pi, (ya, yb, part_name) in enumerate(parts):
            x0, x1, y0, y1 = bx0 - side, bx1 + side, ya - pad, yb + pad
            ox = .65 + slot * pi + (slot - k * (x1 - x0)) / 2 + (.12 if by_pat else .25)
            oy = 1.86 + (4.07 - k * (y1 - y0)) / 2
            frame = shapely_box(x0, y0, x1, y1)
            sx, sy = (lambda x: ox + (x - x0) * k), (lambda y: oy + (y1 - y) * k)
            grp = sl.shapes.add_group_shape()
            grp.name = f"{res} map {part_name}".strip()

            def poly(g, fill, line, width, name, label="", colour=NAVY, off=0.0, size=8.0):
                """One native freeform per polygon, with its value typed inside it."""
                for part in getattr(g, "geoms", [g]):
                    if part.geom_type != "Polygon" or part.is_empty:
                        continue
                    pts = [(int(sx(a) * 914400), int(sy(b) * 914400)) for a, b in part.exterior.coords]
                    fb = grp.shapes.build_freeform(*pts[0], scale=1.0)
                    fb.add_line_segments(pts[1:], close=True)
                    s = fb.convert_to_shape()
                    s.name = name
                    s._element.remove(s._element.find(qn("p:style")))
                    if fill:
                        s.fill.solid()
                        s.fill.fore_color.rgb = RGBColor.from_string(fill[1:])
                    else:
                        s.fill.background()
                    s.line.color.rgb, s.line.width = RGBColor.from_string(line[1:]), Pt(width)
                    if label:
                        tf = s.text_frame
                        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
                        tf.word_wrap = False
                        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
                        inset = Inches(abs(off) * 2 * (g.bounds[3] - g.bounds[1]) * k)
                        if off > 0:
                            tf.margin_bottom = inset
                        elif off < 0:
                            tf.margin_top = inset
                        tf.paragraphs[0].alignment = C
                        put(tf.paragraphs[0], label, size, colour, True)
            area = [{**s, "geo": s["geo"].intersection(frame)} for s in panels] if by_pat else panels
            area = [s for s in area if s["geo"].area > 0]
            if by_pat:
                mine = [s for s in polys if y0 <= s["geo"].centroid.y <= y1 and (len(parts) == 1 or ya <= s["geo"].centroid.y < yb or yb == by1)]
                here_stars = stars[(stars["Y"] >= ya) & (stars["Y"] < yb + (1 if yb == by1 else 0))] if len(stars) else stars
                cell = np.median([s["geo"].bounds[3] - s["geo"].bounds[1] for s in mine]) if mine else 1800
                size = float(np.clip(cell * k * 72 * .46, 6.5, 12))
                tag_w = max(.34, size * .05)
                tags, block = place_tags(here_stars, mine, tag_w / k)
                for s in mine:
                    v = vals.get(s["id"])
                    poly(s["geo"], shade(v), "#FFFFFF" if v is not None else "#C9D0CC", .75 if v is not None else .5, f"Shape {s['id']}",
                         re.sub(r"^0", "", f"{v:.2f}") if v is not None else "", CARD if v is not None and dark(v) else NAVY, label_shift(s["geo"], panels, block, min(.3, (size / 144 + .03) / (cell * k))), size)
                for s in area:
                    poly(s["geo"], None, NAVY, 1, f"Panel {s['name']}")
            else:
                for s in area:
                    poly(s["geo"], shade(vals.get(s["name"])), NAVY, 1, f"Panel {s['name']}")
                for s in polys:
                    poly(s["geo"], None, "#9DB0A6", .4, f"Shape {s['id']}")
            for s in area:
                b = s["geo"].bounds
                if by_pat and (b[3] - b[1]) * k < .2:
                    continue
                cy = (b[1] + b[3]) / 2
                hit = s["geo"].intersection(LineString([(x0 - 1, cy), (x1 + 1, cy)]))
                edge = hit.bounds[0] if not hit.is_empty else b[0]
                text(sl, sx(edge) - .86, sy(cy) - .12, .8, .24, s["name"], 12, NAVY, True, HEAD, R, MSO_ANCHOR.MIDDLE)
                v = vals.get(s["name"]) if not by_pat else None
                if v is not None:
                    q = s["geo"].centroid
                    text(sl, sx(q.x) - .35, sy(q.y) - .12, .7, .24, fmt(v, 3), 11, CARD if dark(v) else NAVY, True, None, C, MSO_ANCHOR.MIDDLE)
            if not by_pat:
                tag_w, size = .42, 9
                tags, _ = place_tags(stars, [], tag_w / k)
            for name, px, py, ty in tags:
                st_ = sl.shapes.add_shape(MSO_SHAPE.STAR_5_POINT, Inches(sx(px) - .085), Inches(sy(py) - .085), Inches(.17), Inches(.17))
                st_.name = name
                st_._element.remove(st_._element.find(qn("p:style")))
                st_.fill.solid()
                paint(st_.fill.fore_color, BLUE)
                paint(st_.line.color, CARD)
                st_.line.width = Pt(.75)
                tag = box(sl, sx(px) + .1, sy(ty) - .075, tag_w, .15, CARD, .04, False, f"{name} label")
                tf = tag.text_frame
                tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
                tf.vertical_anchor, tf.word_wrap = MSO_ANCHOR.MIDDLE, False
                tf.paragraphs[0].alignment = C
                put(tf.paragraphs[0], name, min(size, 9), BLUE, True)
        for i in range(5):
            b = box(sl, 3.25 + i * .42, 6.08, .42, .11, "#FFFFFF", 0.001, False, "Scale")
            b.fill.fore_color.rgb = RGBColor.from_string(scale_rgb(SEQ, i / 4)[1:])
        text(sl, 2.2, 6.02, .95, .22, fmt(lo, 2), 11, TEXT, align=R)
        text(sl, 5.43, 6.02, .95, .22, fmt(hi, 2), 11, TEXT)
        if len(stars):
            text(sl, 6.3, 6.02, 1.65, .22, "★ CPS location", 11, BLUE, align=R)
        box(sl, 8.3, 1.75, 4.533, 4.56)
        heading(sl, 8.52, 1.87, 4, "By panel")
        grid(sl, 8.47, 2.02, [.75, .95, 1.25, 1.25], ["", "VoW", "Injection mbd", "Delivered"],
             [[(r["Panel"], NAVY, True), (fmt(r["VoW"], 3), NAVY, True), fmt(r["Injection mbd"]), tint(r)] for _, r in pan.iterrows()], rowh=.26 if len(pan) > 5 else .3, size=11.5)
        pp = pat[(pat["Reservoir"] == res) & pat["VoW"].gt(0)].sort_values("VoW", ascending=False)
        n5 = min(5, len(pp) // 2)
        for x, ti, q in ((8.52, "Highest VoW", pp.head(n5)), (10.72, "Lowest VoW", pp.tail(n5).iloc[::-1])):
            heading(sl, x, 4.5, 2.0, ti)
            for i, (_, r) in enumerate(q.iterrows()):
                text(sl, x, 4.83 + i * .28, 1.5, .24, r["Pattern"], 11, NAVY, anchor=MSO_ANCHOR.MIDDLE)
                nm, cls = status(r["Delivery"])
                chip(sl, x + 1.52, 4.83 + i * .28, re.sub(r"^0", "", fmt(r["VoW"], 3)), cls, .5)

    # 6 Opportunity cross-plot ----------------------------------------------
    p = pat[pat["VoW"].notna() & pat["Gap mbd"].notna()]
    hit = p[(p["VoW"] > field["VoW"]) & (p["Delivery"] < .95)]
    if len(p) > 2:
        sl = slide("Where extra water helps most", f"{len(hit)} patterns have high VoW and an injection deficit", f"One dot is one pattern. High VoW = above {field['VoW']:.3f}.{scope}", basis, legend=False)
        box(sl, .5, 1.75, 8.0, 5.05)
        heading(sl, .72, 1.9, 7, "VoW against injection excess or deficit", "Right and low: high VoW and far below target")
        cd = XyChartData()
        rr = [r for r in RES_COLORS if r in set(p["Reservoir"])] + sorted(set(p["Reservoir"]) - set(RES_COLORS))
        for r in rr:
            s = cd.add_series(r)
            for _, q in p[p["Reservoir"] == r].iterrows():
                s.add_data_point(float(q["VoW"]), float(q["Gap mbd"]))
        ch = sl.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER, Inches(.62), Inches(2.4), Inches(7.75), Inches(4.3), cd).chart
        ch.has_title = False
        axes(ch, "+0;-0;0", True, "Excess / deficit, mbd", "VoW, stb/stb")
        ch.has_legend = True
        ch.legend.position, ch.legend.include_in_layout = XL_LEGEND_POSITION.TOP, False
        ch.category_axis.tick_labels.number_format, ch.category_axis.tick_labels.number_format_is_linked = "0.0", False
        ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
        ch.category_axis.minimum_scale = np.floor(p["VoW"].min() * 10) / 10
        ch.category_axis.maximum_scale = np.ceil(p["VoW"].max() * 10 + .01) / 10
        ch.category_axis.major_unit = .1
        for s, r in zip(ch.plots[0].series, rr):
            s.format.line.fill.background()
            s.marker.style, s.marker.size = XL_MARKER_STYLE.CIRCLE, 8
            s.marker.format.fill.solid()
            paint(s.marker.format.fill.fore_color, RES_COLORS.get(r, OTHER_COLOR))
            paint(s.marker.format.line.color, CARD)
        box(sl, 8.7, 1.75, 4.133, 5.05)
        heading(sl, 8.92, 1.9, 3.7, "Best candidates", "High VoW, below target, largest deficit × VoW")
        q = hit.nlargest(10, "Oil on gap mbd")
        if len(q):
            grid(sl, 8.87, 2.5, [1.8, .65, .7, .65], ["Pattern", "VoW", "Deficit mbd", "VRR"],
                 [[(r["Pattern"], NAVY, True), fmt(r["VoW"], 3), (fmt(-r["Gap mbd"]), RED, True), fmt(r["VRR"], 2)] for _, r in q.iterrows()], rowh=.33)

    # 7 Priority -------------------------------------------------------------
    for start in range(0, len(prio), 30):
        part = prio.iloc[start:start + 30]
        half = (len(part) + 1) // 2
        a = prio.iloc[0]
        top = f"{a['CPS']} {a['Shown']}" if a["Shown"] != a["Manifold"] else a["Shown"]
        logic = ranking_logic(len(prio))
        sl = slide("Water injection priority", f"{top} {a['Reservoir']} comes first" if start == 0 else "Injection priority, continued",
                   (f"Delivered = share of the {target_name}: red below 95%, green 95 to 105%, blue above." if SHOW_DEL else f"{len(prio)} groups with injection.") + scope,
                   "How the ranking works. " + " ".join(f"{h}: {b}" for h, b in logic)
                   + " A screening order. Check injectivity, fracture pressure, well integrity and manifold capacity before changing rates. " + basis, legend=False)
        for x, q in ((.5, part.iloc[:half]), (6.767, part.iloc[half:])):
            if q.empty:
                continue
            box(sl, x, 1.27, 6.067, 4.56)
            grid(sl, x + .1, 1.34, [.46, .52, 1.04, .98, .57, .57, .56, .48, .69], ["", "CPS", "Manifold", "Reservoir", "Score", "VoW", "Oil mbd", "VRR", "Deliv." if SHOW_DEL else "Margin psi"],
                 [[r["No"], r["CPS"], r["Shown"], r["Reservoir"], (fmt(r["Score"], 0) + ("*" if r["Missing"] else ""), NAVY, True), fmt(r["VoW"], 3), fmt(r["Supported mbd"]), fmt(r["VRR"], 2),
                   tint(r) if SHOW_DEL else fmt(r["Margin"], 0)] for i, r in q.iterrows()], rowh=.268, size=11, left=4, first=0)
        box(sl, .5, 5.93, 12.333, 1.03, BAND, .08, False, "Ranking logic")
        for i, (h, b) in enumerate(logic):
            text(sl, .66 + i * 4.07, 5.98, 3.87, .2, h, 11.5, NAVY, True, HEAD)
            text(sl, .66 + i * 4.07, 6.2, 3.87, .72, b + (" * = a measure is missing." if i == 1 and prio["Missing"].any() else ""), 11)
    prs.core_properties.title, prs.core_properties.author = "Rumaila pattern waterflood: Value of Water", ""
    out = io.BytesIO()
    prs.save(out)
    return out.getvalue()


with deck_slot:
    st.download_button("Create slides", functools.partial(build_deck, priority_groups()), "Rumaila_VoW_slides.pptx",
                       "application/vnd.openxmlformats-officedocument.presentationml.presentation", type="primary", width="stretch", on_click="ignore",
                       help="Builds an editable PowerPoint deck from the current data, target and filters.")


{"Overview": page_overview, "CPS Ranking": page_cps, "VoW Map": page_map,
 "Manifolds": lambda: ranking_page(man, "Manifold", ["Manifold", "CPS"], "Manifold", "Status"),
 "Patterns": lambda: ranking_page(pat, "Pattern", ["Pattern", "Reservoir", "CPS", "Manifold"], "Pattern", "Reservoir"),
 "Diagnostics": page_diag, "Data & Method": page_method}[page]()
footer(page, PN, len(PAGES))
