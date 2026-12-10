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

## Evaluasi Benchmark Unseen (`n = 360` | NVIDIA L4 Native `bf16` LoRA `r=32, alpha=64`)

| Metrik Utama (`n = 360` Unseen, `60 × 6` Domain) | Untuned `Qwen/Qwen3-8B` | `NusaHukum-8B v1.0` | Selisih |
|---|---:|---:|---:|
| **Exact Legal Conclusion Acc** | `23.33%` | **`67.50%`** | **`+44.17 pp`** |
| **Fake-Pasal & Abstention Acc (`n = 60`)** | `45.00%` | **`83.33%`** | **`+38.33 pp`** |
| **Fake-Pasal Citation Rejection (`n = 45`)** | `26.67%` | **`86.67%`** | **`+60.00 pp`** |
| **False Abstention Rate (`n = 300`)** | `2.50%` | **`0.00%`** | **`-2.50 pp`** |
| **Bahasa Indonesia `<think>` Purity** | `0.00%` | **`99.72%`** | **`+99.72 pp`** |
| **Non-English / CJK Drift Rate** | `41.94%` | **`0.28%`** | **`-41.66 pp`** |
| **Legal Disclaimer Rate** | `11.39%` | **`99.72%`** | **`+88.33 pp`** |
| **Format Tag (`Kesimpulan Hukum:`)** | `26.11%` | **`99.44%`** | **`+73.33 pp`** |
| **Rubric Step Completeness** | `29.63%` | **`88.58%`** | **`+58.95 pp`** |

### Akurasi Per Domain (`n = 60` Unseen per Domain)

| Domain Hukum Indonesia | Untuned `Qwen/Qwen3-8B` | `NusaHukum-8B v1.0` | Bahasa ID `<think>` | Disclaimer |
|---|---:|---:|---:|---:|
| `uu_pdp_siber` (UU 27/2022 & UU 1/2024 ITE) | `18.33%` | **`100.00%`** | `100.00%` | `100.00%` |
| `perdata_kontrak_konsumen` (KUHPerdata & UUPK 8/1999) | `63.33%` | **`83.33%`** | `100.00%` | `100.00%` |
| `anti_pasal_fiktif_abstention` (Tolak Pasal Fiktif & Abstain) | `45.00%` | **`83.33%`** | `100.00%` | `100.00%` |
| `kuhp_nasional_2026` (UU 1/2023 KUHP Nasional 2026) | `13.33%` | **`76.67%`** | `100.00%` | `100.00%` |
| `perpajakan_regulasi` (PP 55/2022, PMK 131/2024, UU HPP) | `0.00%` | **`53.33%`** | `98.33%` | `100.00%` |
| `ketenagakerjaan_pesangon` (UU 6/2023 & PP 35/2021) | `0.00%` | **`8.33%`** | `100.00%` | `98.33%` |

---

## Clean-Room Verifiable Benchmark (`ridloabelian/nusahukum-bench`)

- **Total Sampel Terverifikasi Solver & Registri Pasal:** `2,340` (`train = 1,800`, `validation = 180`, `test = 360`; `6` domain seimbang)
- **Zero Cross-Split Leakage:** `0` overlap *prompt hash*, `0` overlap *archetype*, `0` overlap *entity*, dan `0` overlap *word 6-gram* antar `train`, `validation`, dan `test`.

## Artefak & Checksum SHA-256 (`llama.cpp b13097`)

- **HF Dataset:** [`ridloabelian/nusahukum-bench`](https://huggingface.co/datasets/ridloabelian/nusahukum-bench) (`test_sha256`: `af1e547655ff1489086add8f60f6d2f46365c3d5edbe47f237d8513dfc559526`)
- **HF LoRA:** [`ridloabelian/nusahukum-qwen3-8b-lora`](https://huggingface.co/ridloabelian/nusahukum-qwen3-8b-lora)
  - `adapter_model.safetensors` (`349,243,752` B): `e99a9a1728d67bae6336df8a11543afa7a6ad62a32df9b5f47ce1bc585d53357`
  - `tokenizer.json` (`11,422,916` B): `fd9dcae7842989dbf9a4e401ef7e4780c8baae5e17174c6e345ef52f50f1422a`
  - `eval_metrics.json` (`8,196` B): `ac92993fc9a4e259ea8b4ecb0c16013d259c9b9abd0a0610091e1c1aafa65669`
- **HF GGUF:** [`ridloabelian/nusahukum-qwen3-8b-gguf`](https://huggingface.co/ridloabelian/nusahukum-qwen3-8b-gguf)
  - `nusahukum-qwen3-8b-v1-Q4_K_M.gguf` (`5,027,783,680` B, `GGUF` v3): `4b9d35d4d7549c85ef732afd38fe179992d55826edef9b6e6b39e76c9e164d7b`
  - `nusahukum-qwen3-8b-v1-lora-f16.gguf` (`174,623,264` B, `GGUF` v3): `b3e2b44cdb9836dbf86a6f03ab84fb4e60476ed8b7de88bccf2ef6d7967b432e`
  - `Modelfile` (`2,110` B): `c59446495f530ea503ef2a4bf98ccabff8d20afc60d2f53ae9ce0594bfc43431`
  - `gguf_smoke_test.txt` (`728` B, `llama-completion` output `Kesimpulan Hukum: Rp2.000.000.000`): `7b98f1ed2360eb1f92fa8e1bf16207de5c3b0a2ecbbf0bb8b1a3cecfe9e7b203`
- **HF Interactive Playground:** [`spaces/ridloabelian/nusahukum-playground`](https://huggingface.co/spaces/ridloabelian/nusahukum-playground)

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
