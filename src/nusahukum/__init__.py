"""NusaHukum-8B v1.0: Indonesian Legal, Statutory Calculation & Anti-Hallucination Reasoning Toolkit."""

__version__ = "1.0.0"

from .evaluator import (
    aggregate_evaluation_metrics,
    assess_indonesian_reasoning_purity,
    canonicalize_legal_answer,
    extract_final_conclusion,
    score_prediction,
)
from .generator import (
    ALL_DOMAINS,
    SYSTEM_PROMPT,
    audit_dataset_splits,
    build_showcase_manifest,
    generate_nusahukum_bench,
)
from .solver import (
    STATUTE_REGISTRY,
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
    format_idr,
    is_valid_statute_article,
    verify_sample_proof,
)

__all__ = [
    "__version__",
    "ALL_DOMAINS",
    "STATUTE_REGISTRY",
    "SYSTEM_PROMPT",
    "aggregate_evaluation_metrics",
    "assess_indonesian_reasoning_purity",
    "audit_dataset_splits",
    "build_showcase_manifest",
    "canonicalize_legal_answer",
    "compute_kuhp_fine_cap",
    "compute_overtime_pp35",
    "compute_pdp_breach_deadline",
    "compute_pdp_max_fine",
    "compute_pkwt_compensation",
    "compute_pmk131_ppn",
    "compute_pph21_hpp_annual",
    "compute_pph23_withholding",
    "compute_severance_pp35",
    "compute_umkm_pph_final",
    "extract_final_conclusion",
    "format_idr",
    "generate_nusahukum_bench",
    "is_valid_statute_article",
    "score_prediction",
    "verify_sample_proof",
]
