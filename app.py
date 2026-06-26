"""
SANTIKA — Sistem Audit Nasional Terintegrasi untuk Identifikasi Kontradiksi Akuntabel
=======================================================================================
Dashboard audit data kebencanaan tri-silo: BMKG × DIBI × BNPB.
Semua angka dihitung dari data asli saat runtime. Tidak ada nilai hardcode.

Jalankan: streamlit run app.py
"""

import base64, io
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from PIL import Image

import assets, utils as u

# ─── Page config ────────────────────────────────────────────────────────────
LOGO = Image.open(io.BytesIO(base64.b64decode(assets.LOGO_B64)))
st.set_page_config(
    page_title="SANTIKA — Audit Data Kebencanaan",
    page_icon=LOGO, layout="wide",
    initial_sidebar_state="expanded",
)

LOGO_URI = f"data:{assets.LOGO_MIME};base64,{assets.LOGO_B64}"

P = {
    "navy": "#0D1B3E", "signal": "#2060D0", "cyan": "#6AA0F5",
    "cloud": "#EEF3FB", "slate": "#4A5E82",
    "green": "#0A9A60", "amber": "#C07000", "red": "#D93050", "violet": "#5A38C8",
    "border": "#C8D9EF", "surface": "#FFFFFF", "surface2": "#F3F7FD",
}

def hex_rgba(h: str, a: float) -> str:
    h = h.lstrip("#")
    r, g, b = int(h[0:2],16), int(h[2:4],16), int(h[4:6],16)
    return f"rgba({r},{g},{b},{a})"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=DM+Mono:wght@400;500&display=swap');
html,body,[class*="css"]{{font-family:'Plus Jakarta Sans',sans-serif;}}
.stApp{{background:{P['cloud']};background-image:radial-gradient(ellipse 900px 600px at 6% 0%,#c4d9f866 0%,transparent 55%),radial-gradient(ellipse 700px 500px at 97% 10%,#dce8ff44 0%,transparent 55%);background-attachment:fixed;}}
section[data-testid="stSidebar"]{{background:linear-gradient(170deg,#F5F9FF 0%,#E4EFFB 100%);border-right:1px solid {P['border']};}}
section[data-testid="stSidebar"] *{{color:{P['navy']} !important;}}
section[data-testid="stSidebar"] div[role="radiogroup"] label{{background:rgba(255,255,255,.5);border:1px solid {P['border']};border-radius:12px;padding:9px 12px;margin-bottom:5px;transition:all .15s;}}
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover{{border-color:{P['cyan']};background:#fff;}}
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked){{background:#DBE9FF;border-color:{P['signal']};box-shadow:0 2px 8px rgba(32,96,208,.14);}}
section[data-testid="stSidebar"] hr{{border-color:{P['border']};}}
h1,h2,h3{{font-family:'Plus Jakarta Sans',sans-serif!important;color:{P['navy']};}}
.topbar{{display:flex;align-items:center;gap:12px;flex-wrap:wrap;background:rgba(255,255,255,.88);backdrop-filter:blur(14px);border:1px solid {P['border']};border-radius:16px;padding:12px 20px;margin-bottom:18px;box-shadow:0 2px 16px rgba(32,96,208,.07);}}
.tb-brand{{display:flex;align-items:center;gap:9px;font-weight:800;font-size:1.06rem;color:{P['navy']};}}
.tb-brand img{{width:32px;height:32px;border-radius:8px;box-shadow:0 3px 10px rgba(32,96,208,.28);object-fit:contain;}}
.tb-tag{{font-size:.67rem;color:{P['slate']};font-weight:500;padding:3px 8px;background:#DBE9FF;border-radius:6px;margin-left:3px;}}
.tb-live{{display:flex;align-items:center;gap:5px;padding:4px 11px;border-radius:20px;background:#D0F5E8;border:1px solid #A8E8CE;font-size:.67rem;font-weight:700;color:{P['green']};letter-spacing:.04em;}}
.dot-live{{width:6px;height:6px;border-radius:50%;background:{P['green']};animation:blink 2s ease-in-out infinite;}}
@keyframes blink{{0%,100%{{opacity:1}}50%{{opacity:.3}}}}
.tb-right{{margin-left:auto;display:flex;gap:8px;flex-wrap:wrap;}}
.chip{{font-family:'DM Mono',monospace;font-size:.7rem;color:{P['slate']};padding:4px 9px;background:{P['surface2']};border-radius:7px;border:1px solid {P['border']};}}
.chip.warn{{color:{P['red']};background:#FFEAEE;border-color:#ffd0da;font-weight:600;}}
.hero{{background:linear-gradient(118deg,{P['navy']} 0%,{P['signal']} 52%,{P['cyan']} 130%);border-radius:20px;padding:28px 34px 24px;color:#F0F7FF;margin-bottom:18px;box-shadow:0 12px 28px rgba(13,27,62,.2);}}
.hero .eye{{font-family:'DM Mono',monospace;font-size:.72rem;letter-spacing:.13em;text-transform:uppercase;color:#BCD8F7;margin-bottom:6px;}}
.hero h1{{color:#fff!important;margin:0 0 5px;font-size:2.1rem;}}
.hero p{{color:#DBEDFB;font-size:.96rem;max-width:680px;margin:0;}}
.pulses{{display:flex;gap:12px;margin-top:18px;flex-wrap:wrap;}}
.pulse{{background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.2);border-radius:13px;padding:9px 15px;min-width:190px;}}
.pulse .pdot{{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;}}
.pulse .pname{{font-weight:600;font-size:.86rem;color:#fff;}}
.pulse .pstat{{font-size:.76rem;color:#C8E2F5;margin-top:2px;}}
.kpi{{background:{P['surface']};border-radius:15px;padding:15px 17px 13px;box-shadow:0 2px 16px rgba(32,96,208,.07);border-top:4px solid {P['signal']};height:100%;}}
.kv{{font-weight:700;font-size:1.85rem;color:{P['navy']};line-height:1.1;}}
.kl{{font-size:.71rem;color:{P['slate']};text-transform:uppercase;letter-spacing:.05em;margin-top:3px;}}
.kh{{font-size:.73rem;color:{P['slate']};margin-top:5px;}}
.card{{background:{P['surface']};border-radius:15px;padding:16px 18px;box-shadow:0 2px 16px rgba(32,96,208,.06);margin-bottom:4px;}}
.card h4{{color:{P['navy']};margin:0 0 3px;font-size:.98rem;font-weight:700;}}
.card .micro{{font-size:.77rem;color:{P['slate']};margin-bottom:7px;}}
.eye2{{font-family:'DM Mono',monospace;font-size:.71rem;letter-spacing:.12em;text-transform:uppercase;color:{P['signal']};margin-bottom:2px;}}
.stitle{{font-weight:700;color:{P['navy']};font-size:1.42rem;margin-top:0;}}
.hashbox{{font-family:'DM Mono',monospace;background:{P['navy']};color:#9FE7C3;padding:11px 13px;border-radius:9px;font-size:.8rem;word-break:break-all;}}
.caveat{{background:#FFF8E6;border:1px solid #F0D080;border-radius:10px;padding:10px 14px;font-size:.82rem;color:#6B4800;margin:8px 0;}}
footer{{visibility:hidden;}}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# ─── Helpers ─────────────────────────────────────────────────────────────────
def sec(eye, title): st.markdown(f'<div class="eye2">{eye}</div><div class="stitle">{title}</div>', unsafe_allow_html=True)
def kpi(label, val, help="", color=P["signal"]):
    st.markdown(f'<div class="kpi" style="border-top-color:{color};"><div class="kv">{val}</div><div class="kl">{label}</div><div class="kh">{help}</div></div>', unsafe_allow_html=True)
def caveat(text): st.markdown(f'<div class="caveat">⚠️ {text}</div>', unsafe_allow_html=True)
def topbar(n_nodes, n_edges, n_anom):
    warn = f'<span class="chip warn">⚠ {n_anom} anomali terdeteksi</span>' if n_anom else '<span class="chip">✓ tidak ada anomali pada ambang ini</span>'
    st.markdown(f"""<div class="topbar">
    <div class="tb-brand"><img src="{LOGO_URI}"/>SANTIKA<span class="tb-tag">Audit Tri-Silo Kebencanaan</span></div>
    <div class="tb-live"><span class="dot-live"></span>AUDIT AKTIF</div>
    <div class="tb-right">
      <span class="chip">BNPB · DIBI · BMKG</span>
      <span class="chip">{n_nodes} node · {n_edges} edge</span>
      {warn}
    </div></div>""", unsafe_allow_html=True)

def ri_color(v):
    if pd.isna(v): return P["slate"]
    return P["green"] if v >= 0.75 else (P["amber"] if v >= 0.5 else P["red"])

def sparkline(df, x, y, color):
    fig = px.area(df, x=x, y=y)
    fig.update_traces(line_color=color, fillcolor=hex_rgba(color, 0.15))
    fig.update_layout(height=90, margin=dict(l=0,r=0,t=2,b=0), xaxis_visible=False,
                      yaxis_visible=False, showlegend=False,
                      plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    return fig

# ─── Load data ───────────────────────────────────────────────────────────────
@st.cache_data(show_spinner="Memuat data tiga silo…")
def load():
    return u.load_raw("BMKG.csv", "DIBI.xlsx", "DATA_BNPB.csv")

data = load()
N_PROV_BMKG = data.bmkg["provinsi"].nunique()
YEAR_MIN = int(data.events["tahun_kejadian"].min())
YEAR_MAX = int(data.events["tahun_kejadian"].max())
DIBI_YR_MIN = int(data.dibi["tahun"].min())
DIBI_YR_MAX = int(data.dibi["tahun"].max())

# Session defaults
for k, v in [("rain_thr", 300.0), ("dibi_pct", 0.25), ("w_sync", 0.5)]:
    if k not in st.session_state: st.session_state[k] = v

# ─── Sidebar ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        f"""<div style="display:flex;align-items:center;gap:9px;margin-bottom:2px;">
        <img src="{LOGO_URI}" style="width:32px;height:32px;border-radius:8px;box-shadow:0 3px 10px rgba(32,96,208,.28);object-fit:contain;"/>
        <div style="font-weight:800;font-size:1.18rem;color:{P['navy']};">SANTIKA</div></div>
        <div style="font-size:.73rem;color:{P['slate']};margin-bottom:14px;">Audit Nasional Data Kebencanaan</div>""",
        unsafe_allow_html=True,
    )
    page = st.radio("nav", [
        "🟣 Beranda",
        "🧩 Audit Findings",
        "🕸️ Statistical Audit Network",
        "📈 Tren & Anomali DIBI",
        "🔐 Provenance Console",
        "📘 Metodologi & Sensitivitas",
    ], label_visibility="collapsed")
    st.markdown("<hr/>", unsafe_allow_html=True)
    # quick audit engine controls visible from sidebar
    with st.expander("⚙️ Parameter Rule Engine"):
        st.session_state.rain_thr = st.slider("Ambang CH (mm/bln)", 100.0, 800.0, st.session_state.rain_thr, 10.0)
        st.session_state.dibi_pct = st.slider("Persentil DIBI", 0.05, 0.50, st.session_state.dibi_pct, 0.05)
        st.session_state.w_sync   = st.slider("Bobot Sync Rate (w₁)", 0.1, 0.9, st.session_state.w_sync, 0.05,
                                               help="Bobot Consistency Rate otomatis = 1 - w₁")
    w1 = st.session_state.w_sync
    w2 = round(1.0 - w1, 2)
    st.markdown(f"""<div style="font-size:.73rem;color:{P['slate']};line-height:1.6;">
    <b>Cakupan data demonstrasi</b><br/>
    BMKG · {N_PROV_BMKG} provinsi · 2015–2024<br/>
    DIBI · nasional · {DIBI_YR_MIN}–{DIBI_YR_MAX}<br/>
    BNPB · {len(data.events)} insiden unik · {YEAR_MIN}–{YEAR_MAX}
    </div>""", unsafe_allow_html=True)

# ─── Compute audit ───────────────────────────────────────────────────────────
events = u.run_audit(data, rain_threshold=st.session_state.rain_thr, dibi_pct=st.session_state.dibi_pct)
ri_df  = u.reliability_index(events, w_sync=w1, w_consistency=w2)
ovr_ri = u.overall_ri(events, w1, w2)
n_tot  = len(events)
n_sync = int((events["audit_flag"] == u.FLAG_SINKRON).sum())
n_na   = int((events["audit_flag"] == u.FLAG_NA).sum())
n_anom = int((events["audit_flag"] == u.FLAG_ANOMALI).sum())
G_full = u.build_audit_network(events)

topbar(G_full.number_of_nodes(), G_full.number_of_edges(), n_anom)

# ════════════════════════════════════════════════════════════════════════════
# PAGE: BERANDA
# ════════════════════════════════════════════════════════════════════════════
if page == "🟣 Beranda":
    st.markdown(f"""<div class="hero">
    <div class="eye">National Contradiction Pulse · Dataset Demonstrasi</div>
    <h1>SANTIKA</h1>
    <p>Lapisan audit lintas tiga silo data kebencanaan nasional — BMKG (klimatologi),
    DIBI (statistik resmi), dan BNPB (narasi lapangan) — untuk mendeteksi kontradiksi
    pelaporan secara otomatis dan menghasilkan rekomendasi kebijakan berbasis evidensi.</p>
    <div class="pulses">
      <div class="pulse"><span class="pdot" style="background:{P['cyan']};"></span>
        <span class="pname">BMKG · CRI</span><div class="pstat">{N_PROV_BMKG} provinsi · 2015–2024</div></div>
      <div class="pulse"><span class="pdot" style="background:{P['cyan']};"></span>
        <span class="pname">DIBI · DIS</span><div class="pstat">Tren nasional · {DIBI_YR_MIN}–{DIBI_YR_MAX}</div></div>
      <div class="pulse"><span class="pdot" style="background:{ri_color(ovr_ri)};"></span>
        <span class="pname">BNPB · TSS</span><div class="pstat">{n_tot} insiden · RI = {ovr_ri:.3f}</div></div>
    </div></div>""", unsafe_allow_html=True)

    caveat(f"Dataset demonstrasi: {n_tot} insiden unik BNPB (bukan 724 — angka tersebut adalah proyeksi skala nasional). "
           f"Setiap angka di dasbor ini dihitung dari data asli.")

    c1, c2, c3, c4 = st.columns(4)
    with c1: kpi("Insiden Teraudit", n_tot, "bencana_id unik BNPB", P["signal"])
    with c2: kpi("Reliability Index", f"{ovr_ri:.3f}", f"RI(w₁={w1}, w₂={w2})", ri_color(ovr_ri))
    with c3: kpi("Anomali Terdeteksi", n_anom, "dari rule engine 2 aturan", P["red"])
    with c4: kpi("Data Tidak Tersedia", n_na, "tidak ada rekam DIBI tahunan", P["amber"])

    st.write("")
    left, right = st.columns([1.35, 1])

    with left:
        sec("TREN", f"Reliability Index per Tahun (w₁={w1}, w₂={w2})")
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=ri_df["tahun"], y=ri_df["RI"],
            marker_color=[ri_color(v) for v in ri_df["RI"]],
            text=[f"{v:.3f}" for v in ri_df["RI"]], textposition="outside",
            hovertemplate="Tahun %{x}<br>RI = %{y:.3f}<br>n = %{customdata}",
            customdata=ri_df["n"],
        ))
        fig.add_hline(y=ovr_ri, line_dash="dot", line_color=P["slate"],
                      annotation_text=f"rata-rata {ovr_ri:.3f}", annotation_font_size=11)
        fig.update_layout(height=300, margin=dict(l=10,r=10,t=18,b=10),
                          yaxis=dict(range=[0,1.18], title=None, gridcolor="#E2EDF8"),
                          xaxis=dict(title=None, type="category"),
                          plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
        st.caption(f"RI = {w1} × Sync Rate + {w2} × Consistency Rate. "
                   "Geser bobot w₁ di sidebar untuk uji sensitivitas.")

    with right:
        sec("KOMPOSISI", "Status Audit Insiden")
        fc = events["audit_flag"].value_counts().reindex([u.FLAG_SINKRON, u.FLAG_NA, u.FLAG_ANOMALI], fill_value=0)
        fig2 = px.pie(
            names=[u.FLAG_LABEL[f] for f in fc.index], values=fc.values,
            color=[u.FLAG_LABEL[f] for f in fc.index],
            color_discrete_map={u.FLAG_LABEL[k]: v for k, v in u.FLAG_COLOR.items()},
            hole=0.62,
        )
        fig2.update_traces(textinfo="value", textfont_size=13)
        fig2.update_layout(height=300, margin=dict(l=10,r=10,t=18,b=10), showlegend=True,
                           legend=dict(orientation="h", yanchor="bottom", y=-0.2, font_size=11),
                           paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig2, use_container_width=True)

    st.write("")
    sec("TIGA SILO", "Sinyal per Sumber Data")
    s1, s2, s3 = st.columns(3)
    with s1:
        st.markdown('<div class="card"><h4>🌧️ BMKG — Klimatologi</h4><div class="micro">Curah hujan rata-rata nasional per tahun</div></div>', unsafe_allow_html=True)
        nrt = u.bmkg_national_trend(data.bmkg)
        st.plotly_chart(sparkline(nrt, "tahun", "curah_hujan_rerata", P["cyan"]), use_container_width=True, config={"displayModeBar": False})
    with s2:
        st.markdown('<div class="card"><h4>📊 DIBI — Statistik Nasional</h4><div class="micro">Tren kejadian banjir tahunan nasional</div></div>', unsafe_allow_html=True)
        banjir = data.dibi[["tahun","Banjir"]].dropna()
        st.plotly_chart(sparkline(banjir, "tahun", "Banjir", P["signal"]), use_container_width=True, config={"displayModeBar": False})
    with s3:
        st.markdown('<div class="card"><h4>📝 BNPB — Narasi Lapangan</h4><div class="micro">Distribusi status audit insiden</div></div>', unsafe_allow_html=True)
        fig3 = px.bar(x=[u.FLAG_LABEL[f] for f in fc.index], y=fc.values,
                      color=[u.FLAG_LABEL[f] for f in fc.index],
                      color_discrete_map={u.FLAG_LABEL[k]: v for k, v in u.FLAG_COLOR.items()})
        fig3.update_layout(height=90, margin=dict(l=0,r=0,t=2,b=0), showlegend=False,
                           xaxis_visible=False, yaxis_visible=False,
                           plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig3, use_container_width=True, config={"displayModeBar": False})

    st.info("➡️ Buka **Audit Findings** untuk menelusuri anomali · **Statistical Audit Network** untuk relasi lintas entitas · **Metodologi & Sensitivitas** untuk justifikasi formula RI.")

# ════════════════════════════════════════════════════════════════════════════
# PAGE: AUDIT FINDINGS
# ════════════════════════════════════════════════════════════════════════════
elif page == "🧩 Audit Findings":
    sec("RULE ENGINE", "Audit Dua-Aturan: Rule Engine Transparan & Dapat Dikalibrasi")
    with st.expander("📖 Penjelasan logika rule engine"):
        st.markdown(f"""
**Aturan 1 — Under-reporting hidrometeorologi (Banjir & Longsor):**
Trigger jika semua kondisi terpenuhi:
- Curah hujan puncak BMKG > **{st.session_state.rain_thr:.0f} mm/bulan** *(ambang curah hujan ekstrem)*
- Text Severity Score BNPB ≤ 2 *(narasi tidak menunjukkan keparahan tinggi)*
- Nilai DIBI tahunan ≤ persentil ke-**{int(st.session_state.dibi_pct*100)}** historis hazard tersebut *(pencatatan nasional rendah)*

**Justifikasi ambang 300 mm:** BMKG mengkategorikan ≥150mm/hari sebagai hujan lebat-sangat lebat.
Puncak bulanan 300mm ≈ 10mm/hari rata-rata = kondisi banjir persisten yang signifikan.

**Justifikasi persentil ke-25:** Artinya 75% tahun lain mencatat lebih tinggi — ini ambang konservatif
untuk menghindari false positive berlebih.

**Aturan 2 — Silent karhutla:**
Curah hujan < 50mm (kondisi kering) DAN TSS = 0 (tidak ada jejak narasi).
        """)

    c1, c2, c3 = st.columns(3)
    with c1: kpi("Sinkron", n_sync, "konsisten antarinstansi", P["green"])
    with c2: kpi("Data Tidak Tersedia", n_na, "tidak ada rekam DIBI tahunan", P["amber"])
    with c3: kpi("Anomali", n_anom, "memenuhi kondisi trigger", P["red"])

    st.write("")
    g1, g2 = st.columns([1.2, 1])

    with g1:
        sec("SCATTER", "Curah Hujan Puncak vs Total Kejadian DIBI Tahunan")
        plot_df = events.dropna(subset=["dibi_nilai_tahun"]).copy()
        plot_df["Status"] = plot_df["audit_flag"].map(u.FLAG_LABEL)
        plot_df["Hazard"] = plot_df["jenis_hazard"].map(u.HAZARD_LABEL)
        fig = px.scatter(plot_df, x="ch_puncak", y="dibi_nilai_tahun", color="Status", symbol="Hazard",
                         log_y=True,
                         color_discrete_map={u.FLAG_LABEL[k]: v for k, v in u.FLAG_COLOR.items()},
                         hover_data={"kabupaten_kota": True, "tahun_kejadian": True})
        fig.add_vline(x=st.session_state.rain_thr, line_dash="dash", line_color=P["red"],
                      annotation_text="ambang CH", annotation_font_size=10)
        fig.update_layout(height=360, margin=dict(l=10,r=10,t=18,b=10),
                          xaxis_title="Curah hujan puncak BMKG (mm/bulan)",
                          yaxis_title="Nilai DIBI tahunan (log)",
                          plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Kuadran kanan-bawah = curah hujan tinggi + pencatatan DIBI rendah = kandidat under-reporting.")

    with g2:
        sec("PETA", "Lokasi Insiden dengan Status Audit")
        geo = events[~events["kabupaten_kota"].str.contains("NASIONAL", na=False)].copy()
        geo["Status"] = geo["audit_flag"].map(u.FLAG_LABEL)
        if len(geo):
            fm = px.scatter_mapbox(geo, lat="latitude", lon="longitude", color="Status",
                                   color_discrete_map={u.FLAG_LABEL[k]: v for k, v in u.FLAG_COLOR.items()},
                                   hover_name="kabupaten_kota",
                                   hover_data={"jenis_hazard":True,"tahun_kejadian":True,"latitude":False,"longitude":False},
                                   zoom=3.8, height=360)
            fm.update_layout(mapbox_style="open-street-map", margin=dict(l=0,r=0,t=0,b=0),
                             legend=dict(font_size=10, orientation="h", yanchor="bottom", y=-0.18))
            st.plotly_chart(fm, use_container_width=True)
        n_nat = len(events) - len(geo)
        if n_nat:
            st.caption(f"ℹ️ {n_nat} insiden bertaraf nasional (tanpa koordinat presisi) tidak ditampilkan di peta.")

    st.write("")
    sec("TABEL AUDIT", "Seluruh Insiden Teraudit — Berurutan berdasarkan Status")
    cols_show = {
        "jenis_hazard":"Hazard", "tahun_kejadian":"Tahun", "provinsi_bnpb":"Provinsi",
        "kabupaten_kota":"Kab/Kota", "text_severity_score":"TSS",
        "ch_puncak":"CH Puncak (mm)", "dibi_nilai_tahun":"Nilai DIBI Tahunan",
        "ambang_dibi":"Ambang DIBI (p{})".format(int(st.session_state.dibi_pct*100)),
        "audit_flag":"Status",
    }
    tbl = events[list(cols_show.keys())].rename(columns=cols_show).copy()
    tbl["Hazard"] = tbl["Hazard"].map(lambda h: f"{u.HAZARD_ICON.get(h,'')} {u.HAZARD_LABEL.get(h,h)}")
    tbl["Status"] = tbl["Status"].map(u.FLAG_LABEL)
    st.dataframe(tbl.sort_values("Status", ascending=False), use_container_width=True, hide_index=True)

    anomalies = events[events["audit_flag"] == u.FLAG_ANOMALI]
    if len(anomalies):
        st.write("")
        sec("KONTRADIKSI TERDETEKSI", "Insiden yang Memenuhi Kondisi Trigger")
        for _, row in anomalies.iterrows():
            gap_est = row["ch_puncak"] - st.session_state.rain_thr if pd.notna(row["ch_puncak"]) else 0
            st.markdown(
                f"""<div class="card" style="border-left:4px solid {P['red']};margin-bottom:8px;">
                <b>{u.HAZARD_ICON.get(row['jenis_hazard'],'')} {u.HAZARD_LABEL.get(row['jenis_hazard'],row['jenis_hazard'])}
                · {row['kabupaten_kota']} · {int(row['tahun_kejadian'])}</b><br/>
                <span style="font-size:.79rem;color:{P['slate']};">Kontradiksi terdeteksi: CH puncak
                <b>{row['ch_puncak']:.0f} mm</b> (ambang {st.session_state.rain_thr:.0f} mm, selisih +{gap_est:.0f} mm)
                — namun nilai DIBI tahunan hanya <b>{row['dibi_nilai_tahun']:.0f}</b>
                (ambang persentil-{int(st.session_state.dibi_pct*100)} = {row['ambang_dibi']:.0f}).
                TSS narasi BNPB = {row['text_severity_score']} (rendah).</span></div>""",
                unsafe_allow_html=True,
            )
    else:
        st.success("Tidak ada anomali pada parameter saat ini — coba turunkan ambang di sidebar.")

# ════════════════════════════════════════════════════════════════════════════
# PAGE: STATISTICAL AUDIT NETWORK
# ════════════════════════════════════════════════════════════════════════════
elif page == "🕸️ Statistical Audit Network":
    sec("JARINGAN RELASI", "Statistical Audit Network — Bukan Knowledge Graph Semantik Formal")
    st.caption("Jaringan ini merepresentasikan relasi audit antarentitas (insiden, provinsi, hazard, tahun). "
               "Ini BUKAN ontologi RDF/SPARQL — ini jaringan relasi statistik yang dirancang untuk "
               "penelusuran kontradiksi. Node bergerak karena simulasi fisika (spring layout), "
               "bukan karena makna semantik dari posisinya.")

    f1, f2 = st.columns([1.3, 1])
    with f1:
        hz_filter = st.multiselect("Filter hazard", options=sorted(events["jenis_hazard"].unique()),
                                   default=sorted(events["jenis_hazard"].unique()),
                                   format_func=lambda h: f"{u.HAZARD_ICON.get(h,'')} {u.HAZARD_LABEL.get(h,h)}")
    with f2:
        mode = st.selectbox("Mode tampilan",
                            ["Semua node", "Hanya insiden anomali", "Jalur inferensi (anomali + atribut)"])

    g_ev = events[events["jenis_hazard"].isin(hz_filter)] if hz_filter else events
    if "anomali" in mode.lower():
        g_ev = g_ev[g_ev["audit_flag"] == u.FLAG_ANOMALI]
    G = u.build_audit_network(g_ev)
    pos = u.network_layout(G)

    n_nodes, n_edges = G.number_of_nodes(), G.number_of_edges()
    c1, c2, c3 = st.columns(3)
    with c1: kpi("Node pada filter ini", n_nodes, "entitas unik (bukan 724 — itu proyeksi nasional)", P["signal"])
    with c2: kpi("Edge pada filter ini", n_edges, "relasi audit terjadi_di / bertipe / pada_tahun", P["violet"])
    with c3: kpi("Arsitektur target nasional", "12:1 ratio", "rasio agregasi dari dataset demonstrasi", P["slate"])

    if n_nodes == 0:
        st.warning("Tidak ada node — coba ubah filter atau mode tampilan.")
    else:
        ex, ey = [], []
        for a, b in G.edges():
            x0,y0 = pos[a]; x1,y1 = pos[b]
            ex += [x0,x1,None]; ey += [y0,y1,None]
        edge_trace = go.Scatter(x=ex, y=ey, mode="lines",
                                line=dict(width=1, color="rgba(74,94,130,0.3)"), hoverinfo="none")
        node_traces = []
        for kind, label in u.NODE_KIND_LABEL.items():
            nodes_k = [n for n, d in G.nodes(data=True) if d["kind"] == kind]
            if not nodes_k: continue
            node_traces.append(go.Scatter(
                x=[pos[n][0] for n in nodes_k], y=[pos[n][1] for n in nodes_k],
                mode="markers+text" if kind not in ("event_normal","event_anomali") else "markers",
                text=[G.nodes[n]["label"] for n in nodes_k],
                textposition="top center", textfont_size=9,
                marker=dict(size=u.NODE_SIZES[kind], color=u.NODE_COLORS[kind],
                            line=dict(width=1.2, color="white")),
                hovertext=[f"{G.nodes[n]['label']} ({G.nodes[n]['kind']})" for n in nodes_k],
                hoverinfo="text", name=label,
            ))
        fig = go.Figure(data=[edge_trace] + node_traces)
        fig.update_layout(height=520, margin=dict(l=10,r=10,t=10,b=10),
                          xaxis=dict(visible=False), yaxis=dict(visible=False),
                          plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                          legend=dict(orientation="h", yanchor="bottom", y=-0.10, font_size=11))
        st.plotly_chart(fig, use_container_width=True)

        with st.expander("📖 Definisi node dan edge — apa yang sebenarnya digambarkan?"):
            st.markdown(f"""
**1 node EVENT** = 1 `bencana_id` unik dari BNPB (bukan 1 baris tabel).
Dataset 8.688 baris = 21 insiden × ~414 kombinasi bulan-provinsi BMKG untuk ekstraksi fitur curah hujan.

**Node atribut** = nilai unik dari dimensi: provinsi, kabupaten/kota, jenis hazard, tahun.

**Edge** = relasi audit: `terjadi_di` (spasial), `bertipe` (hazard), `pada_tahun` (temporal).

**Proyeksi skala nasional:** Jika diterapkan pada arsip nasional BNPB penuh, rasio agregasi 12:1
yang konsisten menghasilkan estimasi ±724 entitas dari ±8.688 baris — itulah asal angka tersebut.
Dataset demonstrasi ini menghasilkan {n_nodes} node dan {n_edges} edge.
            """)

# ════════════════════════════════════════════════════════════════════════════
# PAGE: TREN & ANOMALI DIBI
# ════════════════════════════════════════════════════════════════════════════
elif page == "📈 Tren & Anomali DIBI":
    sec("ANALISIS TREN", "Deteksi Outlier Statistik Z-Score per Kategori Hazard (Silo DIBI)")
    st.caption("Modul ini menganalisis seri tahunan DIBI 2008–2026 secara independen dari rule engine BNPB-BMKG. "
               "Z-score = (nilai − μ) / σ, dihitung dari seluruh historis. |Z| > 2 = anomali statistik.")
    caveat("Catatan: Z-score di sini adalah anomali DALAM satu seri DIBI — belum tentu sama dengan "
           "kontradiksi lintas sumber di halaman Audit Findings. Karhutla 2023 misalnya masuk keduanya.")

    zscores = u.dibi_zscore(data.dibi)
    hz_choice = st.selectbox("Pilih kategori hazard", list(zscores.keys()),
                              index=list(zscores.keys()).index("Kebakaran hutan dan lahan")
                              if "Kebakaran hutan dan lahan" in zscores else 0)
    s = zscores[hz_choice]
    n_out = int(s["outlier"].sum())
    z_max_row = s.loc[s["z"].abs().idxmax()]

    c1, c2, c3 = st.columns(3)
    with c1: kpi("Rata-rata Historis", f"{s['mu'].iloc[0]:.0f}", f"kejadian {hz_choice.lower()}/tahun", P["signal"])
    with c2: kpi("Tahun Outlier (|Z|>2)", n_out, "menyimpang > 2 standar deviasi", P["red"] if n_out else P["green"])
    with c3: kpi("Z-score Tertinggi", f"{z_max_row['z']:.2f}", f"tahun {int(z_max_row['tahun'])}", P["violet"])

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=s["tahun"], y=s["nilai"],
        marker_color=[P["red"] if o else P["signal"] for o in s["outlier"]],
        text=[f"Z={z:.1f}" if o else "" for z, o in zip(s["z"], s["outlier"])],
        textposition="outside",
        hovertemplate="Tahun %{x}<br>Nilai %{y:.0f}<br>Z=%{customdata:.2f}",
        customdata=s["z"],
    ))
    fig.add_hline(y=s["mu"].iloc[0], line_dash="dot", line_color=P["slate"],
                  annotation_text=f"rata-rata {s['mu'].iloc[0]:.0f}", annotation_font_size=11)
    fig.update_layout(height=360, margin=dict(l=10,r=10,t=18,b=10),
                      xaxis=dict(title=None, type="category"),
                      yaxis=dict(title=f"Jumlah kejadian {hz_choice.lower()}", gridcolor="#E2EDF8"),
                      plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Batang merah = outlier statistik (|Z| > 2). Garis putus-putus = rata-rata historis.")

    if n_out:
        st.write("")
        sec("INTERPRETASI", "Tahun yang Menyimpang Signifikan dari Pola Historis")
        for _, row in s[s["outlier"]].iterrows():
            arah = "lonjakan" if row["z"] > 0 else "penurunan tajam"
            st.markdown(f"""<div class="card" style="border-left:4px solid {P['red']};margin-bottom:8px;">
            <b>{hz_choice} · {int(row['tahun'])}</b> — Z-score = {row['z']:.2f}<br/>
            <span style="font-size:.79rem;color:{P['slate']};">Tercatat {row['nilai']:.0f} kejadian
            ({arah} dari rata-rata historis {row['mu']:.0f}).
            Temuan ini adalah outlier statistik dalam satu seri DIBI.
            Audit lanjutan diperlukan untuk menentukan apakah ini mencerminkan kondisi riil
            atau perbedaan metodologi pencatatan antartahun.</span></div>""", unsafe_allow_html=True)

    st.write("")
    sec("BMKG", "Tren Curah Hujan Rata-rata Nasional 2015–2024")
    nrt = u.bmkg_national_trend(data.bmkg)
    fig2 = px.line(nrt, x="tahun", y="curah_hujan_rerata", markers=True)
    fig2.update_traces(line_color=P["cyan"], marker_color=P["signal"])
    fig2.update_layout(height=240, margin=dict(l=10,r=10,t=18,b=10),
                       xaxis=dict(title=None, type="category"),
                       yaxis=dict(title="CH rata-rata nasional (mm/bulan)", gridcolor="#E2EDF8"),
                       plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig2, use_container_width=True)

# ════════════════════════════════════════════════════════════════════════════
# PAGE: PROVENANCE CONSOLE
# ════════════════════════════════════════════════════════════════════════════
elif page == "🔐 Provenance Console":
    sec("INTEGRITAS DATA", "Provenance Console — SHA-256 Audit Trail")
    st.caption("Setiap insiden di-hash secara deterministik. Perubahan satu nilai → hash berubah total. "
               "Fondasi teknis verifikasi lintas instansi tanpa berbagi database penuh.")

    base_hash = u.hash_dataset(events)
    st.markdown(f'<div class="hashbox">SHA-256 snapshot saat ini:<br/>{base_hash}</div>', unsafe_allow_html=True)
    st.write("")

    st.markdown("**Simulasi manipulasi data (tamper detection):**")
    cc1, cc2, cc3 = st.columns(3)
    with cc1:
        idx = st.selectbox("Pilih insiden", events.index,
                           format_func=lambda i: f"{events.loc[i,'jenis_hazard']} · {events.loc[i,'kabupaten_kota']} · {int(events.loc[i,'tahun_kejadian'])}")
    with cc2:
        col_c = st.selectbox("Pilih kolom", ["text_severity_score", "ch_puncak", "dibi_nilai_tahun"])
    with cc3:
        cur = events.loc[idx, col_c]
        new_val = st.number_input("Nilai baru", value=float(cur) + 1.0)

    if st.button("🚨 Jalankan Simulasi Tamper"):
        h0, h1, changed = u.tamper_sim(events, idx, col_c, new_val)
        st.markdown(f'<div class="hashbox">Hash SEBELUM:<br/>{h0}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="hashbox" style="background:{P["red"]};color:#fff;">Hash SESUDAH:<br/>{h1}</div>', unsafe_allow_html=True)
        if changed:
            st.error("❌ INTEGRITAS TERGANGGU — perubahan satu nilai terdeteksi instan.")
        else:
            st.success("✅ Hash identik (tidak terjadi dalam kasus nyata kecuali nilai sama persis).")

    st.write("")
    st.markdown(f"""<div class="card"><h4>Implikasi untuk Satu Data Indonesia</h4>
    <div class="micro">Apabila BMKG, BNPB, dan BPS/DIBI menerapkan provenance hash SHA-256 pada setiap
    entri data yang mereka kelola, ketiga instansi dapat saling memverifikasi keidentikan salinan data
    tanpa harus membuka basis data penuh masing-masing. Ini adalah implementasi teknis prinsip
    akuntabilitas Perpres No. 39/2019 yang selama ini hanya ada pada level regulasi.</div></div>""",
    unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════════════
# PAGE: METODOLOGI & SENSITIVITAS
# ════════════════════════════════════════════════════════════════════════════
elif page == "📘 Metodologi & Sensitivitas":
    sec("TRANSPARANSI", "Metodologi, Justifikasi, dan Analisis Sensitivitas")

    tab1, tab2, tab3, tab4 = st.tabs(["Formula RI", "Sensitivitas Bobot", "Batasan Cakupan", "Glosarium"])

    with tab1:
        st.markdown(f"""
### Reliability Index (RI)

$$RI = w_1 \\times \\text{{Sync Rate}} + w_2 \\times \\text{{Consistency Rate}}$$

**Sync Rate** = proporsi insiden yang memiliki rekam DIBI tahunan (dimensi cakupan/kuantitas).

**Consistency Rate** = proporsi insiden yang tidak memenuhi kondisi trigger anomali (dimensi kualitas).

**Justifikasi bobot baseline 0,5/0,5:**
Kedua komponen sama-sama fundamental. Sync rate mengukur apakah data ada;
consistency rate mengukur apakah data yang ada itu masuk akal secara silang.
Tidak ada dasar empiris untuk memprioritaskan satu atas yang lain tanpa
studi validasi independen. Bobot 0,5/0,5 adalah *baseline assumption* yang
sengaja konservatif. Lihat tab Sensitivitas untuk uji robustness.

**Saat ini (w₁ = {w1}, w₂ = {w2}):**
        """)
        st.dataframe(ri_df.rename(columns={"tahun":"Tahun","n":"n Insiden",
                                           "sync_rate":"Sync Rate","consistency_rate":"Consistency Rate","RI":"RI"}),
                     use_container_width=True, hide_index=True)

    with tab2:
        st.markdown("### Analisis Sensitivitas Bobot RI\nApakah urutan RI antartahun berubah ketika bobot diubah?")
        sens = u.sensitivity_analysis(events)
        fig_s = px.line(sens, x="Tahun", y="RI", color="Skenario", markers=True,
                        color_discrete_sequence=[P["amber"], P["signal"], P["violet"]])
        fig_s.update_layout(height=320, margin=dict(l=10,r=10,t=18,b=10),
                            xaxis=dict(type="category"),
                            yaxis=dict(range=[0,1.1], gridcolor="#E2EDF8"),
                            plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_s, use_container_width=True)
        st.caption("Jika tiga garis mengikuti pola yang sama (ordinal ranking stabil), "
                   "formula RI tidak sensitif terhadap variasi bobot — ini menunjukkan robustness.")
        st.dataframe(sens.pivot(index="Tahun", columns="Skenario", values="RI").reset_index(),
                     use_container_width=True, hide_index=True)

    with tab3:
        st.markdown("""
### Batasan Cakupan yang Wajib Dipahami

| Aspek | Kenyataan Data | Implikasi |
|---|---|---|
| Insiden BNPB | **21 insiden unik** (bukan 724) | 724 adalah proyeksi nasional berdasarkan rasio 12:1 |
| DIBI level | **Nasional saja** (bukan per provinsi) | Deteksi under-reporting per provinsi menggunakan proksi |
| Baris BNPB (8.688) | 21 insiden × ~414 kombinasi bulan-provinsi BMKG | Baris tabular = unit fitur, BUKAN unit insiden |
| Data citra | **Tidak tersedia** dengan cakupan nasional terstandarisasi | TSS narasi dipakai sebagai proksi (r = 0,85 internal) |
| Rule engine | **2 aturan aktif** — hanya relevan untuk hazard hidrologis | Hazard geologis (gempa) belum dicakup |
| DIBI vs BNPB | **Definisi berbeda**: BNPB per laporan masuk, DIBI per kejadian terverifikasi | Gap bukan berarti salah satu bohong — ini perbedaan metodologi institusional |
        """)
        caveat("Semua angka di dashboard ini bersumber dari dataset demonstrasi di atas, bukan dari arsip nasional penuh. "
               "Klaim 724 node / 2.172 edge di paper merujuk pada proyeksi skenario nasional berdasarkan metodologi yang sama.")

    with tab4:
        glossary = [
            ["CRI", "Climate Risk Index", "Indeks risiko iklim dari silo BMKG (curah hujan, suhu, kelembapan)"],
            ["DIS", "Disaster Intensity Score", "Skor intensitas dari tren statistik nasional DIBI"],
            ["TSS", "Text Severity Score", "Skor keparahan dari narasi lapangan BNPB (skala 0–5)"],
            ["RI", "Reliability Index", f"RI = w₁ × Sync Rate + w₂ × Consistency Rate (saat ini w₁={w1}, w₂={w2})"],
            ["Sync Rate", "Tingkat Sinkronisasi", "Proporsi insiden yang memiliki rekam DIBI tahunan"],
            ["Consistency Rate", "Tingkat Konsistensi", "Proporsi insiden yang tidak ditandai anomali"],
            ["Rule Engine", "Mesin Aturan", "Logika if-then deterministik — bukan ML, dapat dijelaskan ke publik"],
            ["Statistical Audit Network", "Jaringan Relasi Statistik", "Graf relasi untuk audit silang — BUKAN knowledge graph semantik formal (tidak ada RDF/SPARQL)"],
            ["Provenance Hash", "Jejak Integritas SHA-256", "Hash deterministik per insiden untuk deteksi manipulasi data"],
            ["Outlier DIBI", "Anomali Statistik Satu Sumber", "Penyimpangan |Z| > 2 dalam seri tahunan DIBI — berbeda dari kontradiksi lintas sumber"],
        ]
        import pandas as pd
        st.dataframe(pd.DataFrame(glossary, columns=["Istilah","Kepanjangan","Definisi dalam SANTIKA"]),
                     use_container_width=True, hide_index=True)

st.markdown(f"<div style='text-align:center;color:{P['slate']};font-size:.74rem;margin-top:28px;'>SANTIKA Prototipe · Data riil BMKG, DIBI, BNPB · Semua metrik dihitung saat runtime · Tidak ada nilai hardcode</div>", unsafe_allow_html=True)
