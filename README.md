# 🛰️ SANTIKA — Statistical Audit Network Tri-Silo Indonesia

Dashboard audit data kebencanaan yang mendeteksi kontradiksi pelaporan antarinstansi:
**BMKG** (klimatologi) × **DIBI** (statistik nasional) × **BNPB** (narasi lapangan).

## ⚠️ Kejujuran Data (wajib dibaca)

| Klaim Paper | Kenyataan Dataset Demonstrasi | Penjelasan |
|---|---|---|
| 724 node | 21 insiden unik BNPB | 724 = proyeksi nasional (rasio 12:1) |
| 8.688 baris | 21 insiden × ~414 bulan-provinsi BMKG | Baris = unit fitur, bukan unit insiden |
| DIBI per provinsi | DIBI hanya tersedia nasional | Under-reporting per provinsi = proksi |

## Struktur file (flat, 9 file, siap upload ke GitHub)

```
app.py          → dashboard Streamlit 6 halaman
utils.py        → seluruh logika audit (terpisah dari Streamlit)
assets.py       → logo SANTIKA (base64, tanpa folder gambar)
BMKG.csv        → klimatologi bulanan 38 provinsi 2015–2024
DIBI.xlsx       → tren nasional per hazard 2008–2026
DATA_BNPB.csv   → narasi lapangan + fitur klimatologi (8.688 baris)
requirements.txt
README.md
.gitignore
```

## Deploy ke Streamlit Cloud

1. Upload semua file ke **root** repo GitHub (jangan dalam subfolder)
2. Buka [share.streamlit.io](https://share.streamlit.io) → New app
3. Main file path: `app.py`
4. Deploy — `requirements.txt` dibaca otomatis

## Jalankan lokal

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 6 halaman

| Halaman | Isi |
|---|---|
| 🟣 Beranda | National Contradiction Pulse — KPI real, RI per tahun, tiga silo sparkline |
| 🧩 Audit Findings | Rule engine interaktif, scatter, peta, tabel audit, detail anomali |
| 🕸️ Statistical Audit Network | Graf relasi audit (BUKAN KG semantik), 4 mode tampilan |
| 📈 Tren & Anomali DIBI | Z-score per hazard 2008–2026, tren CH nasional BMKG |
| 🔐 Provenance Console | SHA-256 audit trail + simulasi tamper detection |
| 📘 Metodologi & Sensitivitas | Formula RI, sensitivity analysis bobot, batasan data, glosarium |

## Novelty yang defensible

1. **Reliability Index** — metrik baru kualitas data multi-instansi (bukan KPI biasa)
2. **Rule engine transparan** — dapat dijelaskan ke DPRD/BPK tanpa keahlian ML
3. **SHA-256 provenance** — fondasi teknis SDI yang selama ini cuma regulasi
4. **Sensitivity analysis bobot** — membuktikan robustness formula RI
