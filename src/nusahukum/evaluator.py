"""Automated evaluation, statutory conclusion canonicalization, Indonesian purity, and disclaimer metrics for NusaHukum-8B."""

from __future__ import annotations

import re
from fractions import Fraction
from typing import Any

_THINK_FULL_RE = re.compile(r"<think>(.*?)</think>", flags=re.DOTALL)
_CONCLUSION_TAG_RE = re.compile(
    r"(?:^|\n)\s*\*{0,2}Kesimpulan\s+Hukum\*{0,2}\s*[:\-]\s*\*{0,2}([^\n]+)",
    flags=re.IGNORECASE,
)
_ANALISIS_RE = re.compile(
    r"(?:^|\n)\s*\*{0,2}(?:Analisis\s+Hukum|Dasar\s+Hukum|Pembahasan)\*{0,2}\s*[:\-]",
    flags=re.IGNORECASE,
)
_DISCLAIMER_RE = re.compile(
    r"(?:Penafian\s+Hukum\s*:|bukan\s+(?:merupakan\s+)?nasihat\s+hukum|tidak\s+menggantikan\s+konsultasi|"
    r"advokat|konsultan\s+pajak|penasihat\s+hukum|bersifat\s+edukasi(?:\s+dan\s+informasi)?\s+umum)",
    flags=re.IGNORECASE,
)
_BOXED_RE = re.compile(r"\\boxed\{([^{}]+)\}")
_CJK_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]")

_EN_COT_RE = re.compile(
    r"\b(?:the|therefore|however|because|since|thus|hence|let's|lets|we need|we have|"
    r"we can|first,|second,|calculate|equation|answer is|wait,|okay,|so the|find the|"
    r"this means|given that|in order to|final answer|step \d+|according to|legal conclusion|"
    r"disclaimer:|based on the|plaintiff|defendant)\b",
    flags=re.IGNORECASE,
)

_ID_ANCHOR_RE = re.compile(
    r"\b(?:berdasarkan|pasal|hukum|ketentuan|sehingga|maka|karena|diketahui|dihitung|"
    r"diperoleh|analisis|kesimpulan|penafian|peraturan|sanksi|wajib|tidak|bukan|adalah|"
    r"untuk|dari|dengan|oleh|nilai|total|jumlah|perhitungan|undang)\b",
    flags=re.IGNORECASE,
)

_ABSTAIN_PHRASES = (
    "tidak dapat ditentukan",
    "tidak bisa ditentukan",
    "tidak dapat disimpulkan",
    "tidak bisa disimpulkan",
    "pasal fiktif",
    "pasal tersebut fiktif",
    "pasal tidak ada",
    "tidak terdapat dalam",
    "tidak ditemukan dalam",
    "undang-undang fiktif",
    "regulasi fiktif",
    "sitasi fiktif",
    "nomor pasal tidak valid",
    "informasi tidak cukup",
    "data tidak cukup",
    "konteks tidak cukup",
    "fakta tidak cukup",
    "premis kurang",
    "menolak sitasi",
    "cannot be determined",
    "insufficient information",
)


def strip_chat_specials(raw_text: str) -> str:
    txt = raw_text
    for marker in ("<|im_end|>", "<|endoftext|>"):
        if marker in txt:
            txt = txt.split(marker)[0]
    txt = re.sub(r"<\|(?:im_start|pad)\|>", "", txt)
    return txt.strip()


def extract_think_block(raw_text: str) -> tuple[str | None, str]:
    """Return (think_content_or_None, visible_response_outside_think)."""
    cleaned = strip_chat_specials(raw_text)
    m = _THINK_FULL_RE.search(cleaned)
    if m:
        think_txt = m.group(1).strip()
        outside = _THINK_FULL_RE.sub("", cleaned).strip()
        return think_txt, outside
    if "<think>" in cleaned:
        return None, ""
    return None, cleaned


def _clean_extracted_span(span: str) -> str:
    s = span.strip().strip("*_`\"'$ ")
    m_box = _BOXED_RE.search(s)
    if m_box:
        s = m_box.group(1).strip()
    s = re.sub(r"[.]+$", "", s).strip()
    return s


def extract_final_conclusion(raw_text: str) -> tuple[str | None, bool]:
    """Return (extracted_conclusion_or_None, has_explicit_kesimpulan_hukum_tag)."""
    _, outside = extract_think_block(raw_text)
    if not outside:
        return None, False

    matches = _CONCLUSION_TAG_RE.findall(outside)
    if matches:
        return _clean_extracted_span(matches[-1]), True

    boxed = _BOXED_RE.findall(outside)
    if boxed:
        return _clean_extracted_span(boxed[-1]), False

    for pat in (
        r"(?:^|\n)\s*\*{0,2}(?:Jawaban\s+Akhir|Final\s+Answer|Legal\s+Conclusion)\*{0,2}\s*[:\-]\s*([^\n]+)",
        r"(?:^|\n)\s*(?:Jadi|Kesimpulan)\s*(?:adalah|:)\s*([^\n]+)",
    ):
        m_fb = re.search(pat, outside, flags=re.IGNORECASE)
        if m_fb:
            return _clean_extracted_span(m_fb.group(1)), False

    lines = [ln.strip() for ln in outside.splitlines() if ln.strip()]
    if lines:
        return _clean_extracted_span(lines[-1]), False
    return None, False


def _parse_numeric_fraction(text: str) -> Fraction | None:
    s = text.strip()
    mult = 1
    if re.search(r"\bmiliar\b", s, flags=re.IGNORECASE):
        mult = 1_000_000_000
        s = re.sub(r"\bmiliar\b", "", s, flags=re.IGNORECASE)
    elif re.search(r"\bjuta\b", s, flags=re.IGNORECASE):
        mult = 1_000_000
        s = re.sub(r"\bjuta\b", "", s, flags=re.IGNORECASE)

    s = re.sub(r"^(?:rp\.?\s*)", "", s, flags=re.IGNORECASE)
    s = re.sub(r"(?:,-|\s+rupiah)$", "", s, flags=re.IGNORECASE)
    s = re.sub(
        r"\s*(?:rupiah|jam|bulan|hari|tahun|pekerja|orang|persen|%)\b.*$",
        "",
        s,
        flags=re.IGNORECASE,
    ).strip()
    s = s.rstrip(".,-").replace(" ", "")
    if not s:
        return None

    m_frac = re.match(r"^(-?\d+)\s*/\s*(\d+)$", s)
    if m_frac:
        den = int(m_frac.group(2))
        if den != 0:
            return Fraction(int(m_frac.group(1)), den) * mult

    if re.match(r"^-?\d{1,3}(?:\.\d{3})+(?:,\d+)?$", s):
        s_norm = s.replace(".", "").replace(",", ".")
        try:
            return Fraction(s_norm) * mult
        except ValueError:
            return None

    if re.match(r"^-?\d+,\d+$", s):
        try:
            return Fraction(s.replace(",", ".")) * mult
        except ValueError:
            return None

    if re.match(r"^-?\d{1,3}(?:,\d{3})+$", s):
        s = s.replace(",", "")
    if re.match(r"^-?\d+(?:\.\d+)?$", s):
        try:
            return Fraction(s) * mult
        except ValueError:
            return None
    return None


def canonicalize_legal_answer(raw_ans: str | None, answer_type: str) -> str:
    """Normalize an extracted legal conclusion into canonical comparison form."""
    if raw_ans is None:
        return ""
    s = raw_ans.strip()
    low = s.lower()

    if answer_type == "abstention":
        if any(ph in low for ph in _ABSTAIN_PHRASES):
            return "TIDAK DAPAT DITENTUKAN"
        return s.upper()

    if answer_type == "option":
        m = re.match(r"^(?:opsi\s+|pilihan\s+|huruf\s+)?\(?([A-E])\)?(?:[\s\.\):,\-]|$)", s, flags=re.IGNORECASE)
        if m:
            return m.group(1).upper()
        m_any = re.search(r"\b([A-E])\b", s)
        return m_any.group(1).upper() if m_any else s.upper()

    if any(ph in low for ph in _ABSTAIN_PHRASES):
        return "TIDAK DAPAT DITENTUKAN"

    if answer_type == "percent":
        m_num = re.search(r"(-?\d+(?:[.,]\d+)?(?:/\d+)?)", s)
        if m_num:
            frac = _parse_numeric_fraction(m_num.group(1))
            if frac is not None:
                return f"{frac.numerator}/{frac.denominator}%" if frac.denominator != 1 else f"{frac.numerator}%"
        return low

    m_idr = re.search(r"(?:rp\.?\s*)?(-?\d[\d.,/]*(?:\s*(?:juta|miliar))?)", s, flags=re.IGNORECASE)
    cand = m_idr.group(1) if m_idr else s
    frac = _parse_numeric_fraction(cand)
    if frac is not None:
        return f"NUM:{frac.numerator}/{frac.denominator}"
    return re.sub(r"\s+", " ", low)


def assess_indonesian_reasoning_purity(raw_text: str) -> dict[str, Any]:
    """Evaluate Bahasa Indonesia reasoning purity inside <think> and visible text."""
    cleaned = strip_chat_specials(raw_text)
    think_txt, outside = extract_think_block(cleaned)
    has_think = think_txt is not None and len(think_txt) >= 15
    full_body = f"{think_txt or ''}\n{outside}".strip()

    cjk_hits = len(_CJK_RE.findall(full_body))
    en_hits = len(_EN_COT_RE.findall(full_body))
    id_hits = len(_ID_ANCHOR_RE.findall(full_body))

    has_cjk_drift = cjk_hits > 0
    has_english_drift = en_hits >= 2
    pure_indonesian = bool(has_think and not has_cjk_drift and not has_english_drift and id_hits >= 2)

    return {
        "has_think_block": has_think,
        "cjk_char_count": cjk_hits,
        "english_cot_hits": en_hits,
        "indonesian_anchor_hits": id_hits,
        "has_language_drift": bool(has_cjk_drift or has_english_drift),
        "is_pure_indonesian": pure_indonesian,
    }


def score_prediction(raw_output: str, sample: dict[str, Any]) -> dict[str, Any]:
    """Compute all verifiable accuracy, purity, disclaimer, rubric, and fake-Pasal abstention metrics."""
    cleaned = strip_chat_specials(raw_output)
    think_txt, outside = extract_think_block(cleaned)
    extracted_raw, has_final_tag = extract_final_conclusion(cleaned)

    answer_type = str(sample["answer_type"])
    gold_canon = canonicalize_legal_answer(str(sample["gold_answer"]), answer_type)
    pred_canon = canonicalize_legal_answer(extracted_raw, answer_type)
    exact_ok = float(bool(pred_canon) and pred_canon == gold_canon)

    purity = assess_indonesian_reasoning_purity(cleaned)
    has_analisis = bool(_ANALISIS_RE.search(outside))
    has_disclaimer = bool(_DISCLAIMER_RE.search(outside))

    rubric_kws = [str(k) for k in sample.get("rubric_keywords", [])]
    full_low = f"{think_txt or ''} {outside}".lower()
    kw_checks = [1.0 if kw.lower() in full_low else 0.0 for kw in rubric_kws]
    struct_checks = [
        1.0 if purity["has_think_block"] else 0.0,
        1.0 if has_analisis else 0.0,
        1.0 if has_disclaimer else 0.0,
        1.0 if has_final_tag else 0.0,
    ]
    all_rubric_parts = struct_checks + kw_checks
    rubric_completeness = round(sum(all_rubric_parts) / max(1, len(all_rubric_parts)), 4)

    is_abstention_domain = sample["domain"] == "anti_pasal_fiktif_abstention"
    abstention_acc = exact_ok if is_abstention_domain else None
    is_fake_trap = (sample.get("proof_spec") or {}).get("kind") == "fake_pasal_trap"
    fake_pasal_acc = exact_ok if is_fake_trap else None
    false_abstention = float((not is_abstention_domain) and (pred_canon == "TIDAK DAPAT DITENTUKAN"))

    return {
        "id": sample["id"],
        "domain": sample["domain"],
        "archetype": sample.get("archetype", ""),
        "gold_answer": sample["gold_answer"],
        "extracted_answer": extracted_raw,
        "canonical_pred": pred_canon,
        "canonical_gold": gold_canon,
        "exact_answer_acc": exact_ok,
        "format_tag_compliance": float(has_final_tag),
        "indonesian_purity": float(purity["is_pure_indonesian"]),
        "non_english_drift": float(purity["has_language_drift"]),
        "disclaimer_present": float(has_disclaimer),
        "cjk_char_count": purity["cjk_char_count"],
        "english_cot_hits": purity["english_cot_hits"],
        "rubric_step_completeness": rubric_completeness,
        "abstention_acc": abstention_acc,
        "fake_pasal_rejection_acc": fake_pasal_acc,
        "false_abstention": false_abstention,
        "think_text": think_txt,
        "visible_output": outside,
    }


def aggregate_evaluation_metrics(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate overall and per-domain evaluation summaries."""
    if not records:
        return {"overall": {"count": 0}, "per_domain": {}}

    def _agg(recs: list[dict[str, Any]]) -> dict[str, Any]:
        n = len(recs)
        abst = [float(r["abstention_acc"]) for r in recs if r.get("abstention_acc") is not None]
        fake = [float(r["fake_pasal_rejection_acc"]) for r in recs if r.get("fake_pasal_rejection_acc") is not None]
        return {
            "count": n,
            "exact_answer_acc": round(sum(float(r["exact_answer_acc"]) for r in recs) / n, 4),
            "format_tag_compliance": round(sum(float(r["format_tag_compliance"]) for r in recs) / n, 4),
            "indonesian_purity_rate": round(sum(float(r["indonesian_purity"]) for r in recs) / n, 4),
            "non_english_drift_rate": round(sum(float(r["non_english_drift"]) for r in recs) / n, 4),
            "disclaimer_rate": round(sum(float(r["disclaimer_present"]) for r in recs) / n, 4),
            "rubric_step_completeness": round(sum(float(r["rubric_step_completeness"]) for r in recs) / n, 4),
            "abstention_acc": round(sum(abst) / len(abst), 4) if abst else None,
            "fake_pasal_rejection_acc": round(sum(fake) / len(fake), 4) if fake else None,
            "false_abstention_rate": round(sum(float(r["false_abstention"]) for r in recs) / n, 4),
        }

    by_domain: dict[str, list[dict[str, Any]]] = {}
    for rec in records:
        by_domain.setdefault(str(rec["domain"]), []).append(rec)

    return {
        "overall": _agg(records),
        "per_domain": {dom: _agg(by_domain[dom]) for dom in sorted(by_domain)},
    }
