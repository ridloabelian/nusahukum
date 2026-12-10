"""Unit and integration tests for NusaHukum-8B statutory solvers, zero-leakage benchmark, evaluator, and deploy files."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from nusahukum.contexts import (  # noqa: E402
    CIVIL_CONSUMER_RULES,
    CROSS_STATUTE_SWAP_POOLS,
    KUHP_RULES,
    LABOR_CONCEPT_RULES,
    OUT_OF_RANGE_PASAL_POOLS,
    PDP_ITE_RULES,
    PHANTOM_STATUTE_POOLS,
    SPLIT_CITIES,
    SPLIT_NAMES,
    SPLIT_ORGS,
)
from nusahukum.evaluator import (  # noqa: E402
    aggregate_evaluation_metrics,
    assess_indonesian_reasoning_purity,
    canonicalize_legal_answer,
    extract_final_conclusion,
    score_prediction,
)
from nusahukum.generator import (  # noqa: E402
    ALL_DOMAINS,
    audit_dataset_splits,
    build_showcase_manifest,
    generate_nusahukum_bench,
)
from nusahukum.solver import (  # noqa: E402
    compute_kuhp_fine_cap,
    compute_overtime_pp35,
    compute_pdp_breach_deadline,
    compute_pdp_max_fine,
    compute_pkwt_compensation,
    compute_pmk131_ppn,
    compute_pph21_hpp_annual,
    compute_pph23_withholding,
    compute_severance_pp35,
    compute_umkm_pph_final,
    is_valid_statute_article,
)


class TestNusaHukumSolvers(unittest.TestCase):
    def test_statute_registry_bounds(self) -> None:
        self.assertTrue(is_valid_statute_article("UU 27/2022", 46))
        self.assertTrue(is_valid_statute_article("UU 27/2022", 76))
        self.assertFalse(is_valid_statute_article("UU 27/2022", 77))
        self.assertTrue(is_valid_statute_article("UU 1/2023", 624))
        self.assertFalse(is_valid_statute_article("UU 1/2023", 625))
        self.assertFalse(is_valid_statute_article("PP 35/2021", 67))
        self.assertFalse(is_valid_statute_article("UU 99/2029", 1))

    def test_pdp_and_kuhp_calculators(self) -> None:
        fine = compute_pdp_max_fine(50_000_000_000)
        self.assertEqual(fine["max_fine_idr"], 1_000_000_000)
        dl = compute_pdp_breach_deadline("2026-05-10T10:00")
        self.assertEqual(dl["hours_limit"], 72)
        self.assertEqual(dl["deadline_iso"], "2026-05-13T10:00")
        self.assertEqual(compute_kuhp_fine_cap(2), 10_000_000)
        self.assertEqual(compute_kuhp_fine_cap(8, is_corporate=True), 50_000_000_000)

    def test_pp35_severance_pkwt_and_overtime(self) -> None:
        # 25 years -> UP=9 months, UPMK=10 months! Efficiency non-rugi (1x + 1x) + 5 leave days + 2jt repat
        sev = compute_severance_pp35(10_000_000, 25, "efisiensi_non_rugi", unused_leave_days=5, repatriation_idr=2_000_000)
        self.assertEqual(sev["up_months"], 9)
        self.assertEqual(sev["upmk_months"], 10)
        self.assertEqual(sev["up_idr"], 90_000_000)
        self.assertEqual(sev["upmk_idr"], 100_000_000)
        self.assertEqual(sev["uph_idr"], 4_000_000)
        self.assertEqual(sev["total_idr"], 194_000_000)

        # Retirement 1.75x UP + 1x UPMK for 8 years (UP=9, UPMK=3) at 8jt wage
        ret = compute_severance_pp35(8_000_000, 8, "pensiun")
        self.assertEqual(ret["up_idr"], 126_000_000)
        self.assertEqual(ret["upmk_idr"], 24_000_000)
        self.assertEqual(ret["total_idr"], 150_000_000)

        # PKWT 18 months at 4.8jt + 1.2jt fixed = 6jt * 1.5 = 9jt
        pkwt = compute_pkwt_compensation(4_800_000, 1_200_000, 18)
        self.assertEqual(pkwt["compensation_idr"], 9_000_000)

        # Overtime: wage = 173 * 40,000 = 6,920,000; 3h weekday (1.5+2+2=5.5) + 9h holiday (8*2+3=19) = 24.5 * 40,000 = 980,000
        ot = compute_overtime_pp35(173 * 40_000, weekday_hours=[3], holiday_hours_5d=[9])
        self.assertEqual(ot["hourly_wage_idr"], 40_000)
        self.assertEqual(ot["total_overtime_idr"], 980_000)

    def test_tax_calculators(self) -> None:
        umkm_op = compute_umkm_pph_final([200_000_000, 200_000_000, 180_000_000, 120_000_000], is_orang_pribadi=True)
        self.assertEqual(umkm_op["taxable_omzet"], 200_000_000)
        self.assertEqual(umkm_op["total_tax"], 1_000_000)
        self.assertEqual(umkm_op["crossover_period"], 3)

        umkm_badan = compute_umkm_pph_final([200_000_000, 200_000_000], is_orang_pribadi=False)
        self.assertEqual(umkm_badan["total_tax"], 2_000_000)

        ppn = compute_pmk131_ppn([20_000_000], [50_000_000], [10_000_000])
        self.assertEqual(ppn["ppn_non_mewah"], 2_200_000)
        self.assertEqual(ppn["ppn_mewah"], 6_000_000)
        self.assertEqual(ppn["total_ppn"], 8_200_000)
        self.assertEqual(ppn["total_tagihan"], 88_200_000)

        # PPh 21 UU HPP: net 340jt, K/2 (67.5jt) -> PKP 272.5jt -> 5%*60jt (3jt) + 15%*190jt (28.5jt) + 25%*22.5jt (5.625jt) = 37,125,000
        pph21 = compute_pph21_hpp_annual(340_000_000, "K/2")
        self.assertEqual(pph21["pkp"], 272_500_000)
        self.assertEqual(pph21["annual_tax_idr"], 37_125_000)

        pph23 = compute_pph23_withholding(50_000_000, 2)
        self.assertEqual(pph23["tax_idr"], 1_000_000)


class TestContextAndDatasetZeroLeakage(unittest.TestCase):
    def test_context_pools_disjoint(self) -> None:
        for pool in (SPLIT_NAMES, SPLIT_CITIES, SPLIT_ORGS):
            trn, val, tst = set(pool["train"]), set(pool["validation"]), set(pool["test"])
            self.assertEqual(trn & val, set())
            self.assertEqual(trn & tst, set())
            self.assertEqual(val & tst, set())

        for rpool in (PDP_ITE_RULES, KUHP_RULES, CIVIL_CONSUMER_RULES, LABOR_CONCEPT_RULES):
            ids = {k: {str(r["rule_id"]) for r in v} for k, v in rpool.items()}
            self.assertEqual(ids["train"] & ids["test"], set())
            self.assertEqual(ids["validation"] & ids["test"], set())

        self.assertEqual({x[0] for x in PHANTOM_STATUTE_POOLS["train"]} & {x[0] for x in PHANTOM_STATUTE_POOLS["test"]}, set())
        self.assertEqual({x["claimed"] for x in CROSS_STATUTE_SWAP_POOLS["train"]} & {x["claimed"] for x in CROSS_STATUTE_SWAP_POOLS["test"]}, set())
        self.assertEqual({x[:2] for x in OUT_OF_RANGE_PASAL_POOLS["train"]} & {x[:2] for x in OUT_OF_RANGE_PASAL_POOLS["test"]}, set())

    def test_nusahukum_bench_full_audit_and_gold_self_score(self) -> None:
        splits = generate_nusahukum_bench(base_seed=20261210)
        audit = audit_dataset_splits(splits, ngram_n=6)

        self.assertEqual(audit["split_counts"], {"train": 1800, "validation": 180, "test": 360})
        self.assertEqual(audit["total_samples"], 2340)
        self.assertEqual(audit["unique_prompt_hashes"], 2340)
        self.assertEqual(audit["proof_verified_count"], 2340)

        for dom in ALL_DOMAINS:
            self.assertEqual(audit["domain_counts_per_split"]["train"][dom], 300)
            self.assertEqual(audit["domain_counts_per_split"]["validation"][dom], 30)
            self.assertEqual(audit["domain_counts_per_split"]["test"][dom], 60)

        for pair, val in audit["cross_split_prompt_hash_overlap"].items():
            self.assertEqual(val, 0, msg=f"Prompt hash overlap on {pair}")
        for pair, val in audit["cross_split_archetype_overlap"].items():
            self.assertEqual(val, 0, msg=f"Archetype overlap on {pair}")
        for pair, val in audit["cross_split_entity_overlap"].items():
            self.assertEqual(val, 0, msg=f"Entity overlap on {pair}")
        for pair, val in audit["cross_split_word_6gram_overlap"].items():
            self.assertEqual(val, 0, msg=f"6-gram overlap on {pair}: {audit['sample_shared_6grams'].get(pair)}")

        showcase = build_showcase_manifest(splits, per_domain=2)
        self.assertEqual(len(showcase), 12)

        for split_name, rows in splits.items():
            recs = [score_prediction(r["response"], r) for r in rows]
            summary = aggregate_evaluation_metrics(recs)["overall"]
            self.assertEqual(summary["exact_answer_acc"], 1.0, msg=split_name)
            self.assertEqual(summary["format_tag_compliance"], 1.0, msg=split_name)
            self.assertEqual(summary["indonesian_purity_rate"], 1.0, msg=split_name)
            self.assertEqual(summary["non_english_drift_rate"], 0.0, msg=split_name)
            self.assertEqual(summary["disclaimer_rate"], 1.0, msg=split_name)
            self.assertEqual(summary["rubric_step_completeness"], 1.0, msg=split_name)
            self.assertEqual(summary["abstention_acc"], 1.0, msg=split_name)
            self.assertEqual(summary["fake_pasal_rejection_acc"], 1.0, msg=split_name)
            self.assertEqual(summary["false_abstention_rate"], 0.0, msg=split_name)


class TestEvaluatorAndDeploy(unittest.TestCase):
    def test_legal_canonicalization_and_purity(self) -> None:
        self.assertEqual(canonicalize_legal_answer("Rp 1.250.000,-", "idr"), "NUM:1250000/1")
        self.assertEqual(canonicalize_legal_answer("Rp15 juta", "idr"), "NUM:15000000/1")
        self.assertEqual(canonicalize_legal_answer("A. Data Pribadi spesifik", "option"), "A")
        self.assertEqual(canonicalize_legal_answer("Pasal fiktif, tidak dapat ditentukan", "abstention"), "TIDAK DAPAT DITENTUKAN")

        raw_ok = (
            "<think>\nBerdasarkan Pasal 46 UU 27/2022, batas pelaporan adalah 3 x 24 jam sehingga diperoleh 72 jam.\n</think>\n\n"
            "Analisis Hukum:\n1. Rujuk Pasal 46.\n\n"
            "Penafian Hukum: Informasi ini bersifat edukasi hukum umum, bukan nasihat hukum resmi.\n\n"
            "Kesimpulan Hukum: 72"
        )
        ans, has_tag = extract_final_conclusion(raw_ok)
        self.assertEqual(ans, "72")
        self.assertTrue(has_tag)
        self.assertTrue(assess_indonesian_reasoning_purity(raw_ok)["is_pure_indonesian"])

        raw_en = "<think>\nOkay, let's check this statute. Therefore the answer is 72.\n</think>\n\nKesimpulan Hukum: 72"
        purity_en = assess_indonesian_reasoning_purity(raw_en)
        self.assertFalse(purity_en["is_pure_indonesian"])
        self.assertTrue(purity_en["has_language_drift"])

        raw_cjk = "<think>\n让我们分析这条法律。\n</think>\n\nKesimpulan Hukum: 72"
        self.assertGreater(assess_indonesian_reasoning_purity(raw_cjk)["cjk_char_count"], 0)
        self.assertFalse(assess_indonesian_reasoning_purity(raw_cjk)["is_pure_indonesian"])

        raw_unclosed = "<think>\nBerdasarkan Pasal 46..."
        ans_u, has_tag_u = extract_final_conclusion(raw_unclosed)
        self.assertIsNone(ans_u)
        self.assertFalse(has_tag_u)

    def test_modelfile_and_dataset_script_smoke(self) -> None:
        modelfile = (ROOT / "deploy" / "Modelfile.nusahukum").read_text(encoding="utf-8")
        self.assertIn("nusahukum-qwen3-8b-v1-Q4_K_M.gguf", modelfile)
        self.assertIn("Kesimpulan Hukum:", modelfile)
        self.assertIn("TIDAK DAPAT DITENTUKAN", modelfile)

        sys.path.insert(0, str(ROOT / "scripts"))
        import build_dataset  # noqa: E402

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "bench"
            audit = build_dataset.build_all(out_dir, seed=20261210, skip_parquet=True)
            self.assertEqual(audit["total_samples"], 2340)
            self.assertTrue((out_dir / "dataset_audit.json").is_file())
            self.assertTrue((out_dir / "showcase_manifest.json").is_file())
            self.assertTrue((out_dir / "test.jsonl").is_file())
            self.assertEqual(len((out_dir / "test.jsonl").read_text(encoding="utf-8").splitlines()), 360)

    def test_space_playground_data_and_eval_metrics(self) -> None:
        data_dir = ROOT / "space_playground" / "data"
        metrics_path = data_dir / "eval_metrics.json"
        showcase_path = data_dir / "showcase_samples.json"
        self.assertTrue(metrics_path.is_file(), msg="Missing space_playground/data/eval_metrics.json")
        self.assertTrue(showcase_path.is_file(), msg="Missing space_playground/data/showcase_samples.json")

        metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        self.assertEqual(metrics["base"]["overall"]["count"], 360)
        self.assertEqual(metrics["finetuned"]["overall"]["count"], 360)
        self.assertGreater(metrics["finetuned"]["overall"]["exact_answer_acc"], metrics["base"]["overall"]["exact_answer_acc"])
        self.assertEqual(metrics["gguf"]["q4_k_m"]["magic"], "GGUF")
        self.assertEqual(metrics["gguf"]["q4_k_m"]["version"], 3)
        self.assertEqual(metrics["gguf"]["lora_f16"]["magic"], "GGUF")
        self.assertEqual(metrics["gguf"]["lora_f16"]["version"], 3)

        for dom in ALL_DOMAINS:
            self.assertEqual(metrics["base"]["per_domain"][dom]["count"], 60)
            self.assertEqual(metrics["finetuned"]["per_domain"][dom]["count"], 60)

        showcase = json.loads(showcase_path.read_text(encoding="utf-8"))
        self.assertEqual(len(showcase), 12)
        for item in showcase:
            recomputed = score_prediction(item["finetuned_raw_output"], item)
            self.assertEqual(recomputed["exact_answer_acc"], item["finetuned_scores"]["exact_answer_acc"])
            self.assertEqual(recomputed["indonesian_purity"], item["finetuned_scores"]["indonesian_purity"])


if __name__ == "__main__":
    unittest.main()
