"""Builders for Labor/Severance (ketenagakerjaan_pesangon), Tax (perpajakan_regulasi), and Civil/Consumer (perdata_kontrak_konsumen)."""

from __future__ import annotations

import random
from fractions import Fraction
from typing import Any

from .contexts import (
    CIVIL_CONSUMER_RULES,
    LABOR_CONCEPT_RULES,
    SPLIT_CITIES,
    SPLIT_NAMES,
    SPLIT_ORGS,
)
from .domains_public_law import (
    _mc_closing,
    _render_mc_prompt,
    _shuffle_options,
    format_legal_response,
)
from .solver import (
    PHK_MULTIPLIERS_PP35,
    compute_overtime_pp35,
    compute_pkwt_compensation,
    compute_pmk131_ppn,
    compute_pph21_hpp_annual,
    compute_pph23_withholding,
    compute_severance_pp35,
    compute_umkm_pph_final,
    format_idr,
)


def build_labor_sample(split: str, idx: int, rng: random.Random) -> dict[str, Any]:
    """Generate Python-solver-verified Indonesian labor, severance, PKWT, and overtime sample."""
    name = rng.choice(SPLIT_NAMES[split])
    city = rng.choice(SPLIT_CITIES[split])
    org = rng.choice(SPLIT_ORGS[split])

    if split == "train":
        archetypes = [
            "lab_trn_severance_1x_05x",
            "lab_trn_severance_pensiun_death_uph",
            "lab_trn_pkwt_comp",
            "lab_trn_pkwt_nonfixed",
            "lab_trn_overtime_all",
            "lab_trn_concept_mc",
        ]
    elif split == "validation":
        archetypes = ["lab_val_pension_175", "lab_val_holiday_overtime", "lab_val_concept_mc"]
    else:
        archetypes = [
            "lab_tst_full_severance_uph",
            "lab_tst_pkwt_nonfixed_trap",
            "lab_tst_mixed_overtime_week",
            "lab_tst_death_or_sick_2x",
            "lab_tst_concept_mc",
        ]

    arch = archetypes[idx % len(archetypes)]

    if arch.endswith("_concept_mc"):
        rules = LABOR_CONCEPT_RULES[split]
        rule = rules[(idx // len(archetypes)) % len(rules)]
        stem = str(rule["stem"]).format(name=name, city=city, org=org)
        opts, corr = _shuffle_options(rng, dict(rule["options"]), str(rule["correct"]))  # type: ignore[arg-type]
        prompt = _render_mc_prompt(stem, opts, _mc_closing(split))
        reason = str(rule["reason"])
        think = [
            f"Telaah ketentuan ketenagakerjaan: {rule['topic']}.",
            reason,
            f"Pilihan paling akurat adalah {corr}.",
        ]
        steps = [reason, f"Jawaban paling tepat adalah opsi {corr}."]
        return {
            "domain": "ketenagakerjaan_pesangon",
            "archetype": f"{arch}_{rule['rule_id']}",
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "option",
            "gold_answer": corr,
            "rubric_keywords": list(rule["keywords"]) + [corr],  # type: ignore[arg-type]
            "response": format_legal_response(think, steps, corr),
            "proof_spec": {"kind": "option_rule", "correct_option": corr},
        }

    if arch in {
        "lab_trn_severance_1x_05x",
        "lab_trn_severance_pensiun_death_uph",
        "lab_val_pension_175",
        "lab_tst_full_severance_uph",
        "lab_tst_death_or_sick_2x",
    }:
        # Wage multiple of 100 guarantees exact integer for 0.5x, 1.0x, 1.75x, 2.0x AND /25 leave days!
        wage = rng.choice([4_000_000, 5_000_000, 6_000_000, 8_000_000, 10_000_000, 12_000_000])
        years = rng.choice([2, 4, 6, 8, 10, 13, 16, 22, 25])

        if arch == "lab_trn_severance_1x_05x":
            reason = rng.choice(["efisiensi_non_rugi", "efisiensi_rugi", "sp3_pelanggaran"])
            leave_days = 0
            repat = 0
            field = "total_idr"
            res = compute_severance_pp35(wage, years, reason, leave_days, repat)
            reason_txt = {
                "efisiensi_non_rugi": "efisiensi guna mencegah kerugian usaha tanpa perusahaan mengalami rugi sesuai Pasal 43 ayat (2) PP 35/2021",
                "efisiensi_rugi": "efisiensi akibat perusahaan sudah mengalami kerugian sesuai Pasal 43 ayat (1) PP 35/2021",
                "sp3_pelanggaran": "pelanggaran perjanjian kerja setelah diberikan surat peringatan pertama hingga ketiga (SP3) sesuai Pasal 52 ayat (1) PP 35/2021",
            }[reason]
            prompt = (
                f"Pekerja {name} di {org} ({city}) memiliki masa kerja penuh {years} tahun dengan upah bulanan {format_idr(wage)}. "
                f"Perusahaan melakukan PHK akibat {reason_txt}, dan tidak ada sisa cuti atau ongkos pulang tersisa. "
                f"Berapa total hak pesangon dan UPMK pekerja tersebut dalam Rupiah?"
            )
            ans = format_idr(res[field])
            up_base = res["up_months"] * wage
            upmk_base = res["upmk_months"] * wage
            mult_label = {"1/2": "0,5", "1": "1", "7/4": "1,75", "2": "2"}[str(res["up_mult"])]
            think = [
                f"Tabel UP Pasal 40 ayat (2) PP 35/2021 (<1 thn=1, 1-<2=2, 2-<3=3, 3-<4=4, 4-<5=5, 5-<6=6, 6-<7=7, 7-<8=8, >=8=9 bulan): masa kerja {years} tahun -> UP dasar = {res['up_months']} bulan upah ({up_base}).",
                f"Tabel UPMK Pasal 40 ayat (3) PP 35/2021 (<3=0, 3-<6=2, 6-<9=3, 9-<12=4, 12-<15=5, 15-<18=6, 18-<21=7, 21-<24=8, >=24=10 bulan): masa kerja {years} tahun -> UPMK = {res['upmk_months']} bulan upah ({upmk_base}).",
                f"Pengali {res['basis']}: efisiensi mencegah kerugian = 1x UP + 1x UPMK; efisiensi merugi = 0,5x UP + 1x UPMK; SP3 = 0,5x UP + 1x UPMK. Maka pengali UP = {mult_label}x, pengali UPMK = 1x.",
                f"UP = {mult_label} x {up_base} = {res['up_idr']}; UPMK = {upmk_base}. Total hak = {res['up_idr']} + {res['upmk_idr']} = {res['total_idr']} ({ans}).",
            ]
            steps = [
                f"Tentukan komponen masa kerja {years} tahun: UP = {res['up_months']} bulan upah; UPMK = {res['upmk_months']} bulan upah.",
                f"Terapkan pengali {res['basis']}: UP = {format_idr(res['up_idr'])} dan UPMK = {format_idr(res['upmk_idr'])}.",
                f"Total hak yang wajib dibayarkan = {ans}.",
            ]
        elif arch == "lab_trn_severance_pensiun_death_uph":
            reason = rng.choice(["pensiun", "meninggal_dunia", "sakit_berkepanjangan", "efisiensi_non_rugi"])
            with_uph = (idx % 2 == 0)
            leave_days = rng.choice([5, 10]) if with_uph else 0
            repat = rng.choice([1_000_000, 2_000_000]) if with_uph else 0
            field = "total_idr"
            res = compute_severance_pp35(wage, years, reason, leave_days, repat)
            reason_desc = {
                "pensiun": "memasuki batas usia pensiun sesuai Pasal 56 PP 35/2021",
                "meninggal_dunia": "wafat semasa bekerja sehingga keluarga mengajukan klaim Pasal 57 PP 35/2021",
                "sakit_berkepanjangan": "menderita sakit berkepanjangan melewati setahun penuh menurut Pasal 55 PP 35/2021",
                "efisiensi_non_rugi": "efisiensi guna mencegah kerugian perusahaan sesuai Pasal 43 ayat (2) PP 35/2021",
            }[reason]
            uph_txt = (
                f"Pekerja juga punya {leave_days} hari cuti tahunan belum diambil (dihitung proporsional hari/25 x upah bulanan) serta ongkos pulang {format_idr(repat)}."
                if with_uph
                else "Tanpa memperhitungkan sisa cuti tahunan maupun ongkos pulang."
            )
            prompt = (
                f"Staf {name} bekerja di {org} ({city}) selama {years} tahun bergaji tetap {format_idr(wage)} dan diakhiri hubungannya karena {reason_desc}. "
                f"{uph_txt} Hitung total seluruh hak UP, UPMK, dan UPH dalam Rupiah!"
            )
            ans = format_idr(res[field])
            up_base = res["up_months"] * wage
            upmk_base = res["upmk_months"] * wage
            wage_day25 = wage // 25
            mult_label = {"1/2": "0,5", "1": "1", "7/4": "1,75", "2": "2"}[str(res["up_mult"])]
            up_step = (
                f"UP (1,75x) = {up_base} + 0,75 x {up_base} = {up_base} + {(3 * up_base) // 4} = {res['up_idr']}."
                if res["up_mult"] == "7/4"
                else f"UP ({mult_label}x) = {mult_label} x {up_base} = {res['up_idr']}."
            )
            think = [
                f"Tabel UP Pasal 40 ayat (2) PP 35/2021 (<8 thn naik 1 bln/thn, >=8 thn=9 bulan): {years} tahun -> UP dasar = {res['up_months']} x {wage} = {up_base}.",
                f"Tabel UPMK Pasal 40 ayat (3) (<3=0, 3-5=2, 6-8=3, 9-11=4, 12-14=5, 15-17=6, 18-20=7, 21-23=8, >=24=10): {years} tahun -> UPMK = {res['upmk_months']} x {wage} = {upmk_base}.",
                f"Aturan pengali {res['basis']}: pensiun = 1,75x UP, meninggal/sakit >12 bln = 2x UP, efisiensi cegah rugi = 1x UP (UPMK selalu 1x). {up_step}",
                f"UPH cuti: 1/25 upah = 4% x {wage} = {wage_day25}; untuk {leave_days} hari = {leave_days} x {wage_day25} = {res['leave_uph_idr']}; tambah ongkos pulang {repat} = {res['uph_idr']}.",
                f"Total akhir = {res['up_idr']} + {res['upmk_idr']} + {res['uph_idr']} = {res['total_idr']} ({ans}).",
            ]
            steps = [
                f"Hitung UP ({format_idr(res['up_idr'])}) dan UPMK ({format_idr(res['upmk_idr'])}) menurut {res['basis']}.",
                f"Tambahkan UPH cuti ({format_idr(res['leave_uph_idr'])}) dan biaya pulang ({format_idr(repat)}) = {format_idr(res['uph_idr'])}.",
                f"Total hak keseluruhan = {ans}.",
            ]
        elif arch == "lab_val_pension_175":
            reason = "pensiun"
            leave_days = 0
            repat = 0
            field = "total_idr"
            res = compute_severance_pp35(wage, years, reason, leave_days, repat)
            prompt = (
                f"Karyawan senior {name} bekerja di {org} wilayah {city} selama {years} tahun dengan gaji pokok plus tunjangan tetap {format_idr(wage)} sebelum memasuki usia pensiun. "
                f"Dengan mengabaikan cuti tersisa, hitung jumlah kompensasi pensiun (1,75x UP + 1x UPMK) menurut PP PHK 2021 Pasal 56!"
            )
            ans = format_idr(res[field])
            think = [
                f"Pasal 56 PP 35/2021: PHK karena memasuki usia pensiun berhak atas 1,75 x UP + 1 x UPMK + UPH.",
                f"Masa kerja {years} tahun -> UP dasar = {res['up_months']} bulan; UPMK = {res['upmk_months']} bulan.",
                f"1,75 x {res['up_months']} x {wage} = {res['up_idr']}; UPMK = {res['upmk_idr']}; Total = {ans}.",
            ]
            steps = [
                f"Hitung UP dasar ({res['up_months']} bulan) dikali 1,75 = {format_idr(res['up_idr'])} dan UPMK ({res['upmk_months']} bulan) = {format_idr(res['upmk_idr'])}.",
                f"Jumlah total kompensasi pensiun adalah {ans}.",
            ]
        elif arch == "lab_tst_full_severance_uph":
            reason = rng.choice(["efisiensi_non_rugi", "efisiensi_rugi", "pensiun"])
            leave_days = rng.choice([5, 10])
            repat = rng.choice([1_500_000, 2_500_000])
            field = "total_idr"
            res = compute_severance_pp35(wage, years, reason, leave_days, repat)
            reason_label = {
                "efisiensi_non_rugi": "efisiensi guna mencegah kerugian (bukan karena perusahaan merugi)",
                "efisiensi_rugi": "efisiensi akibat perusahaan mengalami kerugian operasional",
                "pensiun": "memasuki batas usia pensiun normal",
            }[reason]
            prompt = (
                f"{name} mengabdi tepat {years} tahun di {org} ({city}) dengan upah sebulan {format_idr(wage)} dan diputus hubungan kerjanya karena {reason_label}. "
                f"Pekerja masih memiliki {leave_days} hari cuti tahunan yang belum gugur (dihitung proporsional hari kerja/25 x upah sebulan) serta biaya pulang asal {format_idr(repat)}. "
                f"Mengacu Aturan PHK PP No. 35 Th. 2021, hitung total gabungan UP + UPMK + UPH!"
            )
            ans = format_idr(res[field])
            think = [
                f"Identifikasi masa kerja {years} tahun: UP dasar = {res['up_months']} bulan; UPMK dasar = {res['upmk_months']} bulan.",
                f"Alasan PHK ({res['basis']}): pengali UP = {res['up_mult']}, pengali UPMK = {res['upmk_mult']}.",
                f"UP = {res['up_idr']}, UPMK = {res['upmk_idr']}.",
                f"UPH: kompensasi cuti = ({leave_days}/25) x {wage} = {res['leave_uph_idr']} + biaya pulang {repat} = {res['uph_idr']}.",
                f"Total akhir = {res['up_idr']} + {res['upmk_idr']} + {res['uph_idr']} = {res['total_idr']} ({ans}).",
            ]
            steps = [
                f"Hitung UP ({format_idr(res['up_idr'])}) dan UPMK ({format_idr(res['upmk_idr'])}) sesuai {res['basis']}.",
                f"Hitung UPH Pasal 40 ayat (4): sisa cuti ({format_idr(res['leave_uph_idr'])}) + ongkos pulang ({format_idr(repat)}) = {format_idr(res['uph_idr'])}.",
                f"Total keseluruhan hak PHK adalah {ans}.",
            ]
        else:  # lab_tst_death_or_sick_2x
            reason = rng.choice(["meninggal_dunia", "sakit_berkepanjangan"])
            leave_days = 0
            repat = 0
            field = "total_idr"
            res = compute_severance_pp35(wage, years, reason, leave_days, repat)
            cause_str = (
                "meninggal dunia sehingga ahli waris menuntut hak sesuai Pasal 57"
                if reason == "meninggal_dunia"
                else "sakit berkepanjangan melampaui 12 bulan berturut-turut sesuai Pasal 55"
            )
            prompt = (
                f"Staf {name} pada divisi operasional {org} di {city} telah bekerja {years} tahun dengan penghasilan tetap bulanan {format_idr(wage)} lalu berakhir hubungan kerjanya karena {cause_str} Aturan PHK PP No. 35 Th. 2021. "
                f"Tanpa memperhitungkan sisa cuti, tentukan total nilai UP dan UPMK dalam Rupiah!"
            )
            ans = format_idr(res[field])
            think = [
                f"Berdasarkan {res['basis']}, hak pekerja/ahli waris sebesar 2 x Uang Pesangon + 1 x UPMK + UPH.",
                f"Untuk masa kerja {years} tahun: UP dasar = {res['up_months']} bulan; UPMK = {res['upmk_months']} bulan.",
                f"UP (2x) = {res['up_idr']}; UPMK (1x) = {res['upmk_idr']}; Total = {ans}.",
            ]
            steps = [
                f"Terapkan ketentuan {res['basis']}: UP dikalikan 2 = {format_idr(res['up_idr'])} dan UPMK dikalikan 1 = {format_idr(res['upmk_idr'])}.",
                f"Jumlah total hak adalah {ans}.",
            ]

        return {
            "domain": "ketenagakerjaan_pesangon",
            "archetype": arch,
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "idr",
            "gold_answer": ans,
            "rubric_keywords": ["PP 35/2021", str(res["up_months"]), ans],
            "response": format_legal_response(think, steps, ans),
            "proof_spec": {
                "kind": "severance_pp35",
                "wage": wage,
                "years": years,
                "reason": reason,
                "leave_days": leave_days,
                "repatriation": repat,
                "field": field,
            },
        }

    if arch in {"lab_trn_pkwt_comp", "lab_trn_pkwt_nonfixed", "lab_tst_pkwt_nonfixed_trap"}:
        # Multiples of 120,000 ensure (months/12) * wage is always exact integer for any month 1..36
        base_wage = rng.choice([3_600_000, 4_800_000, 6_000_000, 7_200_000])
        fixed_allow = rng.choice([600_000, 1_200_000, 1_800_000])
        non_fixed = rng.choice([500_000, 750_000, 1_000_000])
        months = rng.choice([6, 9, 10, 14, 18, 24, 30])
        res = compute_pkwt_compensation(base_wage, fixed_allow, months)
        ans = format_idr(res["compensation_idr"])

        if arch == "lab_trn_pkwt_comp":
            prompt = (
                f"{name} bekerja berdasarkan PKWT selama {months} bulan berturut-turut di {org} ({city}) dengan upah pokok {format_idr(base_wage)} "
                f"serta tunjangan tetap {format_idr(fixed_allow)} setiap bulan. Saat kontrak berakhir waktunya menurut Pasal 15-16 PP 35/2021, "
                f"berapa uang kompensasi PKWT yang wajib diterima pekerja?"
            )
            per_12 = res["fixed_wage_idr"] // 12
            think = [
                "Pasal 15 dan Pasal 16 ayat (1) PP 35/2021 menetapkan uang kompensasi PKWT = (masa kerja dalam bulan / 12) x 1 bulan upah tetap.",
                f"Upah tetap = {base_wage} + {fixed_allow} = {res['fixed_wage_idr']}.",
                f"Nilai seperdua belas upah = {res['fixed_wage_idr']} / 12 = {per_12}.",
                f"Kompensasi {months} bulan = {months} x {per_12} = {res['compensation_idr']} ({ans}).",
            ]
            steps = [
                f"Jumlahkan upah tetap bulanan: {format_idr(base_wage)} + {format_idr(fixed_allow)} = {format_idr(res['fixed_wage_idr'])}.",
                f"Hitung ({months}/12) × {format_idr(res['fixed_wage_idr'])} = {ans}.",
            ]
        elif arch == "lab_trn_pkwt_nonfixed":
            prompt = (
                f"Pegawai PKWT {name} di {org} ({city}) mengakhiri masa kontrak {months} bulan dengan rincian upah pokok sebesar {format_idr(base_wage)}, "
                f"komponen tunjangan tetap sebesar {format_idr(fixed_allow)}, plus tunjangan makan dan transport tidak tetap berdasarkan absensi harian {format_idr(non_fixed)}. "
                f"Sesuai Pasal 16 ayat (2) PP 35/2021, hitung uang kompensasi akhir kontraknya!"
            )
            per_12 = res["fixed_wage_idr"] // 12
            think = [
                "Pasal 16 ayat (2) PP 35/2021 mengatur upah perhitungan kompensasi PKWT hanyalah upah pokok ditambah tunjangan tetap; tunjangan tidak tetap (kehadiran/transport/makan) dikeluarkan.",
                f"Upah tetap = {base_wage} + {fixed_allow} = {res['fixed_wage_idr']} (keluarkan tunjangan tidak tetap {non_fixed}).",
                f"Bagi 12 bulan: {res['fixed_wage_idr']} / 12 = {per_12} per bulan.",
                f"Kalikan masa kerja {months} bulan: {months} x {per_12} = {res['compensation_idr']} ({ans}).",
            ]
            steps = [
                f"Keluarkan tunjangan tidak tetap ({format_idr(non_fixed)}) berdasarkan Pasal 16 ayat (2) PP 35/2021 sehingga upah dasar = {format_idr(res['fixed_wage_idr'])}.",
                f"Kalikan ({months}/12) dengan {format_idr(res['fixed_wage_idr'])} = {ans}.",
            ]
        else:
            prompt = (
                f"Kontrak waktu tertentu karyawan {name} di {org} cabang {city} selesai tepat setelah {months} bulan. "
                f"Komponen penghasilan bulanan meliputi gaji pokok {format_idr(base_wage)}, tunjangan jabatan tetap {format_idr(fixed_allow)}, serta tunjangan makan tidak tetap berbasis kehadiran harian {format_idr(non_fixed)}. "
                f"Mengingat Pasal 16 ayat (2) Aturan PHK PP No. 35 Th. 2021, hitung uang kompensasi berakhirnya kontrak PKWT dalam Rupiah!"
            )
            think = [
                "Pasal 16 ayat (2) PP 35/2021 menegaskan dasar upah kompensasi PKWT terdiri atas upah pokok dan tunjangan tetap saja; tunjangan tidak tetap (kehadiran/makan) tidak dihitung.",
                f"Jadi komponen upah sah = {base_wage} + {fixed_allow} = {res['fixed_wage_idr']} (tunjangan tidak tetap {non_fixed} dikecualikan).",
                f"Uang kompensasi = ({months}/12) x {res['fixed_wage_idr']} = {res['compensation_idr']} ({ans}).",
            ]
            steps = [
                f"Keluarkan tunjangan tidak tetap ({format_idr(non_fixed)}) sesuai Pasal 16 ayat (2) PP 35/2021; gunakan gaji pokok + tunjangan tetap = {format_idr(res['fixed_wage_idr'])}.",
                f"Kalikan rasio masa kerja ({months}/12) dengan {format_idr(res['fixed_wage_idr'])} menghasilkan {ans}.",
            ]
        return {
            "domain": "ketenagakerjaan_pesangon",
            "archetype": arch,
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "idr",
            "gold_answer": ans,
            "rubric_keywords": ["Pasal 16", str(months), ans],
            "response": format_legal_response(think, steps, ans),
            "proof_spec": {
                "kind": "pkwt_comp",
                "base_wage": base_wage,
                "fixed_allowance": fixed_allow,
                "months": months,
            },
        }

    # Overtime (1/173 exact multiples!)
    unit_hour = rng.choice([30_000, 40_000, 50_000, 60_000])
    wage = 173 * unit_hour
    if arch == "lab_trn_overtime_all":
        mode_ot = 2 if (idx % 2 == 0) else ((idx // 2) % 2)
        explicit_173 = (idx % 5 == 0)
        rule_phrase = "dengan rumus upah sejam 1/173 x upah sebulan (Pasal 31-32 PP 35/2021)" if explicit_173 else "berdasarkan ketentuan Pasal 31-32 PP 35/2021"
        verify_173 = (
            f"Pasal 32 ayat (2) PP 35/2021 menetapkan upah sejam = 1/173 x {wage} = {unit_hour} "
            f"(uji: {unit_hour} x 100 + {unit_hour} x 70 + {unit_hour} x 3 = {100 * unit_hour} + {70 * unit_hour} + {3 * unit_hour} = {wage})."
        )
        if mode_ot == 0:
            wd_hours = [rng.choice([2, 3, 4])]
            hl_hours: list[int] = []
            res = compute_overtime_pp35(wage, wd_hours, hl_hours)
            ans = format_idr(res["total_overtime_idr"])
            h = wd_hours[0]
            prompt = (
                f"Pegawai {name} di {org} ({city}) menerima upah sebulan {format_idr(wage)} dan melaksanakan kerja lembur selama {h} jam pada satu hari kerja biasa. "
                f"Mengacu {rule_phrase}, hitung total upah lembur yang wajib dibayar!"
            )
            think = [
                verify_173,
                f"Pasal 31 ayat (1) huruf a PP 35/2021 (hari kerja): jam ke-1 = 1,5x; {h - 1} jam berikutnya = 2x.",
                f"Total pengali = 1,5 + 2*({h - 1}) = {res['total_multiplier']} kali upah sejam.",
                f"Upah lembur = {res['total_multiplier']} x {unit_hour} = {res['total_overtime_idr']} ({ans}).",
            ]
            steps = [
                f"Hitung upah sejam = {format_idr(wage)} / 173 = {format_idr(unit_hour)}.",
                f"Terapkan tarif lembur hari kerja (jam 1 = 1,5×; sisa = 2×) total faktor {res['total_multiplier']} = {ans}.",
            ]
        elif mode_ot == 1:
            wd_hours = []
            hl_hours = [rng.choice([8, 9, 10])]
            res = compute_overtime_pp35(wage, wd_hours, hl_hours)
            ans = format_idr(res["total_overtime_idr"])
            h = hl_hours[0]
            prompt = (
                f"Perusahaan {org} di {city} (sistem 5 hari kerja) menugaskan {name} bergaji bulanan {format_idr(wage)} lembur penuh {h} jam saat hari libur nasional. "
                f"Memakai {rule_phrase} serta tarif hari libur 5 hari kerja, berapa total upah lembur tersebut?"
            )
            think = [
                verify_173,
                f"Pasal 31 ayat (1) huruf c PP 35/2021 (5 hari kerja hari libur): jam ke-1 s.d. 8 = 2x per jam; jam ke-9 = 3x; jam ke-10 s.d. 12 = 4x.",
                f"Untuk {h} jam libur, total pengali = {res['total_multiplier']} x {unit_hour} = {res['total_overtime_idr']} ({ans}).",
            ]
            steps = [
                f"Hitung upah sejam = {format_idr(wage)} / 173 = {format_idr(unit_hour)}.",
                f"Hitung bobot jam libur 5 hari kerja ({res['total_multiplier']}×) menghasilkan upah lembur = {ans}.",
            ]
        else:
            wd_h = rng.choice([2, 3, 4])
            hl_h = rng.choice([8, 9, 10])
            wd_hours = [wd_h]
            hl_hours = [hl_h]
            res = compute_overtime_pp35(wage, wd_hours, hl_hours)
            ans = format_idr(res["total_overtime_idr"])
            wd_mult = Fraction(3, 2) + 2 * (wd_h - 1)
            hl_mult = 2 * min(8, hl_h) + (3 if hl_h >= 9 else 0) + (4 if hl_h >= 10 else 0)
            wd_idr = int(wd_mult * unit_hour)
            hl_idr = hl_mult * unit_hour
            prompt = (
                f"Staf {name} pada {org} ({city}, pola 5 hari kerja) berupah {format_idr(wage)} melakukan lembur {wd_h} jam pada hari kerja biasa "
                f"plus {hl_h} jam pada hari libur nasional dalam minggu tersebut. Berdasarkan {rule_phrase}, hitung total upah lemburnya!"
            )
            think = [
                verify_173,
                f"Hari kerja ({wd_h} jam): jam 1 = 1,5x + {wd_h - 1} jam x 2 = {float(wd_mult)}x -> nominal = {float(wd_mult)} x {unit_hour} = {wd_idr}.",
                f"Hari libur 5 hari kerja ({hl_h} jam): jam 1-8 = 16x{' + jam 9 (3x)' if hl_h >= 9 else ''}{' + jam 10 (4x)' if hl_h >= 10 else ''} = {hl_mult}x -> nominal = {hl_mult} x {unit_hour} = {hl_idr}.",
                f"Total upah lembur = {wd_idr} + {hl_idr} = {res['total_overtime_idr']} ({ans}).",
            ]
            steps = [
                f"Tentukan upah sejam = {format_idr(wage)} / 173 = {format_idr(unit_hour)}.",
                f"Jumlahkan lembur hari kerja ({format_idr(wd_idr)}) dan hari libur ({format_idr(hl_idr)}) dengan faktor total {res['total_multiplier']}×.",
                f"Total upah lembur minggu ini = {ans}.",
            ]
    elif arch == "lab_val_holiday_overtime":
        wd_hours = []
        hl_hours = [rng.choice([8, 9, 10])]
        res = compute_overtime_pp35(wage, wd_hours, hl_hours)
        ans = format_idr(res["total_overtime_idr"])
        h = hl_hours[0]
        prompt = (
            f"Di {org} ({city}) dengan sistem 5 hari kerja seminggu, {name} bergaji tetap {format_idr(wage)} bertugas lembur {h} jam penuh pada hari libur resmi nasional. "
            f"Berdasarkan Pasal 31 ayat (1) huruf c PP PHK 2021, hitung total upah lembur hari libur tersebut!"
        )
        think = [
            f"Upah sejam = {wage} / 173 = {unit_hour}.",
            f"Sistem 5 hari kerja hari libur resmi: jam ke-1 s.d. ke-8 = 2x; jam ke-9 = 3x; jam ke-10 s.d. ke-12 = 4x.",
            f"Untuk {h} jam, total faktor pengali = {res['total_multiplier']} x {unit_hour} = {res['total_overtime_idr']} ({ans}).",
        ]
        steps = [
            f"Hitung upah sejam 1/173 × {format_idr(wage)} = {format_idr(unit_hour)}.",
            f"Akumulasikan bobot jam libur 5 hari kerja ({res['total_multiplier']}×) sehingga upah lembur = {ans}.",
        ]
    else:  # lab_tst_mixed_overtime_week
        wd_h = rng.choice([2, 3, 4])
        hl_h = rng.choice([8, 9, 10])
        wd_hours = [wd_h]
        hl_hours = [hl_h]
        res = compute_overtime_pp35(wage, wd_hours, hl_hours)
        ans = format_idr(res["total_overtime_idr"])
        prompt = (
            f"Operasional {org} di {city} (pola 5 hari kerja per minggu) menugaskan {name} berpenghasilan tetap {format_idr(wage)} sebulan untuk kerja lembur {wd_h} jam di hari aktif kerja "
            f"ditambah {hl_h} jam saat tanggal merah resmi dalam pekan yang sama. Memakai ketentuan Pasal 31 serta 32 Aturan PHK PP No. 35 Th. 2021, berapa total upah lembur pekan itu?"
        )
        think = [
            f"Upah sejam = {wage} / 173 = {unit_hour}.",
            f"Hari kerja ({wd_h} jam): jam 1 = 1,5x + ({wd_h - 1}) jam x 2 = {Fraction(3, 2) + 2 * (wd_h - 1)}x.",
            f"Hari libur 5 hari kerja ({hl_h} jam): 8 jam awal x 2 (=16x){' + jam 9 (3x)' if hl_h >= 9 else ''}{' + jam 10 (4x)' if hl_h >= 10 else ''}.",
            f"Total pengali gabungan = {res['total_multiplier']} x {unit_hour} = {res['total_overtime_idr']} ({ans}).",
        ]
        steps = [
            f"Tentukan upah sejam = {format_idr(wage)} / 173 = {format_idr(unit_hour)}.",
            f"Gabungkan faktor lembur hari kerja ({wd_h} jam) dan hari libur ({hl_h} jam) = {res['total_multiplier']}×.",
            f"Total upah lembur pekan tersebut ialah {ans}.",
        ]

    return {
        "domain": "ketenagakerjaan_pesangon",
        "archetype": arch,
        "entities": [name, city, org],
        "question": prompt,
        "answer_type": "idr",
        "gold_answer": ans,
        "rubric_keywords": ["173", format_idr(unit_hour), ans],
        "response": format_legal_response(think, steps, ans),
        "proof_spec": {
            "kind": "overtime_pp35",
            "wage": wage,
            "weekday_hours": wd_hours,
            "holiday_hours_5d": hl_hours,
        },
    }


def build_tax_sample(split: str, idx: int, rng: random.Random) -> dict[str, Any]:
    """Generate Python-solver-verified Indonesian tax calculation sample (PP 55/2022, PMK 131/2024, UU HPP, PPh 23)."""
    name = rng.choice(SPLIT_NAMES[split])
    city = rng.choice(SPLIT_CITIES[split])
    org = rng.choice(SPLIT_ORGS[split])

    if split == "train":
        archetypes = [
            "tax_trn_umkm_op",
            "tax_trn_umkm_badan",
            "tax_trn_pmk131_mixed",
            "tax_trn_pph21_hpp",
            "tax_trn_pph23",
            "tax_trn_invoice_ppn_pph23",
        ]
    elif split == "validation":
        archetypes = ["tax_val_umkm_below500", "tax_val_pmk131_luxury"]
    else:
        archetypes = ["tax_tst_umkm_monthly", "tax_tst_pmk131_mixed", "tax_tst_pph21_multibracket", "tax_tst_invoice_ppn_pph23"]

    arch = archetypes[idx % len(archetypes)]

    if arch in {"tax_trn_umkm_op", "tax_trn_umkm_badan", "tax_val_umkm_below500", "tax_tst_umkm_monthly"}:
        if arch == "tax_trn_umkm_op":
            revs = [rng.choice([160, 180, 200]) * 1_000_000, rng.choice([190, 210, 230]) * 1_000_000, rng.choice([170, 190]) * 1_000_000, rng.choice([120, 140]) * 1_000_000]
            is_op = True
            res = compute_umkm_pph_final(revs, is_orang_pribadi=True)
            ans = format_idr(res["total_tax"])
            period_word = rng.choice(["kuartal", "triwulan", "periode"])
            prompt = (
                f"Wajib Pajak Orang Pribadi {name} pemilik usaha {org} di {city} memakai skema PPh Final UMKM 0,5% (PP 55/2022) dengan omzet per {period_word}: "
                f"{period_word.capitalize()} 1 {format_idr(revs[0])}, {period_word.capitalize()} 2 {format_idr(revs[1])}, {period_word.capitalize()} 3 {format_idr(revs[2])}, dan {period_word.capitalize()} 4 {format_idr(revs[3])}. "
                f"Hitung total PPh Final terutang satu tahun penuh!"
            )
            half_sum = revs[0] + revs[1]
            think = [
                "Pasal 60 ayat (2) PP 55/2022 membebaskan WP Orang Pribadi UMKM dari PPh Final 0,5% atas bagian peredaran bruto sampai Rp500.000.000 per tahun pajak.",
                f"Jumlah dua periode awal = {revs[0]} + {revs[1]} = {half_sum}; tambah dua akhir = {revs[2]} + {revs[3]} = {revs[2] + revs[3]}; total omzet = {res['total_omzet']}.",
                f"Bagian kena pajak = {res['total_omzet']} - 500.000.000 = {res['taxable_omzet']}.",
                f"PPh Final = 0,5% x {res['taxable_omzet']} = {res['taxable_omzet']} / 200 = {res['total_tax']} ({ans}).",
            ]
            steps = [
                f"Jumlahkan omzet tahunan menjadi {format_idr(res['total_omzet'])}, lalu kurangi batas bebas pajak WP OP Rp500.000.000 -> DPP = {format_idr(res['taxable_omzet'])}.",
                f"Kalikan 0,5% memperoleh total PPh Final = {ans}.",
            ]
        elif arch == "tax_trn_umkm_badan":
            revs = [rng.choice([120, 150, 180]) * 1_000_000, rng.choice([100, 140, 160]) * 1_000_000]
            is_op = False
            res = compute_umkm_pph_final(revs, is_orang_pribadi=False)
            ans = format_idr(res["total_tax"])
            prompt = (
                f"Badan usaha berbentuk PT ({org}) di {city} yang dikelola {name} menggunakan fasilitas PPh Final UMKM 0,5% sesuai PP 55/2022 dengan omzet semester I {format_idr(revs[0])} dan semester II {format_idr(revs[1])}. "
                f"Ingat perbedaan WP Badan dan Orang Pribadi, hitung total PPh Final UMKM setahun!"
            )
            think = [
                "Berdasarkan PP 55/2022, fasilitas batas tidak kena pajak Rp500.000.000 HANYA berlaku untuk WP Orang Pribadi, sedangkan WP Badan (PT/CV/Koperasi) dikenai 0,5% atas seluruh peredaran bruto sejak rupiah pertama.",
                f"Total omzet PT = {res['total_omzet']}. PPh Final = 0,5% x {res['total_omzet']} = {res['total_tax']} ({ans}).",
            ]
            steps = [
                "WP Badan tidak memperoleh pengecualian Rp500 juta sebagaimana WP Orang Pribadi.",
                f"Kenakan tarif 0,5% langsung atas total omzet {format_idr(res['total_omzet'])} = {ans}.",
            ]
        elif arch == "tax_val_umkm_below500":
            revs = [rng.choice([90, 110]) * 1_000_000, rng.choice([100, 120]) * 1_000_000, rng.choice([110, 130]) * 1_000_000]
            is_op = True
            res = compute_umkm_pph_final(revs, is_orang_pribadi=True)
            ans = format_idr(res["total_tax"])
            assert res["total_tax"] == 0
            prompt = (
                f"Pedagang perorangan {name} di {city} (non-badan hukum, di luar usaha {org}) mencatat total omzet setahun penuh dari tiga periode penjualan sebesar {format_idr(revs[0])}, {format_idr(revs[1])}, dan {format_idr(revs[2])} dengan memilih skema PP UMKM 2022. "
                f"Berapa Rupiah PPh Final terutang wajib pajak tersebut?"
            )
            think = [
                f"Total omzet WP Orang Pribadi = {res['total_omzet']}.",
                "Karena masih <= Rp500.000.000 dan WP berstatus Orang Pribadi, seluruh omzet bebas PPh Final berdasarkan PP 55/2022.",
                "Maka PPh Final terutang = Rp0.",
            ]
            steps = [
                f"Total omzet tahunan {format_idr(res['total_omzet'])} belum melampaui ambang bebas pajak Rp500.000.000 bagi WP Orang Pribadi.",
                "Total PPh Final UMKM terutang adalah Rp0.",
            ]
        else:  # tax_tst_umkm_monthly
            revs = [
                rng.choice([160, 180]) * 1_000_000,
                rng.choice([180, 200]) * 1_000_000,
                rng.choice([200, 220]) * 1_000_000,
                rng.choice([160, 180]) * 1_000_000,
            ]
            is_op = True
            res = compute_umkm_pph_final(revs, is_orang_pribadi=True)
            ans = format_idr(res["total_tax"])
            prompt = (
                f"Pengusaha perseorangan {name} pemilik {org} asal {city} menerapkan Beleid Pajak UMKM PP No. 55 Th. 2022 atas omzet empat caturwulan/tahap berurutan: "
                f"Tahap 1 {format_idr(revs[0])}, Tahap 2 {format_idr(revs[1])}, Tahap 3 {format_idr(revs[2])}, serta Tahap 4 {format_idr(revs[3])}. "
                f"Tentukan total setoran PPh Final 0,5% terutang selama satu tahun pajak penuh!"
            )
            think = [
                f"WP Orang Pribadi berhak atas pembebasan PPh Final 0,5% hingga akumulasi omzet Rp500.000.000 setahun (terlampaui pada tahap ke-{res['crossover_period']}).",
                f"Total omzet = {res['total_omzet']}; bagian omzet melebihi Rp500 juta = {res['taxable_omzet']}.",
                f"PPh Final = 0,5% x {res['taxable_omzet']} = {res['total_tax']} ({ans}).",
            ]
            steps = [
                f"Akumulasi omzet setahun mencapai {format_idr(res['total_omzet'])} (melewati batas Rp500 juta pada tahap ke-{res['crossover_period']}).",
                f"Sesuai PP 55/2022, kenakan tarif 0,5% terhadap selisih kena pajak {format_idr(res['taxable_omzet'])} = {ans}.",
            ]
        return {
            "domain": "perpajakan_regulasi",
            "archetype": arch,
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "idr",
            "gold_answer": ans,
            "rubric_keywords": ["55/2022", "500.000.000" if arch == "tax_val_umkm_below500" else "0,5%", ans],
            "response": format_legal_response(think, steps, ans),
            "proof_spec": {"kind": "umkm_pph", "revenues": revs, "is_op": is_op},
        }

    if arch in {"tax_trn_pmk131_mixed", "tax_val_pmk131_luxury", "tax_tst_pmk131_mixed"}:
        if arch == "tax_trn_pmk131_mixed":
            non_mewah = [rng.choice([10, 20, 30, 40, 50]) * 1_000_000]
            has_lux = (idx % 4 != 3)
            mewah = [rng.choice([40, 60, 80, 100]) * 1_000_000] if has_lux else []
            bebas = [rng.choice([5, 10, 15]) * 1_000_000] if has_lux else []
            ask_tot = (idx % 2 == 0) if has_lux else False
            field = "total_tagihan" if ask_tot else "total_ppn"
            res = compute_pmk131_ppn(non_mewah, mewah, bebas)
            ans = format_idr(res[field])
            dpp_nm = (non_mewah[0] * 11) // 12
            subtotal_harga = sum(non_mewah) + sum(mewah) + sum(bebas)
            if has_lux:
                q_part = "total tagihan akhir beserta PPN" if ask_tot else "total seluruh PPN terutang"
                prompt = (
                    f"{org} di {city} menerbitkan transaksi ke {name}: barang umum non-mewah senilai {format_idr(non_mewah[0])}, unit barang kena PPnBM mewah seharga {format_idr(mewah[0])}, dan bahan pangan beras bebas PPN {format_idr(bebas[0])}. "
                    f"Sesuai PMK 131/2024 (non-mewah DPP 11/12 tarif 12%; mewah tarif penuh 12%; pokok 0%), hitung {q_part}!"
                )
                think = [
                    f"Langkah 1 BKP non-mewah: DPP Nilai Lain = (11/12) x {non_mewah[0]} = {dpp_nm}, lalu wajib kalikan tarif 12% sehingga PPN non-mewah = 12% x (11/12) x {non_mewah[0]} = 11% x {non_mewah[0]} = {res['ppn_non_mewah']} (ingat: DPP Nilai Lain bukanlah PPN!).",
                    f"Langkah 2 Barang mewah PPnBM: tarif penuh 12% tanpa 11/12 = 12% x {mewah[0]} = {res['ppn_mewah']}.",
                    f"Langkah 3 Bahan pokok bebas PPN = 0.",
                    f"Total PPN = {res['ppn_non_mewah']} + {res['ppn_mewah']} = {res['total_ppn']}. Total harga barang = {non_mewah[0]} + {mewah[0]} + {bebas[0]} = {subtotal_harga}. Total tagihan akhir = {subtotal_harga} + {res['total_ppn']} = {res['total_tagihan']}.",
                ]
            else:
                prompt = (
                    f"{org} di {city} menjual perangkat komputer kantor (BKP non-mewah) kepada {name} senilai harga jual {format_idr(non_mewah[0])}. "
                    f"Menggunakan rumus DPP Nilai Lain 11/12 dengan tarif 12% sesuai PMK 131/2024, hitung PPN terutang!"
                )
                think = [
                    f"DPP Nilai Lain non-mewah = (11/12) x {non_mewah[0]} = {dpp_nm}.",
                    f"PPN terutang = 12% x DPP = 12% x (11/12) x {non_mewah[0]} = 11% x {non_mewah[0]} = {res['ppn_non_mewah']} ({ans}).",
                ]
            steps = [
                f"Hitung PPN BKP non-mewah (12% × 11/12 = efektif 11%) = {format_idr(res['ppn_non_mewah'])} dan PPN mewah (12%) = {format_idr(res['ppn_mewah'])}.",
                f"Hasil perhitungan sesuai PMK 131/2024 adalah {ans}.",
            ]
        elif arch == "tax_val_pmk131_luxury":
            non_mewah = []
            mewah = [rng.choice([40, 60, 100]) * 1_000_000]
            bebas = [rng.choice([5, 10]) * 1_000_000]
            field = "total_tagihan"
            res = compute_pmk131_ppn(non_mewah, mewah, bebas)
            ans = format_idr(res[field])
            prompt = (
                f"Dalam faktur {org} ({city}) untuk {name}, tercatat 1 unit barang mewah kena PPnBM berharga {format_idr(mewah[0])} serta beras pokok bebas PPN senilai {format_idr(bebas[0])}. "
                f"Berapa total tagihan akhir menurut PMK PPN 2024?"
            )
            think = [
                f"Barang mewah kena PPnBM dikenai PPN penuh 12% x {mewah[0]} = {res['ppn_mewah']}.",
                f"Beras kebutuhan pokok bebas PPN (0%). Total tagihan = {mewah[0]} + {bebas[0]} + {res['ppn_mewah']} = {ans}.",
            ]
            steps = [
                f"Sesuai PMK 131/2024, hitung PPN 12% barang mewah = {format_idr(res['ppn_mewah'])}, dan PPN beras = Rp0.",
                f"Jumlahkan seluruh harga barang plus PPN menghasilkan {ans}.",
            ]
        else:  # tax_tst_pmk131_mixed
            non_mewah = [rng.choice([20, 30, 40]) * 1_000_000]
            mewah = [rng.choice([50, 80, 100]) * 1_000_000]
            bebas = [rng.choice([10, 15]) * 1_000_000]
            ask_total = (idx % 2 == 0)
            field = "total_tagihan" if ask_total else "total_ppn"
            res = compute_pmk131_ppn(non_mewah, mewah, bebas)
            ans = format_idr(res[field])
            target_q = "total nilai tagihan bruto beserta PPN" if ask_total else "total keseluruhan PPN pada faktur"
            prompt = (
                f"Faktur gabungan milik {org} di {city} atas transaksi {name} memuat: BKP non-mewah {format_idr(non_mewah[0])}, barang mewah objek PPnBM {format_idr(mewah[0])}, serta telur pokok bebas PPN {format_idr(bebas[0])}. "
                f"Berdasarkan Ketentuan PPN PMK No. 131 Th. 2024 (DPP Nilai Lain 11/12 non-mewah vs tarif penuh 12% barang mewah), hitung {target_q}!"
            )
            think = [
                f"BKP non-mewah: 12% x (11/12) x {non_mewah[0]} = 11% x {non_mewah[0]} = {res['ppn_non_mewah']}.",
                f"Barang mewah PPnBM: 12% x {mewah[0]} = {res['ppn_mewah']}. Kebutuhan pokok: Rp0.",
                f"Total PPN = {res['total_ppn']}; Total tagihan akhir = {res['total_tagihan']}.",
            ]
            steps = [
                f"Berdasarkan PMK 131/2024, terapkan DPP 11/12 (efektif 11%) pada non-mewah = {format_idr(res['ppn_non_mewah'])} dan 12% pada mewah = {format_idr(res['ppn_mewah'])}.",
                f"Didapatkan {target_q} sebesar {ans}.",
            ]

        return {
            "domain": "perpajakan_regulasi",
            "archetype": arch,
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "idr",
            "gold_answer": ans,
            "rubric_keywords": ["131/2024", "11/12" if non_mewah else "12%", ans],
            "response": format_legal_response(think, steps, ans),
            "proof_spec": {
                "kind": "pmk131_ppn",
                "non_mewah": non_mewah,
                "mewah": mewah,
                "bebas": bebas,
                "field": field,
            },
        }

    if arch in {"tax_trn_pph21_hpp", "tax_tst_pph21_multibracket"}:
        if arch == "tax_trn_pph21_hpp":
            ptkp_st = rng.choice(["TK/0", "TK/1", "K/0", "K/1", "K/2", "K/3"])
            net_inc = rng.choice([180, 260, 320, 360, 400, 440]) * 1_000_000
            show_ptkp_hint = (idx % 3 == 0)
            ptkp_clause = (
                "Memakai PTKP resmi (TK/0=54jt, +4,5jt kawin, +4,5jt per tanggungan maks 3) dan lapisan Pasal 17 UU HPP (5% s.d. 60jt, 15% >60-250jt, 25% >250-500jt)"
                if show_ptkp_hint
                else "Memakai ketentuan PTKP resmi dan lapisan progresif Pasal 17 UU HPP (5% s.d. 60 jt, 15% >60-250 jt, 25% >250-500 jt)"
            )
            prompt = (
                f"Pegawai tetap {name} di {org} ({city}) berstatus {ptkp_st} dengan penghasilan neto setahun {format_idr(net_inc)}. "
                f"{ptkp_clause}, hitung PPh Orang Pribadi terutang setahun!"
            )
        else:
            ptkp_st = rng.choice(["K/2", "K/3", "TK/1"])
            net_inc = rng.choice([340, 380, 420]) * 1_000_000
            prompt = (
                f"Konsultan senior {name} pada {org} asal {city} memiliki status PTKP {ptkp_st} dan membukukan penghasilan neto tahunan tepat {format_idr(net_inc)}. "
                f"Hitung pajak penghasilan tahunan menurut lapisan progresif UU No. 7 Th. 2021 (UU HPP: 5% s.d. 60 jt, 15% hingga 250 jt, serta 25% di atas 250 jt)!"
            )
        res = compute_pph21_hpp_annual(net_inc, ptkp_st)
        ans = format_idr(res["annual_tax_idr"])
        pkp = res["pkp"]
        b1 = min(60_000_000, pkp)
        b2 = max(0, min(250_000_000, pkp) - 60_000_000)
        b3 = max(0, pkp - 250_000_000)
        t1 = (b1 * 5) // 100
        t2 = (b2 * 15) // 100
        t3 = (b3 * 25) // 100
        think = [
            f"Ingat nilai PTKP resmi: TK/0=54.000.000, +4.500.000 status kawin (K/0=58.500.000), +4.500.000 tiap tanggungan maks 3 (TK/1=58.500.000, K/1=63.000.000, K/2=67.500.000, K/3=72.000.000). Jadi PTKP {ptkp_st} = {res['ptkp']}.",
            f"Langkah wajib: kurangi neto dengan PTKP -> PKP = {net_inc} - {res['ptkp']} = {pkp}.",
            f"Lapisan 1 (5% s.d. 60 jt): 5% x {b1} = {t1}.",
            f"Lapisan 2 (15% atas >60-250 jt): 15% x {b2} = {t2}.",
            f"Lapisan 3 (25% atas >250-500 jt): 25% x {b3} = {t3}.",
            f"Total PPh tahunan = {t1} + {t2} + {t3} = {res['annual_tax_idr']} ({ans}).",
        ]
        steps = [
            f"Kurangi penghasilan neto {format_idr(net_inc)} dengan PTKP {ptkp_st} ({format_idr(res['ptkp'])}) -> PKP = {format_idr(res['pkp'])}.",
            f"Hitung lapisan progresif UU HPP Pasal 17 ({format_idr(t1)} + {format_idr(t2)} + {format_idr(t3)}) menghasilkan PPh terutang = {ans}.",
        ]
        return {
            "domain": "perpajakan_regulasi",
            "archetype": arch,
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "idr",
            "gold_answer": ans,
            "rubric_keywords": ["UU HPP", format_idr(res["pkp"]), ans],
            "response": format_legal_response(think, steps, ans),
            "proof_spec": {"kind": "pph21_hpp", "net_income": net_inc, "ptkp_status": ptkp_st},
        }

    if arch == "tax_trn_pph23":
        fee = rng.choice([25, 40, 60, 85, 120]) * 1_000_000
        res = compute_pph23_withholding(fee, 2)
        ans = format_idr(res["tax_idr"])
        prompt = (
            f"{org} di {city} membayar imbalan jasa konsultansi manajemen kepada penyedia ber-NPWP milik {name} sebesar {format_idr(fee)} sebelum PPN. "
            f"Sesuai pemotongan PPh Pasal 23 tarif 2%, berapa PPh 23 yang wajib dipotong?"
        )
        think = [
            "Pasal 23 ayat (1) huruf c UU PPh menetapkan pemotongan 2% atas imbalan jasa teknik, manajemen, dan konsultan bagi wajib pajak ber-NPWP.",
            f"PPh 23 = 2% x {fee} = {res['tax_idr']} ({ans}).",
        ]
        steps = [
            f"Kalikan DPP jasa {format_idr(fee)} dengan tarif PPh Pasal 23 sebesar 2%.",
            f"PPh Pasal 23 yang wajib dipotong = {ans}.",
        ]
        return {
            "domain": "perpajakan_regulasi",
            "archetype": arch,
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "idr",
            "gold_answer": ans,
            "rubric_keywords": ["Pasal 23", "2%", ans],
            "response": format_legal_response(think, steps, ans),
            "proof_spec": {"kind": "pph23", "fee": fee, "withholding_pct": 2},
        }

    if arch == "tax_trn_invoice_ppn_pph23":
        dpp = rng.choice([20, 40, 60, 80, 120]) * 1_000_000
        ppn_res = compute_pmk131_ppn([dpp], [], [])
        pph_res = compute_pph23_withholding(dpp, 2)
        net_pay = dpp + ppn_res["total_ppn"] - pph_res["tax_idr"]
        ans = format_idr(net_pay)
        prompt = (
            f"{org} di {city} membayar tagihan jasa konsultan PKP ber-NPWP milik {name} dengan nilai kontrak bruto {format_idr(dpp)}, "
            f"ditambah PPN 11% PMK 131/2024 dan dipotong PPh 23 tarif dua persen atas nilai kontrak tersebut. Berapa kas neto yang dibayarkan ke vendor?"
        )
        think = [
            f"DPP jasa = {dpp}. PPN PMK 131/2024 (11%) = {ppn_res['total_ppn']}.",
            f"Potongan PPh Pasal 23 (2% dari DPP) = {pph_res['tax_idr']}.",
            f"Kas neto = {dpp} + {ppn_res['total_ppn']} - {pph_res['tax_idr']} = {net_pay} ({ans}).",
        ]
        steps = [
            f"Tambahkan PPN 11% ({format_idr(ppn_res['total_ppn'])}) dan kurangi PPh 23 2% ({format_idr(pph_res['tax_idr'])}) terhadap DPP {format_idr(dpp)}.",
            f"Kas neto yang diterima vendor adalah {ans}.",
        ]
        return {
            "domain": "perpajakan_regulasi",
            "archetype": arch,
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "idr",
            "gold_answer": ans,
            "rubric_keywords": ["131/2024", "Pasal 23", ans],
            "response": format_legal_response(think, steps, ans),
            "proof_spec": {"kind": "combined_invoice_pph23", "dpp": dpp, "withholding_pct": 2},
        }

    # tax_tst_invoice_ppn_pph23: gross dpp + 11% PPN (PMK 131/2024) - 2% PPh 23 withholding = net cash transferred!
    dpp = rng.choice([30, 50, 75, 100]) * 1_000_000
    ppn_res = compute_pmk131_ppn([dpp], [], [])
    pph_res = compute_pph23_withholding(dpp, 2)
    net_pay = dpp + ppn_res["total_ppn"] - pph_res["tax_idr"]
    ans = format_idr(net_pay)
    prompt = (
        f"{org} di {city} menggunakan jasa audit sistem teknologi dari vendor PKP ber-NPWP pimpinan {name} dengan nilai kontrak jasa (DPP) {format_idr(dpp)}. "
        f"Pembayaran memperhitungkan tambahan PPN jasa non-mewah menurut PMK No. 131 Th. 2024 (efektif 11%) dikurangi pemotongan PPh Pasal 23 sebesar 2% dari DPP jasa. "
        f"Berapa uang tunai bersih yang ditransfer kepada vendor?"
    )
    think = [
        f"DPP jasa = {dpp}.",
        f"PPN PMK 131/2024 (12% x 11/12 = 11%) = 11% x {dpp} = {ppn_res['total_ppn']}.",
        f"Potongan PPh Pasal 23 = 2% x {dpp} = {pph_res['tax_idr']}.",
        f"Kas bersih ditransfer = {dpp} + {ppn_res['total_ppn']} - {pph_res['tax_idr']} = {net_pay} ({ans}).",
    ]
    steps = [
        f"Tambahkan PPN PMK 131/2024 (11%): {format_idr(ppn_res['total_ppn'])}, sehingga tagihan bruto = {format_idr(dpp + ppn_res['total_ppn'])}.",
        f"Kurangi potongan PPh 23 (2% dari DPP): {format_idr(pph_res['tax_idr'])}, menghasilkan kas bersih {ans}.",
    ]
    return {
        "domain": "perpajakan_regulasi",
        "archetype": arch,
        "entities": [name, city, org],
        "question": prompt,
        "answer_type": "idr",
        "gold_answer": ans,
        "rubric_keywords": ["131/2024", "Pasal 23", ans],
        "response": format_legal_response(think, steps, ans),
        "proof_spec": {"kind": "combined_invoice_pph23", "dpp": dpp, "withholding_pct": 2},
    }


def build_civil_consumer_sample(split: str, idx: int, rng: random.Random) -> dict[str, Any]:
    """Generate KUHPerdata & UU 8/1999 Perlindungan Konsumen legal reasoning sample."""
    name = rng.choice(SPLIT_NAMES[split])
    city = rng.choice(SPLIT_CITIES[split])
    org = rng.choice(SPLIT_ORGS[split])

    if split == "validation" and idx % 4 == 3:
        # Quantitative UUPK Pasal 62 fine cap (Rp2.000.000.000) or Pasal 19 7-day refund window
        ans = "Rp2.000.000.000"
        prompt = (
            f"Pelaku usaha {org} di {city} terbukti melanggar larangan pencantuman klausula baku terhadap konsumen {name} sehingga dikenai pidana denda maksimum Pasal 62 ayat (1) UU Konsumen 1999. "
            f"Berapa plafon maksimal denda pidana dalam Rupiah?"
        )
        think = [
            "Pasal 62 ayat (1) UU 8/1999 (UUPK) mengancam pelanggaran Pasal 8, 9, 10, 13(2), 15, 17(1a-c,2), dan 18 dengan pidana penjara paling lama 5 tahun atau pidana denda paling banyak Rp2.000.000.000.",
            "Jadi plafon denda pidana maksimum ialah Rp2.000.000.000.",
        ]
        steps = [
            "Rujuk Pasal 62 ayat (1) UU 8/1999 atas pelanggaran ketentuan klausula baku Pasal 18.",
            "Batas maksimal pidana denda adalah Rp2.000.000.000.",
        ]
        return {
            "domain": "perdata_kontrak_konsumen",
            "archetype": "civ_val_uupk62_fine",
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "idr",
            "gold_answer": ans,
            "rubric_keywords": ["Pasal 62", "2.000.000.000", "8/1999"],
            "response": format_legal_response(think, steps, ans),
            "proof_spec": {"kind": "kuhp_fine", "category": 6, "is_corporate": False, "multiplier": 1},
        }

    if split == "test" and idx % 5 == 4:
        # Pasal 19 ayat (3) UU 8/1999: 7-day statutory compensation deadline
        ans = "7"
        prompt = (
            f"Pelanggan {name} di {city} resmi menuntut penggantian uang atas produk cacat yang dijual {org}. "
            f"Menurut Pasal 19 ayat (3) Regulasi Konsumen UU No. 8 Th. 1999, paling lama berapa hari setelah tanggal transaksi pemberian ganti rugi wajib dilaksanakan?"
        )
        think = [
            "Pasal 19 ayat (3) UU 8/1999 mewajibkan pemberian ganti rugi dilaksanakan dalam tenggang waktu 7 (tujuh) hari setelah tanggal transaksi.",
            "Angka hari batas tenggat adalah 7 hari.",
        ]
        steps = [
            "Terapkan ketentuan Pasal 19 ayat (3) UU 8/1999 tentang batas waktu pelaksanaan ganti rugi konsumen.",
            "Tenggang waktu wajibnya adalah 7 hari.",
        ]
        return {
            "domain": "perdata_kontrak_konsumen",
            "archetype": "civ_tst_uupk19_7days",
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "number",
            "gold_answer": ans,
            "rubric_keywords": ["Pasal 19", "7", "8/1999"],
            "response": format_legal_response(think, steps, ans),
            "proof_spec": {"kind": "int_rule", "expected_int": 7},
        }

    rules = CIVIL_CONSUMER_RULES[split]
    rule = rules[idx % len(rules)]
    stem = str(rule["stem"]).format(name=name, city=city, org=org)
    opts, corr = _shuffle_options(rng, dict(rule["options"]), str(rule["correct"]))  # type: ignore[arg-type]
    prompt = _render_mc_prompt(stem, opts, _mc_closing(split))
    reason = str(rule["reason"])
    think = [
        f"Analisis keperdataan & perlindungan konsumen: {rule['topic']}.",
        f"Para pihak di {city}: {name} dan {org}.",
        reason,
        f"Maka opsi paling tepat adalah {corr}.",
    ]
    steps = [reason, f"Pilihan hukum yang sah adalah opsi {corr}."]
    return {
        "domain": "perdata_kontrak_konsumen",
        "archetype": f"civ_{split}_{rule['rule_id']}",
        "entities": [name, city, org],
        "question": prompt,
        "answer_type": "option",
        "gold_answer": corr,
        "rubric_keywords": list(rule["keywords"]) + [corr],  # type: ignore[arg-type]
        "response": format_legal_response(think, steps, corr),
        "proof_spec": {"kind": "option_rule", "correct_option": corr},
    }
