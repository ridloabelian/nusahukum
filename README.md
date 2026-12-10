# NusaHukum-8B v1.0 (`ridloabelian/nusahukum-qwen3-8b-lora`)

[![Dataset](https://img.shields.io/badge/HF%20Dataset-ridloabelian%2Fnusahukum--bench-blue)](https://huggingface.co/datasets/ridloabelian/nusahukum-bench)
[![Model LoRA](https://img.shields.io/badge/HF%20LoRA-ridloabelian%2Fnusahukum--qwen3--8b--lora-green)](https://huggingface.co/ridloabelian/nusahukum-qwen3-8b-lora)
[![Model GGUF](https://img.shields.io/badge/HF%20GGUF-ridloabelian%2Fnusahukum--qwen3--8b--gguf-teal)](https://huggingface.co/ridloabelian/nusahukum-qwen3-8b-gguf)
[![Space](https://img.shields.io/badge/HF%20Space-nusahukum--playground-orange)](https://huggingface.co/spaces/ridloabelian/nusahukum-playground)
[![License](https://img.shields.io/badge/License-Apache--2.0-lightgrey)](./LICENSE)

**NusaHukum-8B v1.0** adalah model penalaran hukum Indonesia berdaulat di atas **`Qwen/Qwen3-8B` (`Apache-2.0`)** dengan fokus pada:

1. **`uu_pdp_siber`** — UU No. 27 Tahun 2022 (UU PDP: data spesifik/umum Pasal 4, hak subjek data Pasal 5–12, persetujuan anak Pasal 25, DPIA/DPO Pasal 34/53, notifikasi insiden `3 x 24 jam` = `72 jam` Pasal 46, transfer lintas batas Pasal 56, dan denda administratif maksimal `2%` Pasal 57) serta UU No. 1 Tahun 2024 (ITE: pelindungan anak PSE Pasal 16A–16B, delik aduan Pasal 27A/45(5), pemerasan elektronik Pasal 27B, hoaks kerusuhan Pasal 28(3)).
2. **`kuhp_nasional_2026`** — UU No. 1 Tahun 2023 (KUHP Nasional efektif `2 Januari 2026` Pasal 624): asas *lex mitior* transisi (Pasal 3), korporasi sebagai subjek pidana (Pasal 45–50, 118, 120–121), kategori denda I–VIII (Pasal 79), pidana pengawasan (Pasal 75), pidana kerja sosial `8–240 jam` (Pasal 85), pidana mati percobaan `10 tahun` (Pasal 100), dan *delik aduan* (Pasal 25, 220, 411–412, 476/481).
3. **`ketenagakerjaan_pesangon`** — UU Cipta Kerja (UU 6/2023) & PP No. 35 Tahun 2021: perhitungan eksak Uang Pesangon (UP), UPMK (termasuk `>= 24 tahun` = `10` bulan), UPH cuti & ongkos pulang (Pasal 40–57), kompensasi PKWT `(masa_kerja/12) x (upah pokok + tunjangan tetap)` (Pasal 15–16), serta upah lembur `1/173` (Pasal 31–32).
4. **`perpajakan_regulasi`** — PP No. 55 Tahun 2022 (PPh Final UMKM `0,5%`, batas bebas pajak WP Orang Pribadi `Rp500.000.000` vs WP Badan), PMK No. 131 Tahun 2024 (PPN DPP Nilai Lain `11/12` = efektif `11%` non-mewah vs `12%` barang mewah PPnBM vs `0%` kebutuhan pokok), tarif progresif Pasal 17 UU HPP (`UU 7/2021`), dan PPh Pasal 23 (`2%`).
5. **`perdata_kontrak_konsumen`** — KUHPerdata (syarat sah perjanjian Pasal 1320 *dapat dibatalkan* vs *batal demi hukum*, *pacta sunt servanda* Pasal 1338, wanprestasi Pasal 1243 vs PMH Pasal 1365, *overmacht* Pasal 1244–1245) serta UU No. 8 Tahun 1999 (UUPK: klausula baku eksonerasi batal demi hukum Pasal 18, label wajib berbahasa Indonesia Pasal 8, ganti rugi `7 hari` Pasal 19, pembuktian terbalik Pasal 28).
6. **`anti_pasal_fiktif_abstention`** — Penolakan pasal fiktif di luar batas legislasi resmi, undang-undang fiktif, rujukan silang keliru antar kitab, dan konteks faktual tidak cukup dengan output standar `Kesimpulan Hukum: TIDAK DAPAT DITENTUKAN`.

---

## Clean-Room Verifiable Benchmark (`ridloabelian/nusahukum-bench`)

- **Total Sampel Terverifikasi Solver & Registri Pasal:** `2,340` (`train = 1,800`, `validation = 180`, `test = 360`; `6` domain seimbang)
- **Zero Cross-Split Leakage:** `0` overlap *prompt hash*, `0` overlap *archetype*, `0` overlap *entity*, dan `0` overlap *word 6-gram* antar `train`, `validation`, dan `test`.

## Quickstart Lokal (Ollama 1-Click)

```bash
ollama run hf.co/ridloabelian/nusahukum-qwen3-8b-gguf:Q4_K_M
```

Atau buat model lokal memakai [`deploy/Modelfile.nusahukum`](./deploy/Modelfile.nusahukum):

```bash
huggingface-cli download ridloabelian/nusahukum-qwen3-8b-gguf nusahukum-qwen3-8b-v1-Q4_K_M.gguf --local-dir ./deploy
ollama create nusahukum-8b -f deploy/Modelfile.nusahukum
ollama run nusahukum-8b
```

## Pengujian Lokal

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -B -m unittest discover -s tests -v
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -B scripts/build_dataset.py --audit-only
```
