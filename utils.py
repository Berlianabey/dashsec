"""
utils.py — SANTIKA Statistical Audit Engine
=============================================
Semua logika komputasi, TERPISAH dari Streamlit.
Setiap angka yang muncul di dashboard berasal dari fungsi di sini.

PENTING — kejujuran data:
- Dataset demonstrasi: 21 insiden unik BNPB (bukan 724)
- 8.688 baris = 21 insiden × ~414 kombinasi bulan-provinsi BMKG (join klimatologi)
- DIBI: 19 baris tahunan nasional, BUKAN per provinsi
- 724 node adalah proyeksi skala nasional (rasio 12:1 × arsip BNPB penuh)
"""

from __future__ import annotations
import hashlib, json
from dataclasses import dataclass, field
import networkx as nx
import numpy as np
import pandas as pd

# ── Konstanta domain ────────────────────────────────────────────────────────
HAZARD_DIBI_COL = {
    "BANJIR": "Banjir",
    "GEMPA": "Gempabumi",
    "TSUNAMI": "Tsunami",
    "LONGSOR": "Longsor",
    "GUNUNG_API": "Erupsi gunung api",
    "KEKERINGAN": "Kekeringan",
    "KEBAKARAN_HUTAN": "Kebakaran hutan dan lahan",
}
HAZARD_LABEL = {
    "BANJIR": "Banjir", "GEMPA": "Gempa Bumi", "TSUNAMI": "Tsunami",
    "LONGSOR": "Longsor", "GUNUNG_API": "Gunung Api",
    "KEKERINGAN": "Kekeringan", "KEBAKARAN_HUTAN": "Kebakaran Hutan",
}
HAZARD_ICON = {
    "BANJIR": "🌊", "GEMPA": "🌐", "TSUNAMI": "🌀", "LONGSOR": "⛰️",
    "GUNUNG_API": "🌋", "KEKERINGAN": "☀️", "KEBAKARAN_HUTAN": "🔥",
}
HYDRO_HAZARDS = {"BANJIR", "LONGSOR"}

FLAG_SINKRON  = "SINKRON"
FLAG_NA       = "DATA_TIDAK_TERSEDIA"
FLAG_ANOMALI  = "ANOMALI"

FLAG_LABEL = {
    FLAG_SINKRON: "Sinkron", FLAG_NA: "Data Tidak Tersedia", FLAG_ANOMALI: "Anomali",
}
FLAG_COLOR = {
    FLAG_SINKRON: "#0A9A60", FLAG_NA: "#D08000", FLAG_ANOMALI: "#D93050",
}

# ── Data loading ─────────────────────────────────────────────────────────────
@dataclass
class SantikaData:
    bmkg: pd.DataFrame
    dibi: pd.DataFrame
    bnpb: pd.DataFrame
    events: pd.DataFrame = field(default=None)

def load_raw(bmkg_path: str, dibi_path: str, bnpb_path: str) -> SantikaData:
    bmkg = pd.read_csv(bmkg_path)
    bmkg.columns = [c.strip().lstrip("\ufeff") for c in bmkg.columns]
    dibi = pd.read_excel(dibi_path)
    dibi = dibi.loc[:, ~dibi.columns.str.startswith("Unnamed")]
    bnpb = pd.read_csv(bnpb_path)
    bnpb.columns = [c.strip().lstrip("\ufeff") for c in bnpb.columns]
    data = SantikaData(bmkg=bmkg, dibi=dibi, bnpb=bnpb)
    data.events = bnpb.drop_duplicates("bencana_id").reset_index(drop=True)
    return data

# ── Curah hujan puncak per insiden ───────────────────────────────────────────
def peak_rainfall(bnpb_full: pd.DataFrame) -> pd.Series:
    return bnpb_full.groupby("bencana_id")["curah_hujan_mm"].max()

# ── Nilai DIBI aktual per insiden (tahun + kategori) ─────────────────────────
def dibi_value_per_event(events: pd.DataFrame, dibi: pd.DataFrame) -> pd.Series:
    """Ambil nilai DIBI nasional untuk kombinasi (tahun, hazard) tiap insiden."""
    vals = {}
    for _, row in events.iterrows():
        col = HAZARD_DIBI_COL.get(row["jenis_hazard"])
        if col is None:
            vals[row["bencana_id"]] = np.nan; continue
        yr_row = dibi[dibi["tahun"] == row["tahun_kejadian"]]
        if len(yr_row) == 0 or col not in yr_row.columns:
            vals[row["bencana_id"]] = np.nan; continue
        v = yr_row[col].values[0]
        vals[row["bencana_id"]] = float(v) if pd.notna(v) else np.nan
    return pd.Series(vals)

# ── Ambang DIBI (persentil historis per hazard) ──────────────────────────────
def dibi_thresholds(dibi: pd.DataFrame, pct: float) -> dict:
    return {
        hz: float(dibi[col].dropna().quantile(pct))
        for hz, col in HAZARD_DIBI_COL.items()
        if col in dibi.columns
    }

# ── Rule Engine ──────────────────────────────────────────────────────────────
def run_audit(
    data: SantikaData,
    rain_threshold: float = 300.0,
    dibi_pct: float = 0.25,
) -> pd.DataFrame:
    """
    Terapkan rule engine dua aturan pada insiden:

    Aturan 1 (under-reporting hidrometeorologi):
      Hazard BANJIR/LONGSOR AND CH puncak > rain_threshold
      AND TSS <= 2 AND nilai DIBI tahun itu <= persentil dibi_pct historis
      → ANOMALI

    Aturan 2 (silent karhutla):
      CH puncak < 50 mm AND TSS = 0 → ANOMALI

    Semua lain: SINKRON (atau DATA_TIDAK_TERSEDIA jika tidak ada nilai DIBI)

    Justifikasi bobot ambang:
    - rain_threshold 300 mm: umumnya dianggap curah hujan ekstrem dalam
      konteks banjir Indonesia (BMKG kategori lebat-sangat lebat ≥ 150mm/hari;
      puncak bulanan 300mm ≈ 10mm/hari rata-rata = konsisten dengan kondisi
      banjir persisten).
    - dibi_pct 0,25: persentil ke-25 historis dipilih sebagai ambang 'pencatatan
      rendah' — artinya 75% tahun lain mencatat lebih tinggi dari ini untuk
      hazard yang sama. Ini konservatif (bukan median) untuk menghindari
      false positive berlebih.
    """
    ev = data.events.copy()
    thresholds = dibi_thresholds(data.dibi, dibi_pct)
    ev["ch_puncak"] = ev["bencana_id"].map(peak_rainfall(data.bnpb))
    ev["dibi_nilai_tahun"] = dibi_value_per_event(ev, data.dibi)
    ev["ambang_dibi"] = ev["jenis_hazard"].map(thresholds)

    def _flag(row):
        # Rule 2: silent karhutla
        if row["jenis_hazard"] == "KEBAKARAN_HUTAN":
            ch = row.get("ch_puncak", np.nan)
            if pd.notna(ch) and ch < 50 and row.get("text_severity_score", 1) == 0:
                return FLAG_ANOMALI
        # DATA_TIDAK_TERSEDIA
        if pd.isna(row["dibi_nilai_tahun"]):
            return FLAG_NA
        # Rule 1: under-reporting hidrometeorologi
        if row["jenis_hazard"] in HYDRO_HAZARDS:
            ch = row.get("ch_puncak", 0)
            tss = row.get("text_severity_score", 3)
            dibi_val = row["dibi_nilai_tahun"]
            ambang = row["ambang_dibi"]
            if (pd.notna(ch) and ch > rain_threshold
                    and tss <= 2
                    and pd.notna(dibi_val) and pd.notna(ambang)
                    and dibi_val <= ambang):
                return FLAG_ANOMALI
        return FLAG_SINKRON

    ev["audit_flag"] = ev.apply(_flag, axis=1)
    return ev

# ── Reliability Index dengan sensitivity analysis ────────────────────────────
def reliability_index(
    events: pd.DataFrame,
    w_sync: float = 0.5,
    w_consistency: float = 0.5,
    by: str = "tahun_kejadian",
) -> pd.DataFrame:
    """
    RI = w_sync × Sync Rate + w_consistency × Consistency Rate

    Justifikasi bobot 0,5/0,5 (baseline):
    Sync rate mengukur ketersediaan rekam DIBI (dimensi cakupan/kuantitas).
    Consistency rate mengukur ketiadaan anomali (dimensi kualitas/konten).
    Keduanya sama-sama fundamental — tidak ada dasar empiris untuk
    memprioritaskan satu atas yang lain tanpa studi validasi lebih lanjut.
    Sensitivity analysis (w=0.3/0.7 dan 0.7/0.3) tersedia di halaman
    Metodologi untuk menunjukkan robustness terhadap variasi bobot.
    """
    rows = []
    for yr, g in events.groupby(by):
        n = len(g)
        sync_rate = (g["audit_flag"] != FLAG_NA).sum() / n if n else np.nan
        consist_rate = (g["audit_flag"] == FLAG_SINKRON).sum() / n if n else np.nan
        ri = w_sync * sync_rate + w_consistency * consist_rate
        rows.append({
            "tahun": yr, "n": n,
            "sync_rate": round(sync_rate, 4),
            "consistency_rate": round(consist_rate, 4),
            "RI": round(ri, 4),
        })
    return pd.DataFrame(rows).sort_values("tahun").reset_index(drop=True)

def overall_ri(events: pd.DataFrame, w_sync=0.5, w_consistency=0.5) -> float:
    n = len(events)
    if n == 0: return float("nan")
    sr = (events["audit_flag"] != FLAG_NA).sum() / n
    cr = (events["audit_flag"] == FLAG_SINKRON).sum() / n
    return round(w_sync * sr + w_consistency * cr, 4)

def sensitivity_analysis(events: pd.DataFrame) -> pd.DataFrame:
    """Hitung RI untuk tiga skenario bobot — uji robustness formula."""
    scenarios = [(0.3, 0.7, "Bobot Konsistensi (0,3/0,7)"),
                 (0.5, 0.5, "Baseline Seimbang (0,5/0,5)"),
                 (0.7, 0.3, "Bobot Sinkronisasi (0,7/0,3)")]
    rows = []
    for ws, wc, label in scenarios:
        ri_df = reliability_index(events, ws, wc)
        for _, r in ri_df.iterrows():
            rows.append({"Skenario": label, "Tahun": r["tahun"], "RI": r["RI"]})
    return pd.DataFrame(rows)

# ── Z-score DIBI per hazard ───────────────────────────────────────────────────
TREND_COLS = {
    "Banjir": "BANJIR", "Kebakaran hutan dan lahan": "KEBAKARAN_HUTAN",
    "Longsor": "LONGSOR", "Gempabumi": "GEMPA",
    "Erupsi gunung api": "GUNUNG_API", "Kekeringan": "KEKERINGAN",
    "Tsunami": "TSUNAMI",
}

def dibi_zscore(dibi: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Z-score tahunan per kategori hazard dari silo DIBI."""
    out = {}
    for col, hz in TREND_COLS.items():
        if col not in dibi.columns: continue
        s = dibi[["tahun", col]].dropna().rename(columns={col: "nilai"}).copy()
        if len(s) < 3: continue
        mu, sigma = s["nilai"].mean(), s["nilai"].std()
        s["z"] = 0.0 if sigma == 0 else (s["nilai"] - mu) / sigma
        s["outlier"] = s["z"].abs() > 2
        s["mu"] = mu
        s["sigma"] = sigma
        out[col] = s.reset_index(drop=True)
    return out

# ── Statistical Audit Network ─────────────────────────────────────────────────
NODE_COLORS = {
    "event_normal": "#2060D0", "event_anomali": "#D93050",
    "provinsi": "#3FB6E8", "kabupaten": "#A9DEF2",
    "hazard": "#0D1B3E", "tahun": "#7B5CF0",
}
NODE_SIZES = {
    "event_normal": 14, "event_anomali": 18,
    "provinsi": 11, "kabupaten": 8,
    "hazard": 13, "tahun": 11,
}
NODE_KIND_LABEL = {
    "event_normal": "Insiden (Sinkron)", "event_anomali": "Insiden (Anomali)",
    "provinsi": "Provinsi", "kabupaten": "Kabupaten/Kota",
    "hazard": "Jenis Hazard", "tahun": "Tahun",
}

def build_audit_network(events: pd.DataFrame) -> nx.Graph:
    """
    Bangun Statistical Audit Network dari insiden aktual.
    1 node EVENT  = 1 bencana_id unik (bukan 1 baris tabel).
    1 node ATRIBUT = 1 nilai unik (provinsi / kabupaten / hazard / tahun).
    Edge merepresentasikan relasi audit: terjadi_di, bertipe, pada_tahun.
    Total node = f(n_insiden, n_atribut_unik) — jujur dari data.
    """
    G = nx.Graph()
    for _, row in events.iterrows():
        eid = f"EVT::{row['bencana_id'][:10]}"
        kind = "event_anomali" if row.get("audit_flag") == FLAG_ANOMALI else "event_normal"
        G.add_node(eid, kind=kind, label=f"{HAZARD_LABEL.get(row['jenis_hazard'], row['jenis_hazard'])} {int(row['tahun_kejadian'])}", flag=row.get("audit_flag", FLAG_SINKRON))
        prov = f"PROV::{row['provinsi_bnpb']}"
        G.add_node(prov, kind="provinsi", label=row["provinsi_bnpb"])
        G.add_edge(eid, prov, rel="terjadi_di")
        kab = f"KAB::{row['kabupaten_kota']}"
        G.add_node(kab, kind="kabupaten", label=row["kabupaten_kota"])
        G.add_edge(eid, kab, rel="terjadi_di_kab")
        hz = f"HAZ::{row['jenis_hazard']}"
        G.add_node(hz, kind="hazard", label=HAZARD_LABEL.get(row["jenis_hazard"], row["jenis_hazard"]))
        G.add_edge(eid, hz, rel="bertipe")
        yr = f"YR::{int(row['tahun_kejadian'])}"
        G.add_node(yr, kind="tahun", label=str(int(row["tahun_kejadian"])))
        G.add_edge(eid, yr, rel="pada_tahun")
    return G

def network_layout(G: nx.Graph, seed: int = 42) -> dict:
    k = 1.2 / max(len(G.nodes), 1) ** 0.5
    return nx.spring_layout(G, seed=seed, k=k)

# ── Provenance (SHA-256) ─────────────────────────────────────────────────────
def _row_canonical(row: pd.Series) -> str:
    d = {k: (None if pd.isna(v) else (v.item() if hasattr(v, "item") else v))
         for k, v in row.items()}
    return json.dumps(d, sort_keys=True, default=str)

def hash_row(row: pd.Series) -> str:
    return hashlib.sha256(_row_canonical(row).encode()).hexdigest()

def hash_dataset(df: pd.DataFrame) -> str:
    combined = "".join(hash_row(r) for _, r in df.iterrows())
    return hashlib.sha256(combined.encode()).hexdigest()

def tamper_sim(events: pd.DataFrame, idx: int, col: str, new_val):
    h0 = hash_dataset(events)
    t = events.copy()
    t.at[idx, col] = new_val
    h1 = hash_dataset(t)
    return h0, h1, h0 != h1

# ── BMKG national trend ──────────────────────────────────────────────────────
def bmkg_national_trend(bmkg: pd.DataFrame) -> pd.DataFrame:
    g = bmkg.groupby("tahun")["curah_hujan_mm"].mean().reset_index()
    g.columns = ["tahun", "curah_hujan_rerata"]
    return g

def bmkg_province_ranking(bmkg: pd.DataFrame) -> pd.DataFrame:
    g = bmkg.groupby("provinsi").agg(
        curah_hujan_rerata=("curah_hujan_mm", "mean"),
        suhu_rerata=("suhu_rata_c", "mean"),
    ).reset_index().sort_values("curah_hujan_rerata", ascending=False)
    return g
