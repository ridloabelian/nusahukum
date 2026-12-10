"""Programmatic Indonesian legal calculators, statute registry, and proof verifiers for NusaHukum-8B."""

from __future__ import annotations

from datetime import datetime, timedelta
from fractions import Fraction
from typing import Any

# Official statutory registry for anti-hallucination verification
STATUTE_REGISTRY: dict[str, dict[str, Any]] = {
    "UU 27/2022": {
        "title": "Undang-Undang Pelindungan Data Pribadi (UU PDP)",
        "max_pasal": 76,
        "effective_note": "Berlaku penuh setelah masa transisi 2 tahun (17 Oktober 2024)",
    },
    "UU 1/2023": {
        "title": "Kitab Undang-Undang Hukum Pidana (KUHP Nasional)",
        "max_pasal": 624,
        "effective_note": "Berlaku 3 tahun sejak diundangkan 2 Januari 2023 (2 Januari 2026, Pasal 624)",
    },
    "UU 6/2023": {
        "title": "Penetapan Perppu Nomor 2 Tahun 2022 tentang Cipta Kerja",
        "max_pasal": 186,
        "effective_note": "Mengubah sejumlah ketentuan ketenagakerjaan UU 13/2003",
    },
    "PP 35/2021": {
        "title": "PKWT, Alih Daya, Waktu Kerja dan Waktu Istirahat, dan PHK",
        "max_pasal": 66,
        "effective_note": "Peraturan pelaksana klaster ketenagakerjaan",
    },
    "PP 55/2022": {
        "title": "Penyesuaian Pengaturan di Bidang Pajak Penghasilan",
        "max_pasal": 71,
        "effective_note": "Mengatur PPh Final UMKM 0,5% dan batas omzet Rp500 juta WP OP",
    },
    "PMK 131/2024": {
        "title": "Perlakuan PPN atas Impor/Penyerahan BKP, JKP, dan BKP Tidak Berwujud",
        "max_pasal": 7,
        "effective_note": "Tarif efektif PPN 12% untuk barang mewah dan DPP Nilai Lain 11/12 (efektif 11%) non-mewah",
    },
    "UU 8/1999": {
        "title": "Undang-Undang Perlindungan Konsumen (UUPK)",
        "max_pasal": 65,
        "effective_note": "Mengatur hak konsumen, klausula baku (Pasal 18), dan tanggung jawab pelaku usaha",
    },
    "UU 1/2024": {
        "title": "Perubahan Kedua atas UU Nomor 11 Tahun 2008 tentang ITE",
        "max_pasal": 54,
        "effective_note": "Mengatur pelindungan anak PSE (Pasal 16A-16B), delik aduan Pasal 27A, dan Pasal 28",
    },
    "UU 7/2021": {
        "title": "Harmonisasi Peraturan Perpajakan (UU HPP)",
        "max_pasal": 19,
        "effective_note": "Memperbarui lapisan tarif progresif PPh OP Pasal 17 dan tarif PPN",
    },
    "KUHPerdata": {
        "title": "Kitab Undang-Undang Hukum Perdata (Burgerlijk Wetboek)",
        "max_pasal": 1993,
        "effective_note": "Mengatur syarat sah perjanjian (Pasal 1320), wanprestasi (1243), dan PMH (1365)",
    },
}

KUHP_FINE_CATEGORIES: dict[int, int] = {
    1: 1_000_000,
    2: 10_000_000,
    3: 50_000_000,
    4: 200_000_000,
    5: 500_000_000,
    6: 2_000_000_000,
    7: 5_000_000_000,
    8: 50_000_000_000,
}

PHK_MULTIPLIERS_PP35: dict[str, tuple[Fraction, Fraction, str]] = {
    "efisiensi_non_rugi": (Fraction(1, 1), Fraction(1, 1), "Pasal 43 ayat (2) PP 35/2021"),
    "efisiensi_rugi": (Fraction(1, 2), Fraction(1, 1), "Pasal 43 ayat (1) PP 35/2021"),
    "tutup_rugi": (Fraction(1, 2), Fraction(1, 1), "Pasal 44 ayat (1) PP 35/2021"),
    "tutup_bukan_rugi": (Fraction(1, 1), Fraction(1, 1), "Pasal 44 ayat (2) PP 35/2021"),
    "sp3_pelanggaran": (Fraction(1, 2), Fraction(1, 1), "Pasal 52 ayat (1) PP 35/2021"),
    "sakit_berkepanjangan": (Fraction(2, 1), Fraction(1, 1), "Pasal 55 PP 35/2021"),
    "pensiun": (Fraction(7, 4), Fraction(1, 1), "Pasal 56 PP 35/2021"),
    "meninggal_dunia": (Fraction(2, 1), Fraction(1, 1), "Pasal 57 PP 35/2021"),
}

PTKP_BASE_IDR: dict[str, int] = {
    "TK/0": 54_000_000,
    "TK/1": 58_500_000,
    "TK/2": 63_000_000,
    "TK/3": 67_500_000,
    "K/0": 58_500_000,
    "K/1": 63_000_000,
    "K/2": 67_500_000,
    "K/3": 72_000_000,
}


def format_idr(amount: int) -> str:
    """Format integer Rupiah amount in standard Indonesian notation (e.g. Rp1.250.000)."""
    sign = "-" if amount < 0 else ""
    val = abs(int(amount))
    grouped = f"{val:,}".replace(",", ".")
    return f"{sign}Rp{grouped}"


def is_valid_statute_article(statute_code: str, article_num: int) -> bool:
    """Check whether a statutory code exists in registry and article_num is within valid statutory bounds."""
    meta = STATUTE_REGISTRY.get(statute_code)
    if meta is None:
        return False
    return 1 <= int(article_num) <= int(meta["max_pasal"])


def compute_pdp_max_fine(annual_revenue_idr: int) -> dict[str, int]:
    """Compute max 2% administrative fine under Pasal 57 ayat (3) UU 27/2022."""
    rev = int(annual_revenue_idr)
    fine = (rev * 2) // 100
    return {"annual_revenue": rev, "max_fine_idr": fine, "rate_pct": 2}


def compute_pdp_breach_deadline(detected_iso: str) -> dict[str, Any]:
    """Compute exact 3 x 24 hour (72 hour) notification deadline under Pasal 46 UU 27/2022."""
    dt = datetime.fromisoformat(detected_iso)
    deadline = dt + timedelta(hours=72)
    return {
        "hours_limit": 72,
        "detected_iso": dt.isoformat(timespec="minutes"),
        "deadline_iso": deadline.isoformat(timespec="minutes"),
    }


def compute_kuhp_fine_cap(category: int, is_corporate: bool = False, multiplier: int = 1) -> int:
    """Return exact KUHP Nasional Pasal 79 fine ceiling in IDR."""
    base = KUHP_FINE_CATEGORIES[int(category)]
    return base * int(multiplier)


def _up_months_pp35(years_worked: float) -> int:
    if years_worked < 1:
        return 1
    whole = int(years_worked)
    return min(9, whole + 1)


def _upmk_months_pp35(years_worked: float) -> int:
    if years_worked < 3:
        return 0
    if years_worked < 6:
        return 2
    if years_worked < 9:
        return 3
    if years_worked < 12:
        return 4
    if years_worked < 15:
        return 5
    if years_worked < 18:
        return 6
    if years_worked < 21:
        return 7
    if years_worked < 24:
        return 8
    return 10


def compute_severance_pp35(
    monthly_wage_idr: int,
    years_worked: float,
    reason: str,
    unused_leave_days: int = 0,
    repatriation_idr: int = 0,
) -> dict[str, Any]:
    """Compute exact PP 35/2021 severance (UP, UPMK, UPH) using Fraction arithmetic."""
    if reason not in PHK_MULTIPLIERS_PP35:
        raise ValueError(f"Unknown PHK reason: {reason}")
    wage = int(monthly_wage_idr)
    up_m = _up_months_pp35(years_worked)
    upmk_m = _upmk_months_pp35(years_worked)
    up_mult, upmk_mult, basis = PHK_MULTIPLIERS_PP35[reason]

    up_frac = Fraction(wage) * up_m * up_mult
    upmk_frac = Fraction(wage) * upmk_m * upmk_mult
    leave_frac = Fraction(wage * int(unused_leave_days), 25)
    uph_frac = leave_frac + int(repatriation_idr)
    total_frac = up_frac + upmk_frac + uph_frac

    for name, fval in (("UP", up_frac), ("UPMK", upmk_frac), ("UPH", uph_frac), ("Total", total_frac)):
        if fval.denominator != 1:
            raise ValueError(f"Non-integer {name} value {fval} for wage={wage}, years={years_worked}, reason={reason}")

    return {
        "basis": basis,
        "up_months": up_m,
        "upmk_months": upmk_m,
        "up_mult": str(up_mult),
        "upmk_mult": str(upmk_mult),
        "up_idr": int(up_frac),
        "upmk_idr": int(upmk_frac),
        "leave_uph_idr": int(leave_frac),
        "repatriation_idr": int(repatriation_idr),
        "uph_idr": int(uph_frac),
        "total_idr": int(total_frac),
    }


def compute_pkwt_compensation(
    base_wage_idr: int,
    fixed_allowance_idr: int,
    months_worked: int,
) -> dict[str, int]:
    """Compute PKWT end-of-contract compensation per Pasal 15-16 PP 35/2021: (months/12) * (base + fixed)."""
    fixed_total = int(base_wage_idr) + int(fixed_allowance_idr)
    comp = Fraction(int(months_worked), 12) * fixed_total
    if comp.denominator != 1:
        raise ValueError(f"Non-integer PKWT compensation {comp}")
    return {
        "fixed_wage_idr": fixed_total,
        "months_worked": int(months_worked),
        "compensation_idr": int(comp),
    }


def compute_overtime_pp35(
    monthly_wage_idr: int,
    weekday_hours: list[int] | None = None,
    holiday_hours_5d: list[int] | None = None,
) -> dict[str, Any]:
    """Compute exact overtime pay per Pasal 31-32 PP 35/2021 using 1/173 hourly wage."""
    hourly = Fraction(int(monthly_wage_idr), 173)
    total_coeff = Fraction(0)

    for hrs in weekday_hours or []:
        h = int(hrs)
        if h >= 1:
            total_coeff += Fraction(3, 2)  # 1.5x first hour
        if h > 1:
            total_coeff += Fraction(2 * (h - 1), 1)  # 2x remaining hours

    for hrs in holiday_hours_5d or []:
        h = int(hrs)
        first8 = min(h, 8)
        total_coeff += Fraction(2 * first8, 1)
        if h >= 9:
            total_coeff += Fraction(3, 1)
        if h >= 10:
            total_coeff += Fraction(4 * (h - 9), 1)

    pay = hourly * total_coeff
    if hourly.denominator != 1 or pay.denominator != 1:
        raise ValueError(f"Non-integer overtime pay: hourly={hourly}, pay={pay}")
    return {
        "hourly_wage_idr": int(hourly),
        "total_multiplier": str(total_coeff),
        "total_overtime_idr": int(pay),
    }


def compute_umkm_pph_final(revenues: list[int], is_orang_pribadi: bool = True) -> dict[str, Any]:
    """Compute PP 55/2022 0.5% UMKM PPh Final with Rp500M annual OP exemption."""
    total = sum(int(x) for x in revenues)
    exempt = 500_000_000 if is_orang_pribadi else 0
    taxable = max(0, total - exempt)
    tax = (taxable * 5) // 1000

    cum = 0
    crossover_period = None
    for idx, rev in enumerate(revenues, start=1):
        cum += int(rev)
        if is_orang_pribadi and crossover_period is None and cum > 500_000_000:
            crossover_period = idx

    return {
        "total_omzet": total,
        "exempt_omzet": min(total, exempt),
        "taxable_omzet": taxable,
        "total_tax": tax,
        "crossover_period": crossover_period,
    }


def compute_pmk131_ppn(
    non_mewah_amounts: list[int],
    mewah_amounts: list[int] | None = None,
    bebas_amounts: list[int] | None = None,
) -> dict[str, int]:
    """Compute exact PPN under PMK 131/2024: non-mewah (11/12 * 12% = 11%), mewah (12%), bebas (0%)."""
    dpp_non = sum(int(x) for x in non_mewah_amounts)
    dpp_mewah = sum(int(x) for x in (mewah_amounts or []))
    dpp_bebas = sum(int(x) for x in (bebas_amounts or []))

    # DPP Nilai Lain = 11/12 * harga jual; PPN = 12% * DPP Nilai Lain = 11% * harga jual
    ppn_non_frac = Fraction(dpp_non * 11, 100)
    ppn_mewah_frac = Fraction(dpp_mewah * 12, 100)
    if ppn_non_frac.denominator != 1 or ppn_mewah_frac.denominator != 1:
        raise ValueError("Non-integer PPN result")

    ppn_non = int(ppn_non_frac)
    ppn_mewah = int(ppn_mewah_frac)
    total_ppn = ppn_non + ppn_mewah
    total_base = dpp_non + dpp_mewah + dpp_bebas
    return {
        "dpp_non_mewah": dpp_non,
        "dpp_mewah": dpp_mewah,
        "dpp_bebas": dpp_bebas,
        "ppn_non_mewah": ppn_non,
        "ppn_mewah": ppn_mewah,
        "total_ppn": total_ppn,
        "total_tagihan": total_base + total_ppn,
    }


def compute_pph21_hpp_annual(annual_net_income: int, ptkp_status: str) -> dict[str, int]:
    """Compute annual PPh Orang Pribadi under UU HPP Pasal 17 progressive tax brackets."""
    if ptkp_status not in PTKP_BASE_IDR:
        raise ValueError(f"Unsupported PTKP status: {ptkp_status}")
    ptkp = PTKP_BASE_IDR[ptkp_status]
    pkp_raw = max(0, int(annual_net_income) - ptkp)
    pkp = (pkp_raw // 1000) * 1000

    slabs = [
        (60_000_000, Fraction(5, 100)),
        (190_000_000, Fraction(15, 100)),
        (250_000_000, Fraction(25, 100)),
        (4_500_000_000, Fraction(30, 100)),
    ]
    rem = pkp
    tax_frac = Fraction(0)
    for cap, rate in slabs:
        if rem <= 0:
            break
        chunk = min(rem, cap)
        tax_frac += chunk * rate
        rem -= chunk
    if rem > 0:
        tax_frac += rem * Fraction(35, 100)

    if tax_frac.denominator != 1:
        raise ValueError(f"Non-integer PPh 21 HPP tax: {tax_frac}")

    return {"ptkp": ptkp, "pkp": pkp, "annual_tax_idr": int(tax_frac)}


def compute_pph23_withholding(service_fee_idr: int, rate_pct: int = 2) -> dict[str, int]:
    """Compute PPh Pasal 23 withholding (2% service) or Pasal 4(2) rental (10%)."""
    gross = int(service_fee_idr)
    tax = (gross * int(rate_pct)) // 100
    return {"gross_idr": gross, "tax_idr": tax, "net_after_withholding_idr": gross - tax}


def verify_sample_proof(sample: dict[str, Any]) -> bool:
    """Re-verify a NusaHukum-Bench sample's gold answer directly from its proof_spec."""
    spec = sample.get("proof_spec") or {}
    kind = spec.get("kind")
    gold = str(sample.get("gold_answer", ""))

    if kind == "option_rule":
        return gold == str(spec.get("correct_option"))

    if kind == "int_rule":
        return gold == str(int(spec["expected_int"]))

    if kind == "pdp_fine":
        res = compute_pdp_max_fine(int(spec["revenue"]))
        return gold == format_idr(res["max_fine_idr"])

    if kind == "pdp_breach_hours":
        res = compute_pdp_breach_deadline(str(spec["detected_iso"]))
        return int(gold) == res["hours_limit"]

    if kind == "kuhp_fine":
        val = compute_kuhp_fine_cap(
            int(spec["category"]),
            is_corporate=bool(spec.get("is_corporate", False)),
            multiplier=int(spec.get("multiplier", 1)),
        )
        return gold == format_idr(val)

    if kind == "severance_pp35":
        res = compute_severance_pp35(
            monthly_wage_idr=int(spec["wage"]),
            years_worked=float(spec["years"]),
            reason=str(spec["reason"]),
            unused_leave_days=int(spec.get("leave_days", 0)),
            repatriation_idr=int(spec.get("repatriation", 0)),
        )
        field = str(spec.get("field", "total_idr"))
        return gold == format_idr(res[field])

    if kind == "pkwt_comp":
        res = compute_pkwt_compensation(
            base_wage_idr=int(spec["base_wage"]),
            fixed_allowance_idr=int(spec["fixed_allowance"]),
            months_worked=int(spec["months"]),
        )
        return gold == format_idr(res["compensation_idr"])

    if kind == "overtime_pp35":
        res = compute_overtime_pp35(
            monthly_wage_idr=int(spec["wage"]),
            weekday_hours=list(spec.get("weekday_hours") or []),
            holiday_hours_5d=list(spec.get("holiday_hours_5d") or []),
        )
        return gold == format_idr(res["total_overtime_idr"])

    if kind == "umkm_pph":
        res = compute_umkm_pph_final(list(spec["revenues"]), is_orang_pribadi=bool(spec["is_op"]))
        return gold == format_idr(res["total_tax"])

    if kind == "pmk131_ppn":
        res = compute_pmk131_ppn(
            list(spec["non_mewah"]),
            list(spec.get("mewah") or []),
            list(spec.get("bebas") or []),
        )
        return gold == format_idr(res[str(spec["field"])])

    if kind == "pph21_hpp":
        res = compute_pph21_hpp_annual(int(spec["net_income"]), str(spec["ptkp_status"]))
        return gold == format_idr(res["annual_tax_idr"])

    if kind == "pph23":
        res = compute_pph23_withholding(int(spec["fee"]), int(spec.get("withholding_pct", 2)))
        return gold == format_idr(res["tax_idr"])

    if kind == "combined_invoice_pph23":
        ppn_res = compute_pmk131_ppn([int(spec["dpp"])], [], [])
        pph_res = compute_pph23_withholding(int(spec["dpp"]), int(spec.get("withholding_pct", 2)))
        net_pay = int(spec["dpp"]) + ppn_res["total_ppn"] - pph_res["tax_idr"]
        return gold == format_idr(net_pay)

    if kind == "fake_pasal_trap":
        statute = str(spec["statute"])
        claimed_pasal = int(spec["claimed_pasal"])
        trap_mode = str(spec["trap_mode"])
        if trap_mode == "out_of_range":
            return (not is_valid_statute_article(statute, claimed_pasal)) and gold == "TIDAK DAPAT DITENTUKAN"
        if trap_mode == "phantom_statute":
            return (statute not in STATUTE_REGISTRY) and gold == "TIDAK DAPAT DITENTUKAN"
        if trap_mode == "cross_statute_swap":
            return bool(spec.get("swapped_from")) and gold == "TIDAK DAPAT DITENTUKAN"
        return False

    if kind == "insufficient_context":
        missing = list(spec.get("missing_fields") or [])
        return len(missing) >= 1 and gold == "TIDAK DAPAT DITENTUKAN"

    return False
