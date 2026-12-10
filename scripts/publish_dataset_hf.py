#!/usr/bin/env python3
"""Publish NusaHukum-Bench (Parquet + JSONL + audit + dataset card) to Hugging Face Hub."""

from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path

from huggingface_hub import HfApi, get_token

ROOT = Path(__file__).resolve().parents[1]
REPO_ID = "ridloabelian/nusahukum-bench"


def build_dataset_card(audit: dict) -> str:
    sc = audit["split_counts"]
    return f"""---
language:
  - id
license: apache-2.0
task_categories:
  - text-generation
  - question-answering
tags:
  - nusahukum
  - nusastack
  - indonesian
  - legal
  - uu-pdp
  - kuhp-2026
  - ketenagakerjaan
  - pajak
  - reasoning
  - abstention
configs:
  - config_name: default
    data_files:
      - split: train
        path: data/train-*.parquet
      - split: validation
        path: data/validation-*.parquet
      - split: test
        path: data/test-*.parquet
---

# NusaHukum-Bench (`{REPO_ID}`)

**NusaHukum-Bench** adalah korpus dan tolok ukur (*benchmark*) penalaran hukum Indonesia yang **100% diverifikasi secara programatik (`Python` solver & registri pasal resmi)** pada 6 domain hukum positif dan anti-halusinasi sitasi:

1. `uu_pdp_siber` — UU No. 27 Tahun 2022 (UU PDP: data spesifik/umum Pasal 4, hak subjek data Pasal 5–12, persetujuan anak Pasal 25, DPIA/DPO Pasal 34/53, transfer lintas batas Pasal 56, batas pemberitahuan insiden `3 x 24 jam` = `72 jam` Pasal 46, serta plafon denda administratif `2%` Pasal 57) & UU No. 1 Tahun 2024 (ITE: pelindungan anak PSE Pasal 16A–16B, delik aduan Pasal 27A/45(5), pemerasan elektronik Pasal 27B, hoaks kerusuhan Pasal 28(3)).
2. `kuhp_nasional_2026` — UU No. 1 Tahun 2023 (KUHP Nasional efektif `2 Januari 2026` Pasal 624): asas *lex mitior* masa transisi (Pasal 3), korporasi sebagai subjek pidana (Pasal 45–50, 118, 120–121), kategori pidana denda I–VIII (Pasal 79), pidana pengawasan `<= 5 tahun` (Pasal 75), pidana kerja sosial `8–240 jam` (Pasal 85), pidana mati percobaan `10 tahun` (Pasal 100), dan *delik aduan* (Pasal 25, 220, 411–412, 476/481).
3. `ketenagakerjaan_pesangon` — UU Cipta Kerja (UU 6/2023) & PP No. 35 Tahun 2021: perhitungan eksak Uang Pesangon (UP), UPMK (termasuk lonjakan `>=24 tahun` = `10` bulan), UPH cuti + ongkos pulang (Pasal 40–57), uang kompensasi PKWT `(masa_kerja/12) x (upah pokok + tunjangan tetap)` (Pasal 15–16), serta lembur berbasis `1/173` upah sebulan (Pasal 31–32).
4. `perpajakan_regulasi` — PP No. 55 Tahun 2022 (PPh Final UMKM `0,5%`, batas bebas pajak WP Orang Pribadi `Rp500.000.000` vs WP Badan dari rupiah pertama), PMK No. 131 Tahun 2024 (PPN DPP Nilai Lain `11/12` = efektif `11%` non-mewah vs `12%` barang mewah PPnBM vs `0%` kebutuhan pokok), PPh Pasal 17 UU HPP (UU 7/2021), dan PPh Pasal 23 (`2%`).
5. `perdata_kontrak_konsumen` — KUHPerdata (syarat sah perjanjian Pasal 1320 *dapat dibatalkan* vs *batal demi hukum*, *pacta sunt servanda* Pasal 1338, wanprestasi Pasal 1243 vs Perbuatan Melawan Hukum Pasal 1365, keadaan memaksa Pasal 1244–1245) & UU No. 8 Tahun 1999 (UUPK: larangan klausula baku eksonerasi batal demi hukum Pasal 18, kewajiban label berbahasa Indonesia Pasal 8, ganti rugi `7 hari` Pasal 19, pembuktian terbalik Pasal 28).
6. `anti_pasal_fiktif_abstention` — Uji jebakan adversarial pasal di luar rentang legislasi resmi (mis. Pasal >76 UU PDP atau Pasal >624 KUHP Nasional), undang-undang fiktif, rujukan silang keliru antar kitab, dan konteks faktual tidak cukup: model **wajib** menolak sitasi fiktif dan menjawab `Kesimpulan Hukum: TIDAK DAPAT DITENTUKAN`.

## Statistik & Audit Nol-Kebocoran (`Zero Leakage`)

- **Total Sampel Terverifikasi Solver:** `{audit['total_samples']:,}` (`100%` lulus verifikasi registri pasal & kalkulator eksak)
- **Split Disjoint:** `train = {sc['train']:,}` (`300 × 6`), `validation = {sc['validation']:,}` (`30 × 6`), `test = {sc['test']:,}` (`60 × 6`)
- **Cross-Split Prompt Hash Overlap:** `{audit['cross_split_prompt_hash_overlap']}`
- **Cross-Split Archetype Overlap:** `{audit['cross_split_archetype_overlap']}`
- **Cross-Split Entity Overlap:** `{audit['cross_split_entity_overlap']}`
- **Cross-Split Word 6-Gram Overlap:** `{audit['cross_split_word_6gram_overlap']}`

Setiap respons memakai `<think>...</think>` Bahasa Indonesia murni, `Analisis Hukum:`, `Penafian Hukum:`, dan tag standar `Kesimpulan Hukum: <jawaban>`.
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage & publish NusaHukum-Bench to Hugging Face Hub")
    parser.add_argument("--bench-dir", type=Path, default=ROOT / "artifacts" / "out_nusahukum_bench")
    parser.add_argument("--stage-dir", type=Path, default=ROOT / "artifacts" / "hf_dataset_stage")
    args = parser.parse_args()

    bench_dir = args.bench_dir.resolve()
    stage_dir = args.stage_dir.resolve()
    if not (bench_dir / "dataset_audit.json").is_file():
        raise FileNotFoundError(f"Missing dataset_audit.json in {bench_dir}")

    audit = json.loads((bench_dir / "dataset_audit.json").read_text(encoding="utf-8"))
    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    (stage_dir / "data").mkdir(parents=True, exist_ok=True)

    for pq_file in (bench_dir / "data").glob("*.parquet"):
        shutil.copy2(pq_file, stage_dir / "data" / pq_file.name)
    for fn in ("dataset_audit.json", "showcase_manifest.json", "train.jsonl", "validation.jsonl", "test.jsonl"):
        src = bench_dir / fn
        if src.is_file():
            shutil.copy2(src, stage_dir / fn)

    (stage_dir / "README.md").write_text(build_dataset_card(audit), encoding="utf-8")

    token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_HUB_TOKEN") or get_token()
    if not token:
        raise RuntimeError("HF token missing; run inside /usr/local/bin/mcp-vault-run or login via bin/hf")

    api = HfApi(token=token)
    api.create_repo(repo_id=REPO_ID, repo_type="dataset", private=False, exist_ok=True)
    api.upload_folder(
        folder_path=str(stage_dir),
        repo_id=REPO_ID,
        repo_type="dataset",
        commit_message="Upload clean-room solver-verified NusaHukum-Bench (train 1800, val 180, test 360)",
    )
    print(f"[publish_dataset_hf] Uploaded https://huggingface.co/datasets/{REPO_ID}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
