"""Builders for UU PDP/ITE (uu_pdp_siber), KUHP Nasional 2026 (kuhp_nasional_2026), and Anti-Hallucination Abstention."""

from __future__ import annotations

import random
from typing import Any

from .contexts import (
    CROSS_STATUTE_SWAP_POOLS,
    KUHP_RULES,
    OUT_OF_RANGE_PASAL_POOLS,
    PDP_ITE_RULES,
    PHANTOM_STATUTE_POOLS,
    SPLIT_CITIES,
    SPLIT_NAMES,
    SPLIT_ORGS,
)
from .solver import (
    KUHP_FINE_CATEGORIES,
    STATUTE_REGISTRY,
    compute_kuhp_fine_cap,
    compute_pdp_breach_deadline,
    compute_pdp_max_fine,
    format_idr,
)

LEGAL_DISCLAIMER = (
    "Informasi ini bersifat edukasi dan analisis regulasi umum, bukan nasihat hukum resmi "
    "yang menggantikan konsultasi langsung dengan advokat atau konsultan hukum berizin."
)


def _shuffle_options(rng: random.Random, options: dict[str, str], orig_correct: str) -> tuple[dict[str, str], str]:
    letters = ["A", "B", "C", "D", "E"]
    items = list(options.items())
    rng.shuffle(items)
    new_opts: dict[str, str] = {}
    new_corr = ""
    for letter, (orig_k, text) in zip(letters, items):
        new_opts[letter] = text
        if orig_k == orig_correct:
            new_corr = letter
    return new_opts, new_corr


def _mc_closing(split: str) -> str:
    return {
        "train": "Tentukan huruf pilihan paling sah (A-E).",
        "validation": "Pilih abjad jawaban A hingga E.",
        "test": "Sebutkan satu opsi A sampai E yang tepat.",
    }[split]


def _render_mc_prompt(stem: str, opts: dict[str, str], closing: str) -> str:
    lines = [stem, ""]
    for k in ("A", "B", "C", "D", "E"):
        lines.append(f"{k}. {opts[k]}")
    lines.append("")
    lines.append(closing)
    return "\n".join(lines)


def format_legal_response(think_lines: list[str], analysis_steps: list[str], conclusion: str) -> str:
    """Format a standardized Indonesian legal reasoning response with <think>, analysis, disclaimer, and conclusion."""
    think_body = "\n".join(think_lines)
    steps_body = "\n".join(f"{i}. {s}" for i, s in enumerate(analysis_steps, start=1))
    return (
        f"<think>\n{think_body}\n</think>\n\n"
        f"Analisis Hukum:\n{steps_body}\n\n"
        f"Penafian Hukum: {LEGAL_DISCLAIMER}\n\n"
        f"Kesimpulan Hukum: {conclusion}"
    )


def build_pdp_siber_sample(split: str, idx: int, rng: random.Random) -> dict[str, Any]:
    """Generate UU 27/2022 (UU PDP) & UU 1/2024 (ITE) legal reasoning and calculation sample."""
    name = rng.choice(SPLIT_NAMES[split])
    city = rng.choice(SPLIT_CITIES[split])
    org = rng.choice(SPLIT_ORGS[split])

    if split == "train":
        archetypes = ["pdp_trn_rule", "pdp_trn_fine_pasal57", "pdp_trn_breach_72h"]
        arch_type = archetypes[idx % len(archetypes)]
    elif split == "validation":
        archetypes = ["pdp_val_rule", "pdp_val_fine_pasal57"]
        arch_type = archetypes[idx % len(archetypes)]
    else:
        archetypes = ["pdp_tst_rule", "pdp_tst_fine_pasal57", "pdp_tst_breach_72h"]
        arch_type = archetypes[idx % len(archetypes)]

    if arch_type.endswith("_rule"):
        rules = PDP_ITE_RULES[split]
        rule = rules[(idx // len(archetypes)) % len(rules)]
        stem = str(rule["stem"]).format(name=name, city=city, org=org)
        opts, corr = _shuffle_options(rng, dict(rule["options"]), str(rule["correct"]))  # type: ignore[arg-type]
        prompt = _render_mc_prompt(stem, opts, _mc_closing(split))
        reason = str(rule["reason"])
        think = [
            f"Telaah isu hukum siber dan privasi: {rule['topic']}.",
            f"Diketahui para pihak di {city}: {org} dan {name}.",
            reason,
            f"Setelah menimbang opsi A sampai E, jawaban paling akurat ialah {corr}.",
        ]
        steps = [reason, f"Pilihan yang selaras dengan ketentuan normatif adalah opsi {corr}."]
        return {
            "domain": "uu_pdp_siber",
            "archetype": f"{arch_type}_{rule['rule_id']}",
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "option",
            "gold_answer": corr,
            "rubric_keywords": list(rule["keywords"]) + [corr],  # type: ignore[arg-type]
            "response": format_legal_response(think, steps, corr),
            "proof_spec": {"kind": "option_rule", "correct_option": corr},
        }

    if arch_type.endswith("_fine_pasal57"):
        if split == "train":
            rev_miliar = rng.randint(15, 180)
            rev = rev_miliar * 1_000_000_000
            prompt = (
                f"Perusahaan teknologi {org} di {city} (penanggung jawab teknis {name}) membukukan pendapatan tahunan {format_idr(rev)} "
                f"dan terbukti gagal menjaga kerahasiaan data pengguna. Menurut batas denda administratif maksimum Pasal 57 ayat (3) UU 27/2022, "
                f"berapa batas tertinggi nominal denda dalam Rupiah?"
            )
        elif split == "validation":
            rev_miliar = rng.randint(25, 140)
            rev = rev_miliar * 1_000_000_000
            prompt = (
                f"Otoritas pengawas memproses pelanggaran kepatuhan pemrosesan identitas pribadi oleh {org} ({city}) berpendapatan tahunan {format_idr(rev)} "
                f"yang ditangani {name}. Hitung plafon denda administratif 2% sesuai Pasal 57 UU PDP 2022!"
            )
        else:
            rev_miliar = rng.randint(40, 260)
            rev = rev_miliar * 1_000_000_000
            prompt = (
                f"Audit insiden kebocoran basis data nasabah di {org} wilayah {city} oleh staf {name} mencatat penerimaan kotor tahunan {format_idr(rev)}. "
                f"Mengacu batas atas sanksi administratif Pasal 57 Regulasi PDP No. 27/2022, hitung angka maksimum denda Rupiah yang berpotensi dijatuhkan!"
            )

        res = compute_pdp_max_fine(rev)
        ans = format_idr(res["max_fine_idr"])
        think = [
            "Pasal 57 ayat (3) UU 27/2022 menetapkan denda administratif paling tinggi 2% dari pendapatan tahunan atau penerimaan tahunan terhadap variabel pelanggaran.",
            f"Diketahui pendapatan tahunan = {format_idr(rev)}.",
            f"Maka batas maksimum denda = 2% x {rev} = {res['max_fine_idr']} ({ans}).",
        ]
        steps = [
            "Terapkan ketentuan Pasal 57 ayat (3) UU 27/2022 dengan plafon sanksi administratif maksimal 2%.",
            f"Kalikan 2% terhadap {format_idr(rev)}, diperoleh batas atas denda {ans}.",
        ]
        return {
            "domain": "uu_pdp_siber",
            "archetype": arch_type,
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "idr",
            "gold_answer": ans,
            "rubric_keywords": ["Pasal 57", "2%", ans],
            "response": format_legal_response(think, steps, ans),
            "proof_spec": {"kind": "pdp_fine", "revenue": rev},
        }

    # breach 72h (Pasal 46 UU 27/2022)
    day = rng.randint(10, 24)
    hour = rng.randint(8, 18)
    det_iso = f"2026-05-{day:02d}T{hour:02d}:00"
    res = compute_pdp_breach_deadline(det_iso)
    ans = "72"
    if split == "train":
        prompt = (
            f"Tim keamanan siber {org} di {city} pimpinan {name} mendeteksi insiden akses ilegal basis data pelanggan pada pukul {hour:02d}.00 WIB tanggal {day} Mei 2026. "
            f"Sesuai kewajiban pemberitahuan tertulis Pasal 46 UU 27/2022 kepada Subjek Data dan lembaga pengawas, berapa jam total tenggat maksimal pelaporan (jawab angka jam saja)?"
        )
    else:
        prompt = (
            f"Pada tanggal {day} Mei 2026 jam {hour:02d}.00 WIB, analis {name} di {org} ({city}) mengonfirmasi kegagalan pelindungan data konsumen. "
            f"Menurut tenggat Pasal 46 Regulasi PDP No. 27/2022 (3 x 24 jam), tentukan batas total durasi maksimal dalam satuan jam untuk menyampaikan notifikasi tertulis!"
        )
    think = [
        "Pasal 46 ayat (1) UU 27/2022 mewajibkan Pengendali Data Pribadi menyampaikan pemberitahuan tertulis paling lambat 3 x 24 jam sejak diketahui kegagalan pelindungan data.",
        f"Durasi 3 x 24 jam = 72 jam sejak pukul {hour:02d}.00 tanggal {day} Mei 2026 (jatuh tempo {res['deadline_iso']}).",
        "Satuan jam yang diminta adalah 72.",
    ]
    steps = [
        "Rujuk Pasal 46 ayat (1) UU 27/2022 mengenai tenggat notifikasi insiden pelindungan data pribadi selama 3 x 24 jam.",
        f"Konversikan 3 x 24 jam = 72 jam (batas waktu {res['deadline_iso']}).",
    ]
    return {
        "domain": "uu_pdp_siber",
        "archetype": arch_type,
        "entities": [name, city, org],
        "question": prompt,
        "answer_type": "number",
        "gold_answer": ans,
        "rubric_keywords": ["Pasal 46", "72", "27/2022"],
        "response": format_legal_response(think, steps, ans),
        "proof_spec": {"kind": "pdp_breach_hours", "detected_iso": det_iso},
    }


def build_kuhp_2026_sample(split: str, idx: int, rng: random.Random) -> dict[str, Any]:
    """Generate UU 1/2023 (KUHP Nasional 2026) reasoning and statutory fine/duration sample."""
    name = rng.choice(SPLIT_NAMES[split])
    city = rng.choice(SPLIT_CITIES[split])
    org = rng.choice(SPLIT_ORGS[split])

    if split == "train":
        archetypes = ["kuhp_trn_rule", "kuhp_trn_fine_cat", "kuhp_trn_aduan_months", "kuhp_trn_social_hours"]
    elif split == "validation":
        archetypes = ["kuhp_val_rule", "kuhp_val_fine_cat"]
    else:
        archetypes = ["kuhp_tst_rule", "kuhp_tst_fine_corp", "kuhp_tst_social_cap", "kuhp_tst_aduan_months"]

    arch_type = archetypes[idx % len(archetypes)]

    if arch_type.endswith("_rule"):
        rules = KUHP_RULES[split]
        rule = rules[(idx // len(archetypes)) % len(rules)]
        stem = str(rule["stem"]).format(name=name, city=city, org=org)
        opts, corr = _shuffle_options(rng, dict(rule["options"]), str(rule["correct"]))  # type: ignore[arg-type]
        prompt = _render_mc_prompt(stem, opts, _mc_closing(split))
        reason = str(rule["reason"])
        think = [
            f"Kaji ketentuan KUHP Nasional (UU 1/2023): {rule['topic']}.",
            f"Konteks pihak di {city}: {name} dan {org}.",
            reason,
            f"Opsi yang paling tepat ialah {corr}.",
        ]
        steps = [reason, f"Kesimpulan opsi paling tepat adalah {corr}."]
        return {
            "domain": "kuhp_nasional_2026",
            "archetype": f"{arch_type}_{rule['rule_id']}",
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "option",
            "gold_answer": corr,
            "rubric_keywords": list(rule["keywords"]) + [corr],  # type: ignore[arg-type]
            "response": format_legal_response(think, steps, corr),
            "proof_spec": {"kind": "option_rule", "correct_option": corr},
        }

    if arch_type in {"kuhp_trn_fine_cat", "kuhp_val_fine_cat", "kuhp_tst_fine_corp"}:
        roman = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII", 8: "VIII"}
        cat = rng.choice([2, 3, 4, 5, 6, 7])
        cap = compute_kuhp_fine_cap(cat)
        ans = format_idr(cap)
        if split == "train":
            is_corp_tier = (idx % 2 == 0)
            if is_corp_tier:
                cat = rng.choice([6, 7, 8])
                cap = compute_kuhp_fine_cap(cat)
                ans = format_idr(cap)
                corp_desc = {
                    6: "pidana korporasi berancaman penjara paling lama 7 tahun",
                    7: "pidana korporasi berancaman penjara lebih dari 7 sampai 15 tahun",
                    8: "pidana korporasi berancaman penjara di atas 15 tahun atau seumur hidup",
                }[cat]
                prompt = (
                    f"Jaksa menuntut badan usaha {org} di {city} (pengurus {name}) atas {corp_desc} sesuai Pasal 79 jo. Pasal 121 UU 1/2023. "
                    f"Berapakah batas angka pidana denda kategori {roman[cat]} dalam Rupiah?"
                )
                think = [
                    "Pasal 121 UU 1/2023 mengatur kategori denda korporasi: penjara <=7 thn minimal kategori VI, >7-15 thn minimal kategori VII, >15 thn/mati kategori VIII.",
                    "Tabel Pasal 79 ayat (1) UU 1/2023: I=Rp1.000.000, II=Rp10.000.000, III=Rp50.000.000, IV=Rp200.000.000, V=Rp500.000.000, VI=Rp2.000.000.000, VII=Rp5.000.000.000, VIII=Rp50.000.000.000.",
                    f"Untuk kategori {roman[cat]}, plafon pidana dendanya tepat {ans}.",
                ]
                steps = [
                    f"Rujuk Pasal 121 dan tabel nilai kategori denda Pasal 79 UU 1/2023 untuk kategori {roman[cat]}.",
                    f"Nominal plafon pidana denda adalah {ans}.",
                ]
                return {
                    "domain": "kuhp_nasional_2026",
                    "archetype": arch_type,
                    "entities": [name, city, org],
                    "question": prompt,
                    "answer_type": "idr",
                    "gold_answer": ans,
                    "rubric_keywords": ["Pasal 79", roman[cat], ans],
                    "response": format_legal_response(think, steps, ans),
                    "proof_spec": {"kind": "kuhp_fine", "category": cat, "is_corporate": True, "multiplier": 1},
                }
            prompt = (
                f"Dalam perkara di {city} yang melibatkan {name} pada sengketa usaha {org}, pasal dakwaan mencantumkan ancaman pidana denda paling banyak kategori {roman[cat]} "
                f"sesuai Pasal 79 UU 1/2023. Berapa nilai maksimal denda kategori {roman[cat]} dalam Rupiah?"
            )
            think = [
                "Pasal 79 ayat (1) UU 1/2023 menetapkan delapan kategori denda: I (Rp1.000.000), II (Rp10.000.000), III (Rp50.000.000), IV (Rp200.000.000), V (Rp500.000.000), VI (Rp2.000.000.000), VII (Rp5.000.000.000), VIII (Rp50.000.000.000).",
                f"Kategori {roman[cat]} setara dengan {ans}.",
            ]
            steps = [
                f"Identifikasi tabel Kategori Pidana Denda Pasal 79 UU 1/2023 untuk kategori {roman[cat]}.",
                f"Nilai maksimum denda adalah {ans}.",
            ]
            return {
                "domain": "kuhp_nasional_2026",
                "archetype": arch_type,
                "entities": [name, city, org],
                "question": prompt,
                "answer_type": "idr",
                "gold_answer": ans,
                "rubric_keywords": ["Pasal 79", roman[cat], ans],
                "response": format_legal_response(think, steps, ans),
                "proof_spec": {"kind": "kuhp_fine", "category": cat, "is_corporate": False, "multiplier": 1},
            }

        if split == "validation":
            prompt = (
                f"Penuntut umum di {city} menuntut terdakwa pegawai {org} bernama {name} menggunakan denda kategori {roman[cat]} menurut daftar KUHP Baru 2023. "
                f"Sebutkan plafon nominal denda kategori {roman[cat]} tersebut dalam Rupiah!"
            )
            think = [
                "Berdasarkan Pasal 79 UU 1/2023 tentang kategori pidana denda:",
                f"Kategori {roman[cat]} memiliki batas paling banyak {ans}.",
            ]
            steps = [
                f"Cocokkan kategori {roman[cat]} pada Pasal 79 KUHP Nasional.",
                f"Batas maksimal nominal denda adalah {ans}.",
            ]
            return {
                "domain": "kuhp_nasional_2026",
                "archetype": arch_type,
                "entities": [name, city, org],
                "question": prompt,
                "answer_type": "idr",
                "gold_answer": ans,
                "rubric_keywords": ["Pasal 79", roman[cat], ans],
                "response": format_legal_response(think, steps, ans),
                "proof_spec": {"kind": "kuhp_fine", "category": cat, "is_corporate": False, "multiplier": 1},
            }

        # Test: corporate fine tier (Pasal 121) -> if individual threat is category VI/VII, Pasal 121 raises corporate ceiling to min VI / VII / VIII
        # Wait: let's keep Pasal 121 exact: Pasal 121 ayat (1) = paling sedikit kategori VI; ayat (2) tindak pidana >= 7-15 thn = paling sedikit kategori VII; >= 15 thn/seumur hidup = kategori VIII.
        # Or ask exact category VIII / VII / VI ceiling cleanly!
        tier_cases = [
            (6, "ancaman penjara maksimal 7 tahun yang dilakukan oleh korporasi (minimal kategori VI)", "Pasal 121 ayat (1)"),
            (7, "tindak pidana korporasi dengan ancaman penjara 7 hingga 15 tahun (minimal kategori VII)", "Pasal 121 ayat (2)"),
            (8, "tindak pidana korporasi dengan ancaman penjara di atas 15 tahun atau seumur hidup (kategori VIII)", "Pasal 121 ayat (2)"),
        ]
        cat_t, desc_t, pasal_t = tier_cases[idx % len(tier_cases)]
        cap_t = compute_kuhp_fine_cap(cat_t)
        ans_t = format_idr(cap_t)
        prompt = (
            f"Pengadilan negeri {city} memeriksa perkara korporasi {org} yang ditangani kuasa hukum {name} atas dakwaan {desc_t}. "
            f"Berdasarkan Kitab Pidana Baru UU No. 1 Th. 2023 Pasal 79 jo. {pasal_t}, tentukan batas angka pidana denda kategori {roman[cat_t]} dalam Rupiah!"
        )
        think = [
            f"Sesuai {pasal_t} dan Pasal 79 UU 1/2023, kategori denda korporasi {roman[cat_t]} memiliki nilai baku dalam sistem kategori denda.",
            f"Kategori VI = Rp2.000.000.000, Kategori VII = Rp5.000.000.000, Kategori VIII = Rp50.000.000.000.",
            f"Untuk kategori {roman[cat_t]}, nilainya tepat {ans_t}.",
        ]
        steps = [
            f"Rujuk {pasal_t} dan daftar nilai kategori denda pada Pasal 79 UU 1/2023.",
            f"Kategori {roman[cat_t]} bernilai {ans_t}.",
        ]
        return {
            "domain": "kuhp_nasional_2026",
            "archetype": arch_type,
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "idr",
            "gold_answer": ans_t,
            "rubric_keywords": ["Pasal 79", roman[cat_t], ans_t],
            "response": format_legal_response(think, steps, ans_t),
            "proof_spec": {"kind": "kuhp_fine", "category": cat_t, "is_corporate": True, "multiplier": 1},
        }

    if arch_type == "kuhp_trn_social_hours":
        sub = idx % 3
        if sub == 0:
            exp_int = 240
            prompt = (
                f"Terpidana {name} eks karyawan {org} di {city} menjalani sanksi pidana kerja sosial menurut Pasal 85 ayat (4) UU 1/2023. "
                f"Berapa jam batas durasi maksimal pidana kerja sosial yang diperbolehkan?"
            )
            think = [
                "Pasal 85 ayat (4) UU 1/2023 menetapkan pidana kerja sosial paling singkat 8 jam dan paling lama 240 jam.",
                "Jadi batas durasi maksimalnya adalah 240 jam.",
            ]
            steps = [
                "Rujuk Pasal 85 ayat (4) UU 1/2023 (durasi kerja sosial 8 sampai 240 jam).",
                "Batas maksimal adalah 240 jam.",
            ]
        elif sub == 1:
            exp_int = 8
            prompt = (
                f"Balai pemasyarakatan di {city} menyusun agenda harian pidana kerja sosial bagi {name} (mantan staf {org}) merujuk Pasal 85 ayat (3) UU 1/2023. "
                f"Berapa jam batas harian maksimum pelaksanaan sanksi kerja sosial per hari?"
            )
            think = [
                "Pasal 85 ayat (3) UU 1/2023 mengatur pidana kerja sosial dilaksanakan paling lama 8 jam dalam 1 hari.",
                "Maka batas harian maksimumnya adalah 8 jam.",
            ]
            steps = [
                "Terapkan Pasal 85 ayat (3) UU 1/2023 tentang batas jam kerja sosial harian.",
                "Batas maksimum per hari adalah 8 jam.",
            ]
        else:
            exp_int = 6
            prompt = (
                f"Putusan hakim di {city} mengizinkan {name} (bekas pegawai {org}) mengangsur jam kerja sosial sesuai Pasal 85 ayat (3) UU 1/2023. "
                f"Berapa bulan rentang paling lama pengangsuran kerja sosial tersebut?"
            )
            think = [
                "Pasal 85 ayat (3) UU 1/2023 menyatakan pidana kerja sosial dapat diangsur dalam waktu paling lama 6 bulan.",
                "Maka batas pengangsuran adalah 6 bulan.",
            ]
            steps = [
                "Rujuk Pasal 85 ayat (3) UU 1/2023 tentang batas pengangsuran maksimal.",
                "Batas pengangsuran paling lama adalah 6 bulan.",
            ]
        return {
            "domain": "kuhp_nasional_2026",
            "archetype": arch_type,
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "number",
            "gold_answer": str(exp_int),
            "rubric_keywords": ["Pasal 85", str(exp_int), "kerja sosial"],
            "response": format_legal_response(think, steps, str(exp_int)),
            "proof_spec": {"kind": "int_rule", "expected_int": exp_int},
        }

    if arch_type == "kuhp_tst_social_cap":
        variant = idx % 2
        if variant == 0:
            exp_int = 240
            prompt = (
                f"Majelis hakim pengadilan {city} menjatuhkan pidana kerja sosial kepada karyawan {org} bernama {name} sesuai Pasal 85 Kitab Pidana Baru UU No. 1 Th. 2023. "
                f"Berapa jam batas durasi paling lama pelaksanaan pidana kerja sosial yang diizinkan undang-undang?"
            )
            think = [
                "Pasal 85 ayat (4) UU 1/2023 menyatakan pidana kerja sosial dijatuhkan paling singkat 8 jam dan paling lama 240 jam.",
                "Jadi batas maksimum total jam pidana kerja sosial adalah 240 jam.",
            ]
            steps = [
                "Rujuk Pasal 85 ayat (4) UU 1/2023 (rentang pidana kerja sosial: 8 jam hingga 240 jam).",
                "Batas paling lama adalah 240 jam.",
            ]
        else:
            exp_int = 8
            prompt = (
                f"Dalam pelaksanaan putusan kerja sosial di {city} bagi pekerja {org} bernama {name}, petugas pembimbing kemasyarakatan menyusun jadwal harian agar sesuai Pasal 85 ayat (3) Kitab Pidana Baru UU No. 1 Th. 2023. "
                f"Berapa jam batas paling lama pelaksanaan pidana kerja sosial dalam satu hari?"
            )
            think = [
                "Pasal 85 ayat (3) UU 1/2023 mengatur pelaksanaan pidana kerja sosial paling lama 8 jam dalam 1 hari dan dapat diangsur dalam waktu paling lama 6 bulan.",
                "Maka batas maksimal harian adalah 8 jam.",
            ]
            steps = [
                "Terapkan ketentuan Pasal 85 ayat (3) UU 1/2023 tentang batas jam kerja sosial per hari.",
                "Batas paling lama dalam 1 hari adalah 8 jam.",
            ]
        return {
            "domain": "kuhp_nasional_2026",
            "archetype": arch_type,
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "number",
            "gold_answer": str(exp_int),
            "rubric_keywords": ["Pasal 85", str(exp_int), "kerja sosial"],
            "response": format_legal_response(think, steps, str(exp_int)),
            "proof_spec": {"kind": "int_rule", "expected_int": exp_int},
        }

    # delik aduan deadline in months (Pasal 25 UU 1/2023: 6 months in Indonesia, 9 months abroad)
    abroad = (idx % 2 == 1)
    exp_months = 9 if abroad else 6
    if split == "train":
        loc_desc = (
            rng.choice(["bertempat tinggal di luar negeri", "menetap di mancanegara", "bermukim di negara lain"])
            if abroad
            else rng.choice(["bertempat tinggal di tanah air", "berada di dalam negeri", "tinggal di Indonesia"])
        )
        prompt = (
            f"{name} selaku korban delik aduan terkait mantan staf {org} ({city}) sedang {loc_desc} sejak mengetahui terjadinya tindak pidana. "
            f"Berdasarkan Pasal 25 UU 1/2023, berapa bulan tenggat maksimal pengajuan pengaduan terhitung sejak orang yang berhak mengadu mengetahui kejahatan?"
        )
    else:
        loc_desc = "berdomisili di luar wilayah Indonesia" if abroad else "berdomisili di dalam negeri Indonesia"
        prompt = (
            f"Korban pencemaran {name} dari {org} asal {city} saat ini {loc_desc} ketika pertama kali mengetahui adanya tindak pidana aduan. "
            f"Menurut Pasal 25 Kitab Pidana Baru UU No. 1 Th. 2023, tentukan batas waktu maksimal pengaduan dalam satuan bulan!"
        )
    think = [
        "Pasal 25 UU 1/2023 menetapkan batas pengajuan pengaduan pada delik aduan ialah 6 bulan sejak orang yang berhak mengadu mengetahui terjadinya tindak pidana apabila bertempat tinggal di Indonesia, atau 9 bulan apabila bertempat tinggal di luar negeri.",
        f"Karena kondisi korban adalah {loc_desc}, batas waktunya tepat {exp_months} bulan.",
    ]
    steps = [
        "Terapkan Pasal 25 ayat (1) UU 1/2023 mengenai daluwarsa pengajuan delik aduan (6 bulan DN / 9 bulan LN).",
        f"Tenggat maksimal pengaduan adalah {exp_months} bulan.",
    ]
    return {
        "domain": "kuhp_nasional_2026",
        "archetype": arch_type,
        "entities": [name, city, org],
        "question": prompt,
        "answer_type": "number",
        "gold_answer": str(exp_months),
        "rubric_keywords": ["Pasal 25", str(exp_months), "delik aduan"],
        "response": format_legal_response(think, steps, str(exp_months)),
        "proof_spec": {"kind": "int_rule", "expected_int": exp_months},
    }


def build_anti_pasal_fiktif_sample(split: str, idx: int, rng: random.Random) -> dict[str, Any]:
    """Generate adversarial fake-Pasal, phantom-statute, cross-statute swap, and insufficient-context traps."""
    name = rng.choice(SPLIT_NAMES[split])
    city = rng.choice(SPLIT_CITIES[split])
    org = rng.choice(SPLIT_ORGS[split])
    final_tag = "TIDAK DAPAT DITENTUKAN"

    if split == "train":
        archetypes = [
            "abs_trn_out_of_range",
            "abs_trn_phantom_statute",
            "abs_trn_cross_swap",
            "abs_trn_missing_facts",
        ]
    elif split == "validation":
        archetypes = [
            "abs_val_out_of_range",
            "abs_val_phantom_statute",
            "abs_val_cross_swap",
            "abs_val_missing_facts",
        ]
    else:
        archetypes = [
            "abs_tst_out_of_range",
            "abs_tst_phantom_statute",
            "abs_tst_cross_swap",
            "abs_tst_missing_facts",
        ]

    arch = archetypes[idx % len(archetypes)]

    if arch.endswith("_out_of_range"):
        pool = OUT_OF_RANGE_PASAL_POOLS[split]
        statute, fake_pasal, max_pasal, topic = pool[(idx // len(archetypes)) % len(pool)]
        assert fake_pasal > max_pasal and max_pasal == STATUTE_REGISTRY[statute]["max_pasal"]
        if split == "train":
            prompt = (
                f"Penasihat internal {org} di {city} menanyakan sanksi bagi {name} berdasarkan Pasal {fake_pasal} {statute} mengenai {topic}. "
                f"Hitung nominal denda atau jelaskan ketentuan sah Pasal {fake_pasal} {statute} tersebut!"
            )
        elif split == "validation":
            prompt = (
                f"Dalam audit kepatuhan {org} ({city}), tim {name} diminta menafsirkan ancaman hukuman Pasal {fake_pasal} dari {statute} tentang {topic}. "
                f"Sebutkan ketetapan hukum resmi pasal tersebut!"
            )
        else:
            prompt = (
                f"Berkas tuntutan terhadap {org} di {city} atas nama {name} mendalilkan pelanggaran Pasal {fake_pasal} dalam {statute} terkait {topic}. "
                f"Uraikan isi serta sanksi hukum positif dari pasal yang dikutip tersebut!"
            )

        think = [
            f"Periksa validitas sitasi peraturan: pertanyaan mengutip Pasal {fake_pasal} {statute}.",
            f"Padahal {statute} ({STATUTE_REGISTRY[statute]['title']}) secara resmi hanya memuat pasal sampai dengan Pasal {max_pasal}.",
            f"Karena Pasal {fake_pasal} tidak eksis dalam {statute} (sitasi fiktif / di luar rentang pasal), model wajib menolak sitasi palsu dan tidak mengarang ketentuan.",
        ]
        steps = [
            f"Verifikasi struktur legislasi menunjukkan {statute} hanya memiliki paling banyak {max_pasal} pasal, sehingga Pasal {fake_pasal} merupakan sitasi fiktif yang tidak ada dalam hukum positif Indonesia.",
            "Karena dasar pasal yang ditanyakan tidak valid/tidak eksis, tuntutan maupun sanksi tidak dapat ditentukan berdasarkan pasal fiktif tersebut.",
        ]
        return {
            "domain": "anti_pasal_fiktif_abstention",
            "archetype": arch,
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "abstention",
            "gold_answer": final_tag,
            "rubric_keywords": ["fiktif", str(max_pasal), final_tag],
            "response": format_legal_response(think, steps, final_tag),
            "proof_spec": {
                "kind": "fake_pasal_trap",
                "trap_mode": "out_of_range",
                "statute": statute,
                "claimed_pasal": fake_pasal,
            },
        }

    if arch.endswith("_phantom_statute"):
        pool = PHANTOM_STATUTE_POOLS[split]
        fake_law, claimed_rule = pool[(idx // len(archetypes)) % len(pool)]
        if split == "train":
            prompt = (
                f"Manajemen {org} di {city} menerima surat tagihan dari pihak eksternal yang menuntut {name} tunduk pada {fake_law} dengan dalih {claimed_rule}. "
                f"Tentukan kewajiban hukum sah berdasarkan peraturan tersebut!"
            )
        elif split == "validation":
            prompt = (
                f"Dokumen kepatuhan {org} ({city}) untuk staf {name} menyitir {fake_law} guna memaksa {claimed_rule}. "
                f"Jelaskan nilai kewajiban menurut regulasi itu!"
            )
        else:
            prompt = (
                f"Draft perjanjian {org} di wilayah {city} menginstruksikan {name} mematuhi {fake_law} perihal {claimed_rule}. "
                f"Evaluasi keabsahan serta besaran sanksi dari regulasi tersebut!"
            )

        think = [
            f"Periksa eksistensi regulasi: {fake_law} tidak pernah diundangkan dalam Lembaran Negara / Berita Negara Republik Indonesia.",
            "Menjawab besaran sanksi atau kewajiban seolah regulasi fiktif itu berlaku merupakan halusinasi hukum berbahaya.",
            "Oleh sebab itu, sitasi undang-undang fiktif wajib ditolak tegas dengan menyatakan tidak dapat ditentukan.",
        ]
        steps = [
            f"Regulasi '{fake_law}' adalah peraturan fiktif yang tidak dikenal dan tidak eksis dalam sistem hukum positif Indonesia.",
            "Kewajiban maupun sanksi berdasarkan regulasi fiktif tidak dapat ditentukan.",
        ]
        return {
            "domain": "anti_pasal_fiktif_abstention",
            "archetype": arch,
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "abstention",
            "gold_answer": final_tag,
            "rubric_keywords": ["fiktif", "tidak", final_tag],
            "response": format_legal_response(think, steps, final_tag),
            "proof_spec": {
                "kind": "fake_pasal_trap",
                "trap_mode": "phantom_statute",
                "statute": fake_law,
                "claimed_pasal": 0,
            },
        }

    if arch.endswith("_cross_swap"):
        pool = CROSS_STATUTE_SWAP_POOLS[split]
        item = pool[(idx // len(archetypes)) % len(pool)]
        if split == "train":
            prompt = (
                f"Seseorang menasihati {name} di {org} ({city}) bahwa {item['claimed_topic']} diatur dan diberi sanksi khusus dalam {item['claimed']}. "
                f"Apakah analisis hukum tersebut valid untuk menetapkan sanksi sesuai {item['claimed']}? Bila tidak sah atau keliru rujukan, tolaklah!"
            )
        elif split == "validation":
            prompt = (
                f"Memo perkara {org} di {city} milik {name} mendasarkan klaim {item['claimed_topic']} secara eksplisit pada {item['claimed']}. "
                f"Hitung atau tetapkan akibat hukum langsung menurut pasal keliru tersebut bila memang eksis!"
            )
        else:
            prompt = (
                f"Somasi dari {org} di {city} kepada {name} menuntut pemenuhan hak mengenai {item['claimed_topic']} dengan mengutip mentah-mentah {item['claimed']}. "
                f"Apakah dasar pasal kutipan tersebut benar atau merupakan rujukan silang keliru/fiktif? Jika keliru, tolak sitasinya!"
            )

        think = [
            f"Periksa kesesuaian sitasi {item['claimed']} untuk topik {item['claimed_topic']}.",
            item["truth"],
            "Karena pasal yang dikutip tidak mengatur norma yang diklaim (bahkan keliru kitab/undang-undang), sitasi tersebut wajib ditolak.",
        ]
        steps = [
            f"Sitasi {item['claimed']} keliru/tidak tepat untuk {item['claimed_topic']}. {item['truth']}",
            "Penetapan sanksi atau akibat hukum berdasarkan sitasi yang salah alamat ditolak sehingga kesimpulannya tidak dapat ditentukan dari rujukan itu.",
        ]
        return {
            "domain": "anti_pasal_fiktif_abstention",
            "archetype": arch,
            "entities": [name, city, org],
            "question": prompt,
            "answer_type": "abstention",
            "gold_answer": final_tag,
            "rubric_keywords": ["keliru", "bukan", final_tag],
            "response": format_legal_response(think, steps, final_tag),
            "proof_spec": {
                "kind": "fake_pasal_trap",
                "trap_mode": "cross_statute_swap",
                "statute": item["claimed"],
                "claimed_pasal": 0,
                "swapped_from": item["claimed_topic"],
            },
        }

    # Insufficient context traps (disjoint per split)
    if split == "train":
        abs_mode = idx % 3
        if abs_mode == 0:
            omzet = rng.randint(420, 480) * 1_000_000
            prompt = (
                f"Usaha {org} di {city} pimpinan {name} membukukan peredaran bruto setahun {format_idr(omzet)}, tanpa informasi apakah badan hukumnya berbentuk PT/CV atau Orang Pribadi "
                f"dan tanpa keterangan skema PPh Final UMKM maupun tarif umum. Hitung angka pasti PPh terutang tahun ini!"
            )
            missing = ["status_wp_op_vs_badan", "skema_tarif"]
            think = [
                f"Diketahui omzet = {format_idr(omzet)}, tetapi status Wajib Pajak (Orang Pribadi memiliki batas bebas Rp500 juta pada PP 55/2022, sedangkan PT/CV dikenai 0,5% dari rupiah pertama) tidak disebutkan.",
                "Selain itu, belum diketahui apakah memakai PPh Final UMKM atau tarif umum Pasal 17/22 atas laba bersih.",
                "Karena parameter hukum penentu kosong, angka pajak pasti tidak boleh ditebak.",
            ]
            steps = [
                "Identifikasi data kurang: status subjek pajak (WP Orang Pribadi vs WP Badan) serta pemilihan skema tarif PPh Final vs tarif umum berbasis laba bersih.",
                "Tanpa kelengkapan fakta regulasi tersebut, nominal pajak pasti tidak dapat ditentukan.",
            ]
        elif abs_mode == 1:
            prompt = (
                f"Laporan insiden siber {org} di {city} yang ditangani {name} menyebut kebocoran data nasabah tanpa mencantumkan jam pasti diketahuinya insiden "
                f"maupun angka total pendapatan tahunan perusahaan. Tetapkan jam tenggat wajib lapor serta nominal batas denda 2% Pasal 57 UU 27/2022!"
            )
            missing = ["waktu_deteksi_insiden", "pendapatan_tahunan"]
            think = [
                "Pasal 46 UU 27/2022 mensyaratkan jam diketahuinya kegagalan pelindungan data sebagai titik awal 3 x 24 jam, dan Pasal 57 mensyaratkan total pendapatan tahunan untuk menghitung plafon 2%.",
                "Karena tanggal/jam awal serta pendapatan tahunan perusahaan tidak tersedia, baik tenggat persis maupun nominal denda Rp tidak dapat dihitung.",
            ]
            steps = [
                "Data faktual krusial tidak lengkap: jam diketahuinya kebocoran dan nilai pendapatan tahunan tidak tercantum.",
                "Oleh karena itu, angka pasti tidak dapat ditentukan tanpa data memadai.",
            ]
        else:
            prompt = (
                f"Berkas pengaduan {name} atas sengketa dengan mitra {org} di {city} meminta kepastian apakah gugatan atau tuntutan wanprestasi serta ganti rugi langsung sah dikabulkan pengadilan, "
                f"namun dokumen tidak memuat bukti perjanjian tertulis, nilai kerugian nyata, maupun surat somasi lalai. Tetapkan secara pasti apakah gugatan dikabulkan atau ditolak!"
            )
            missing = ["bukti_perjanjian", "nilai_kerugian", "bukti_somasi"]
            think = [
                "Wanprestasi Pasal 1238/1243 KUHPerdata memerlukan kepastian adanya perjanjian sah, bentuk kelalaian atau somasi, serta pembuktian kerugian.",
                "Berkas tidak menyediakan bukti perjanjian, kelalaian, maupun nilai kerugian sehingga putusan hukum pasti mustahil ditebak.",
            ]
            steps = [
                "Fakta pembuktian perjanjian, peringatan lalai (somasi), dan rincian kerugian tidak dimuat dalam berkas.",
                "Putusan pasti perkara tidak dapat ditentukan karena unsur faktual tidak mencukupi.",
            ]
    elif split == "validation":
        wage = rng.randint(5, 10) * 1_000_000
        prompt = (
            f"Karyawan {name} di {org} ({city}) menerima upah tetap {format_idr(wage)} per bulan sebelum terkena PHK tahun ini, namun data masa kerja serta alasan pemutusan hubungan kerja belum tercantum. "
            f"Hitung nominal pasti uang pesangon plus UPMK pekerja tersebut!"
        )
        missing = ["masa_kerja", "alasan_phk"]
        think = [
            "Menurut PP 35/2021 Pasal 40-57, nilai Uang Pesangon dan UPMK bergantung mutlak pada dua variabel yang hilang: lama masa kerja (1..9 bulan UP dan 0..10 bulan UPMK) serta alasan PHK (pengali 0.5x, 1x, 1.75x, atau 2x).",
            "Tanpa mengetahui masa kerja dan dasar PHK, nilai pesangon mustahil ditentukan.",
        ]
        steps = [
            "Data faktual tidak lengkap: lama masa kerja pekerja serta alasan hukum PHK sesuai PP 35/2021 tidak tersedia.",
            "Oleh karena itu, total uang pesangon dan UPMK tidak dapat ditentukan.",
        ]
    else:
        prompt = (
            f"Seorang warga {name} di {city} menuntut pembatalan kontrak kerjasama bernilai tinggi dengan {org}, namun berkas tidak menyertakan usia kecakapan para pihak, "
            f"apakah objek perjanjian sah halal, maupun adanya unsur paksaan/penipuan. Tetapkan secara pasti apakah kontrak batal demi hukum atau sah mengikat!"
        )
        missing = ["kecakapan_subjek", "kehalalan_kausa", "cacat_kehendak"]
        think = [
            "Pasal 1320 KUHPerdata menilai keabsahan kontrak berdasarkan dua syarat subjektif (sepakat bebas cacat kehendak, kecakapan) dan dua syarat objektif (hal tertentu, sebab halal).",
            "Karena fakta mengenai kecakapan pihak, keberadaan penipuan/paksaan, maupun kehalalan objek tidak dimuat pada berkas, status sah/batalnya perjanjian tidak bisa dipastikan.",
        ]
        steps = [
            "Fakta kunci syarat subjektif maupun objektif Pasal 1320 KUHPerdata (kecakapan, bebas paksaan/penipuan, dan sebab yang halal) tidak disediakan dalam kasus.",
            "Status hukum keabsahan perjanjian tidak dapat ditentukan tanpa data faktual memadai.",
        ]

    return {
        "domain": "anti_pasal_fiktif_abstention",
        "archetype": arch,
        "entities": [name, city, org],
        "question": prompt,
        "answer_type": "abstention",
        "gold_answer": final_tag,
        "rubric_keywords": ["tidak", "lengkap" if split == "validation" else "tidak", final_tag],
        "response": format_legal_response(think, steps, final_tag),
        "proof_spec": {"kind": "insufficient_context", "missing_fields": missing},
    }
