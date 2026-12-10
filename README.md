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
| **Exact Legal Conclusion Acc** | `37.50%` | **`68.61%`** | **`+31.11 pp`** |
| **Fake-Pasal & Abstention Acc (`n = 60`)** | `76.67%` | **`88.33%`** | **`+11.66 pp`** |
| **Fake-Pasal Citation Rejection (`n = 45`)** | `71.11%` | **`97.78%`** | **`+26.67 pp`** |
| **False Abstention Rate (`n = 300`)** | `7.22%` | **`0.00%`** | **`-7.22 pp`** |
| **Bahasa Indonesia `<think>` Purity** | `0.00%` | **`99.72%`** | **`+99.72 pp`** |
| **Non-English / CJK Drift Rate** | `62.50%` | **`0.00%`** | **`-62.50 pp`** |
| **Legal Disclaimer Rate** | `35.28%` | **`99.72%`** | **`+64.44 pp`** |
| **Format Tag (`Kesimpulan Hukum:`)** | `46.67%` | **`99.72%`** | **`+53.05 pp`** |
| **Rubric Step Completeness** | `48.96%` | **`88.90%`** | **`+39.94 pp`** |

### Akurasi Per Domain (`n = 60` Unseen per Domain)

| Domain Hukum Indonesia | Untuned `Qwen/Qwen3-8B` | `NusaHukum-8B v1.0` | Bahasa ID `<think>` | Disclaimer |
|---|---:|---:|---:|---:|
| `uu_pdp_siber` (UU 27/2022 & UU 1/2024 ITE) | `43.33%` | **`96.67%`** | `100.00%` | `100.00%` |
| `anti_pasal_fiktif_abstention` (Tolak Pasal Fiktif & Abstain) | `76.67%` | **`88.33%`** | `100.00%` | `100.00%` |
| `perdata_kontrak_konsumen` (KUHPerdata & UUPK 8/1999) | `65.00%` | **`80.00%`** | `100.00%` | `100.00%` |
| `kuhp_nasional_2026` (UU 1/2023 KUHP Nasional 2026) | `21.67%` | **`66.67%`** | `98.33%` | `98.33%` |
| `perpajakan_regulasi` (PP 55/2022, PMK 131/2024, UU HPP) | `5.00%` | **`53.33%`** | `100.00%` | `100.00%` |
| `ketenagakerjaan_pesangon` (UU 6/2023 & PP 35/2021) | `13.33%` | **`26.67%`** | `100.00%` | `100.00%` |

---

## Clean-Room Verifiable Benchmark (`ridloabelian/nusahukum-bench`)

- **Total Sampel Terverifikasi Solver & Registri Pasal:** `2,340` (`train = 1,800`, `validation = 180`, `test = 360`; `6` domain seimbang)
- **Zero Cross-Split Leakage:** `0` overlap *prompt hash*, `0` overlap *archetype*, `0` overlap *entity*, dan `0` overlap *word 6-gram* antar `train`, `validation`, dan `test`.

## Artefak & Checksum SHA-256 (`llama.cpp b13097`)

- **HF Dataset:** [`ridloabelian/nusahukum-bench`](https://huggingface.co/datasets/ridloabelian/nusahukum-bench) (`test_sha256`: `88d53b71bb5c0eb7426ef6eda8bb9eaba43113d450b8ada06d26dbb56567a567`)
- **HF LoRA:** [`ridloabelian/nusahukum-qwen3-8b-lora`](https://huggingface.co/ridloabelian/nusahukum-qwen3-8b-lora)
  - `adapter_model.safetensors` (`349,243,752` B): `66ba5c9d492a7aa5755bef4d0de2ad7bd13cfac108adfb963d9388fbf3130aa7`
  - `adapter_config.json` (`1,192` B): `b181564b94c1fd7b7dbae6bf6a3f387bdcf35a85ee38583d153e8d936a9f89c3`
  - `tokenizer.json` (`11,422,916` B): `fd9dcae7842989dbf9a4e401ef7e4780c8baae5e17174c6e345ef52f50f1422a`
  - `eval_metrics.json` (`8,212` B): `5306324f7cd6579b3edcdc3f264743b610312d1c41b69895ee2cdb4683858328`
  - `showcase_samples.json` (`148,067` B): `bb33ba678172e1289356764786924a67de14077ede4aa44611660003259a1ba0`
- **HF GGUF:** [`ridloabelian/nusahukum-qwen3-8b-gguf`](https://huggingface.co/ridloabelian/nusahukum-qwen3-8b-gguf)
  - `nusahukum-qwen3-8b-v1-Q4_K_M.gguf` (`5,027,783,680` B, `GGUF` v3): `3ab6b35151304cb26a19a3172502b26d0a04f2d84c2f8c0c41f99f6b49e64c4f`
  - `nusahukum-qwen3-8b-v1-lora-f16.gguf` (`174,623,264` B, `GGUF` v3): `be2abe606191a00466cf118f51edde2ade0d6dc1d10ddbaae5b24dbaa70a5aa4`
  - `Modelfile` (`2,110` B): `c59446495f530ea503ef2a4bf98ccabff8d20afc60d2f53ae9ce0594bfc43431`
  - `gguf_smoke_test.txt` (`742` B, `llama-completion` output `Kesimpulan Hukum: Rp2.000.000.000`): `b33d89fe8f66da62c729f18e6979fb32a9d3e87d6dcd9258659ee19a249d8836`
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
