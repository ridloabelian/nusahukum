"""Strictly disjoint entity pools and statutory rule banks across train, validation, and test splits."""

from __future__ import annotations

SPLIT_NAMES: dict[str, list[str]] = {
    "train": [
        "Aditya", "Bintang", "Cahya", "Dimas", "Erlangga", "Farhan", "Galih", "Hendra",
        "Intan", "Joko", "Kartika", "Lestari", "Mahesa", "Nadia", "Oktavia", "Pratama",
        "Qori", "Raka", "Salsabila", "Taufik", "Utami", "Vina", "Wahyu", "Yusuf",
    ],
    "validation": [
        "Alif", "Bagas", "Citra", "Damar", "Eka", "Fajar", "Gita", "Haris",
        "Irma", "Johan", "Kezia", "Lutfi", "Mega", "Nanda", "Oscar", "Putri",
    ],
    "test": [
        "Arif", "Bayu", "Clara", "Dian", "Endah", "Fikri", "Guntur", "Hana",
        "Ilham", "Jihan", "Kurnia", "Laras", "Miko", "Novi", "Pramudya", "Rizky",
        "Sinta", "Teguh", "Vero", "Wulan",
    ],
}

SPLIT_CITIES: dict[str, list[str]] = {
    "train": [
        "Bandung", "Semarang", "Surabaya", "Yogyakarta", "Malang", "Solo",
        "Medan", "Palembang", "Makassar", "Balikpapan", "Pontianak", "Denpasar",
    ],
    "validation": [
        "Bogor", "Cirebon", "Purwokerto", "Kediri", "Padang", "Manado",
    ],
    "test": [
        "Bekasi", "Tangerang", "Tasikmalaya", "Magelang", "Jember", "Mataram",
        "Banjarmasin", "Samarinda", "Pekanbaru", "Batam", "Bandar Lampung", "Ambon",
    ],
}

SPLIT_ORGS: dict[str, list[str]] = {
    "train": [
        "PT Cakrawala Data", "CV Sentosa Abadi", "Koperasi Karya Bersama", "PT Mega Logistik",
        "Toko Sinar Utama", "PT Nusantara Digital", "Klinik Medika Jaya", "PT Mandiri Ekspres",
        "CV Permata Niaga", "PT Bintang Jasa", "Platform BelanjaKita", "PT Samudra Tekstil",
    ],
    "validation": [
        "PT Pelita Solusi", "CV Surya Mandiri", "Koperasi Tunas Muda",
        "PT Harmoni Niaga", "Platform PasarLokal", "PT Graha Pangan",
    ],
    "test": [
        "PT Khatulistiwa Tech", "CV Prima Sejahtera", "Koperasi Dharma Mulia",
        "PT Andalas Transport", "Platform NiagaCepat", "PT Bakti Konstruksi",
        "PT Lembayung Retail", "CV Inti Perkasa", "PT Tirta Medika", "PT Borneo Agro",
    ],
}

# Disjoint UU PDP (27/2022) & UU ITE (1/2024) statutory rule pools
PDP_ITE_RULES: dict[str, list[dict[str, object]]] = {
    "train": [
        {
            "rule_id": "pdp_pasal4_spesifik",
            "topic": "Pasal 4 UU 27/2022 (Data Pribadi Spesifik vs Umum)",
            "stem": (
                "{org} di {city} menyimpan rekam medis pasien, pemindaian sidik jari biometrik, serta nomor induk kependudukan milik {name}. "
                "Kategori elemen data kesehatan dan biometrik menurut Pasal 4 UU 27/2022 tergolong..."
            ),
            "options": {
                "A": "Data Pribadi yang bersifat spesifik",
                "B": "Data Pribadi yang bersifat umum semata",
                "C": "Informasi publik terbuka bebas diakses",
                "D": "Data statistik agregat tanpa identitas",
                "E": "Dokumen komersial rahasia perusahaan",
            },
            "correct": "A",
            "reason": "Pasal 4 ayat (2) UU 27/2022 menetapkan data kesehatan, data biometrik, genetika, catatan kejahatan, data anak, dan data keuangan pribadi sebagai Data Pribadi yang bersifat spesifik.",
            "keywords": ["Pasal 4", "spesifik", "27/2022"],
        },
        {
            "rule_id": "pdp_pasal8_erasure",
            "topic": "Pasal 8 UU 27/2022 (Hak Penghapusan Data Pribadi)",
            "stem": (
                "{name} berhenti berlangganan layanan {org} di {city} dan menuntut penghentian pemrosesan serta pemusnahan seluruh riwayat akunnya "
                "karena tujuan kontrak telah selesai. Hak Subjek Data tersebut diatur dalam..."
            ),
            "options": {
                "A": "Pasal 8 UU 27/2022 mengenai pengakhiran pemrosesan dan penghapusan",
                "B": "Pasal 57 UU 27/2022 tentang denda administratif",
                "C": "Pasal 46 UU 27/2022 tentang pelaporan insiden kebocoran",
                "D": "Pasal 53 UU 27/2022 tentang penunjukan pejabat DPO",
                "E": "Pasal 68 UU 27/2022 tentang pemalsuan data pribadi",
            },
            "correct": "A",
            "reason": "Pasal 8 UU 27/2022 memberikan hak kepada Subjek Data Pribadi untuk mengakhiri pemrosesan, menghapus, dan/atau memusnahkan Data Pribadi tentang dirinya.",
            "keywords": ["Pasal 8", "penghapusan", "27/2022"],
        },
        {
            "rule_id": "pdp_pasal20_basis",
            "topic": "Pasal 20 UU 27/2022 (Dasar Pemrosesan Sah)",
            "stem": (
                "Untuk memproses penggajian karyawan secara sah, {org} di {city} wajib memverifikasi legalitas pemrosesan data milik {name}. "
                "Di luar persetujuan eksplisit, kontrak kerja, kewajiban hukum, kepentingan vital, dan layanan publik, dasar keenam Pasal 20 UU 27/2022 yakni..."
            ),
            "options": {
                "A": "Pemenuhan kepentingan yang sah lainnya secara seimbang",
                "B": "Keputusan sepihak vendor pemasaran tanpa pemberitahuan",
                "C": "Pengumpulan massal data biometrik tanpa tujuan jelas",
                "D": "Penjualan profil pengguna kepada pialang iklan",
                "E": "Pengalihan tanpa batas ke luar yurisdiksi nasional",
            },
            "correct": "A",
            "reason": "Pasal 20 ayat (2) huruf f UU 27/2022 mengakui pemenuhan kepentingan yang sah lainnya (legitimate interest) dengan memperhatikan tujuan, kebutuhan, dan keseimbangan hak Subjek Data.",
            "keywords": ["Pasal 20", "kepentingan yang sah", "27/2022"],
        },
        {
            "rule_id": "pdp_pasal56_crossborder",
            "topic": "Pasal 56 UU 27/2022 (Transfer Data Lintas Negara)",
            "stem": (
                "{org} hendak memindahkan basis data pelanggan termasuk milik {name} dari {city} menuju server di negara X yang belum setara pelindungannya "
                "dan belum tersedia klausul kontrak mengikat yang memadai. Agar transfer sah sesuai Pasal 56 UU 27/2022, syarat terakhir yang wajib diperoleh adalah..."
            ),
            "options": {
                "A": "Persetujuan eksplisit dari Subjek Data Pribadi",
                "B": "Izin lisan dari pengelola gedung perkantoran",
                "C": "Publikasi pengumuman singkat di media sosial",
                "D": "Sertifikat domisili usaha tingkat kelurahan",
                "E": "Pembayaran royalti hak cipta kepada pihak ketiga",
            },
            "correct": "A",
            "reason": "Pasal 56 UU 27/2022 mensyaratkan kesetaraan pelindungan negara tujuan; bila belum ada, wajib ada pelindungan memadai mengikat; bila keduanya nihil, wajib memperoleh persetujuan Subjek Data Pribadi.",
            "keywords": ["Pasal 56", "persetujuan", "27/2022"],
        },
        {
            "rule_id": "ite_pasal16a_child",
            "topic": "Pasal 16A UU 1/2024 (Pelindungan Anak PSE)",
            "stem": (
                "Pengelola aplikasi gim {org} di {city} menyediakan layanan yang diakses pengguna anak di bawah umur termasuk adik {name}. "
                "Kewajiban Penyelenggara Sistem Elektronik menerapkan verifikasi usia serta mekanisme pelaporan penyalahgunaan termuat pada..."
            ),
            "options": {
                "A": "Pasal 16A UU 1/2024 perubahan kedua ITE",
                "B": "Pasal 40 UU 8/1999 tentang sengketa konsumen",
                "C": "Pasal 79 UU 1/2023 tentang kategori pidana denda",
                "D": "Pasal 15 PP 35/2021 tentang kompensasi PKWT",
                "E": "Pasal 60 PP 55/2022 tentang omzet UMKM",
            },
            "correct": "A",
            "reason": "Pasal 16A dan 16B UU 1/2024 mewajibkan PSE memberikan pelindungan bagi anak yang mengakses sistem elektronik, termasuk teknologi verifikasi usia dan kanal pengaduan.",
            "keywords": ["Pasal 16A", "1/2024", "anak"],
        },
        {
            "rule_id": "ite_pasal27a_aduan",
            "topic": "Pasal 27A jo. Pasal 45(5) UU 1/2024 (Delik Aduan Pencemaran)",
            "stem": (
                "Seseorang menuding {name} melakukan penggelapan dana {org} di {city} melalui unggahan publik daring, lalu pihak ketiga yang bukan korban melaporkan unggahan tersebut. "
                "Berdasarkan Pasal 27A dan Pasal 45 ayat (5) UU 1/2024, perkara ini berstatus..."
            ),
            "options": {
                "A": "Delik aduan sehingga hanya korban langsung yang berhak mengadu",
                "B": "Delik biasa yang dapat dituntut tanpa pengaduan korban",
                "C": "Sengketa perdata murni tanpa ancaman sanksi pidana",
                "D": "Pelanggaran administratif ketenagakerjaan belaka",
                "E": "Tindak pidana khusus perpajakan tingkat daerah",
            },
            "correct": "A",
            "reason": "Pasal 45 ayat (5) UU 1/2024 menegaskan tindak pidana penyerangan kehormatan/nama baik pada Pasal 27A merupakan delik aduan absolut yang menuntut pengaduan langsung korban.",
            "keywords": ["Pasal 27A", "delik aduan", "1/2024"],
        },
    ],
    "validation": [
        {
            "rule_id": "pdp_val_dpia34",
            "topic": "Pasal 34 UU PDP (Penilaian Dampak Pelindungan Data)",
            "stem": (
                "Klinik {org} di {city} merancang sistem skoring kredit otomatis berisiko tinggi menggunakan data kesehatan milik {name} berskala luas. "
                "Kewajiban penyusunan Penilaian Dampak Pelindungan Data Pribadi merujuk pada..."
            ),
            "options": {
                "A": "Pasal 34 UU PDP 2022",
                "B": "Pasal 12 KUHPerdata",
                "C": "Pasal 31 PP PHK 2021",
                "D": "Pasal 25 KUHP Baru 2023",
                "E": "Pasal 18 UU Konsumen 1999",
            },
            "correct": "A",
            "reason": "Pasal 34 UU 27/2022 mewajibkan Pengendali Data Pribadi menyusun Penilaian Dampak (DPIA) ketika pemrosesan berpotensi menimbulkan risiko tinggi bagi Subjek Data.",
            "keywords": ["Pasal 34", "27/2022", "risiko tinggi"],
        },
        {
            "rule_id": "pdp_val_dpo53",
            "topic": "Pasal 53 UU PDP (Penunjukan Pejabat DPO)",
            "stem": (
                "Aktivitas inti {org} di {city} melibatkan pemantauan teratur terhadap ribuan pasien termasuk {name} serta pengolahan data medis spesifik dalam volume besar. "
                "Pejabat pelaksana fungsi kepatuhan menurut Pasal 53 UU PDP 2022 dinamakan..."
            ),
            "options": {
                "A": "Pejabat atau Petugas Pelindungan Data Pribadi",
                "B": "Kurator kepailitan niaga daerah",
                "C": "Pejabat Pembuat Akta Tanah sementara",
                "D": "Mediator perselisihan hubungan industrial",
                "E": "Juru sita pengadilan tata usaha",
            },
            "correct": "A",
            "reason": "Pasal 53 UU 27/2022 mewajibkan penunjukan Pejabat/Petugas Pelindungan Data Pribadi (DPO) bila kegiatan inti memantau secara teratur berskala besar atau memproses data spesifik skala besar.",
            "keywords": ["Pasal 53", "Pejabat", "27/2022"],
        },
        {
            "rule_id": "ite_val_pasal45_7",
            "topic": "Pasal 45 ayat (7) UU ITE 2024 (Pengecualian Kepentingan Umum)",
            "stem": (
                "{name} mempublikasikan keluhan jujur demi membela diri dan kepentingan umum terkait produk cacat dari {org} di {city} tanpa niat memfitnah. "
                "Dalam revisi UU ITE 2024 Pasal 45 ayat (7), kondisi tersebut mengakibatkan..."
            ),
            "options": {
                "A": "Perbuatan tidak dipidana apabila dilakukan demi kepentingan umum atau pembelaan diri",
                "B": "Hukuman penjara otomatis digandakan dua kali lipat",
                "C": "Pelaku tetap dipidana tanpa hak mengajukan pembelaan",
                "D": "Kompensasi perdata konsumen menjadi gugur seluruhnya",
                "E": "Perkara langsung dialihkan menjadi denda pajak UMKM",
            },
            "correct": "A",
            "reason": "Pasal 45 ayat (7) UU 1/2024 mengecualikan pemidanaan pencemaran Pasal 27A bila perbuatan dilakukan untuk kepentingan umum atau terpaksa membela diri.",
            "keywords": ["Pasal 45 ayat (7)", "kepentingan umum", "membela diri"],
        },
    ],
    "test": [
        {
            "rule_id": "pdp_tst_child25",
            "topic": "Pasal 25 UU 27/2022 (Persetujuan Data Anak)",
            "stem": (
                "Sekolah coding {org} di {city} meminta siswa berusia 11 tahun keponakan {name} mengunggah swafoto wajah serta nomor ponsel pribadi tanpa melibatkan keluarga. "
                "Menurut Regulasi PDP No. 27/2022, syarat keabsahan pengolahan identitas anak tersebut adalah..."
            ),
            "options": {
                "A": "Wajib memperoleh persetujuan orang tua atau wali anak secara sah",
                "B": "Cukup diklik tombol setuju langsung oleh anak berusia sebelas tahun",
                "C": "Diizinkan otomatis apabila aplikasi memakai enkripsi standar",
                "D": "Disahkan lewat rekomendasi teman sebaya satu kelas",
                "E": "Bebas persetujuan sepanjang tidak dipungut biaya pendaftaran",
            },
            "correct": "A",
            "reason": "Pasal 25 UU 27/2022 secara tegas mengharuskan pemrosesan Data Pribadi anak mendapat persetujuan orang tua dan/atau wali anak sesuai ketentuan peraturan perundang-undangan.",
            "keywords": ["Pasal 25", "orang tua", "wali"],
        },
        {
            "rule_id": "pdp_tst_auto10",
            "topic": "Pasal 10 UU 27/2022 (Keberatan Pemrofilan Otomatis)",
            "stem": (
                "Sistem algoritma pinjaman {org} menolak pengajuan {name} di {city} murni lewat pemrofilan otomatis tanpa peninjauan manusia sedikit pun, yang berdampak hukum signifikan. "
                "Berdasarkan Regulasi PDP No. 27/2022, hak spesifik yang dapat dipakai pemohon yakni..."
            ),
            "options": {
                "A": "Hak mengajukan keberatan terhadap keputusan yang didasarkan semata pada pemrosesan otomatis",
                "B": "Hak menuntut perubahan tarif pajak pertambahan nilai nasional",
                "C": "Hak memaksa pembubaran perseroan terbatas secara sepihak",
                "D": "Hak menghapus seluruh catatan utang di perbankan umum",
                "E": "Hak memperoleh pembebasan biaya administrasi materai",
            },
            "correct": "A",
            "reason": "Pasal 10 ayat (1) UU 27/2022 memberikan hak bagi Subjek Data untuk mengajukan keberatan atas tindakan pengambilan keputusan hanya berdasarkan pemrosesan secara otomatis termasuk pemrofilan.",
            "keywords": ["Pasal 10", "keberatan", "otomatis"],
        },
        {
            "rule_id": "ite_tst_extort27b",
            "topic": "Pasal 27B UU 1/2024 (Pemerasan & Pengancaman Elektronik)",
            "stem": (
                "Oknum mengirim pesan ancaman akan menyebarkan rahasia pribadi {name} jika tidak mentransfer uang tebusan ke rekening fiktif di {city} guna merugikan {org}. "
                "Dalam Revisi Kedua ITE UU No. 1 Th. 2024, pasal khusus pemerasan serta pengancaman pencemaran elektronik tertuang pada..."
            ),
            "options": {
                "A": "Pasal 27B UU ITE jo. UU 1/2024",
                "B": "Pasal 1338 KUHPerdata tentang kebebasan berkontrak",
                "C": "Pasal 60 Beleid UMKM mengenai pembebasan omzet",
                "D": "Pasal 40 Aturan PHK perihal pesangon",
                "E": "Pasal 18 Regulasi Konsumen perihal klausula",
            },
            "correct": "A",
            "reason": "UU 1/2024 menambahkan Pasal 27B yang melarang distribusi/transmisi informasi elektronik bermaksud menguntungkan diri/orang lain secara melawan hukum dengan ancaman kekerasan atau membuka rahasia.",
            "keywords": ["Pasal 27B", "pemerasan", "1/2024"],
        },
        {
            "rule_id": "ite_tst_unrest28_3",
            "topic": "Pasal 28 ayat (3) UU 1/2024 (Hoaks Pemicu Kerusuhan)",
            "stem": (
                "Akun anonim menyebarkan rekayasa kabar bohong mengenai keracunan massal di gudang {org} ({city}) padahal {name} memastikan produk aman, sehingga memicu kerusuhan fisik di jalanan. "
                "Ketentuan revisi UU No. 1 Th. 2024 yang menjerat penyebaran berita bohong berakibat kerusuhan yakni..."
            ),
            "options": {
                "A": "Pasal 28 ayat (3) UU 1/2024",
                "B": "Pasal 56 Regulasi PDP perihal transfer lintas negara",
                "C": "Pasal 85 Kitab Pidana perihal kerja sosial",
                "D": "Pasal 16 Aturan PHK perihal kompensasi PKWT",
                "E": "Pasal 1320 BW mengenai keabsahan perjanjian",
            },
            "correct": "A",
            "reason": "Pasal 28 ayat (3) UU 1/2024 melarang setiap orang dengan sengaja menyebarkan informasi elektronik yang diketahuinya memuat pemberitahuan bohong yang menimbulkan kerusuhan di masyarakat.",
            "keywords": ["Pasal 28 ayat (3)", "bohong", "kerusuhan"],
        },
        {
            "rule_id": "pdp_tst_criminal68",
            "topic": "Pasal 68 UU 27/2022 (Pemalsuan Data Pribadi)",
            "stem": (
                "Sindikat penipuan di {city} sengaja memalsukan dokumen data pribadi nasabah atas nama {name} untuk membobol kredit {org} demi keuntungan ilegal. "
                "Ancaman pidana maksimum pemalsuan data pribadi dalam Pasal 68 UU No. 27 Th. 2022 mencapai..."
            ),
            "options": {
                "A": "Pidana penjara paling lama 6 tahun dan/atau denda maksimal Rp6 miliar",
                "B": "Pidana kurungan ringan maksimal 14 hari tanpa denda",
                "C": "Sanksi teguran tertulis tanpa proses peradilan pidana",
                "D": "Pidana penjara maksimal 1 tahun atau denda Rp10 juta",
                "E": "Pencabutan surat izin mengemudi selama 30 hari",
            },
            "correct": "A",
            "reason": "Pasal 68 jo. Pasal 67 ayat (4) UU 27/2022 mengancam perbuatan membuat Data Pribadi palsu atau memalsukan Data Pribadi untuk menguntungkan diri/orang lain dengan penjara maks 6 tahun dan/atau denda maks Rp6 miliar.",
            "keywords": ["Pasal 68", "6 tahun", "Rp6 miliar"],
        },
    ],
}

# Disjoint KUHP Nasional 2026 (UU 1/2023) statutory rule pools
KUHP_RULES: dict[str, list[dict[str, object]]] = {
    "train": [
        {
            "rule_id": "kuhp_pasal3_lex_mitior",
            "topic": "Pasal 3 UU 1/2023 (Asas Lex Mitior Masa Transisi)",
            "stem": (
                "{name} diduga melakukan tindak pidana ringan pada akhir 2025 di {city} dalam operasional {org}, lalu perkaranya disidangkan sesudah UU 1/2023 berlaku efektif tahun 2026. "
                "Bila ancaman pidana aturan baru lebih ringan daripada kitab lama, prinsip Pasal 3 ayat (1) UU 1/2023 mengharuskan hakim menerapkan..."
            ),
            "options": {
                "A": "Peraturan perundang-undangan yang paling menguntungkan bagi terdakwa",
                "B": "Peraturan lama secara mutlak meskipun hukumannya jauh lebih berat",
                "C": "Sanksi gabungan dari kedua undang-undang sekaligus",
                "D": "Putusan administratif tanpa melihat ketentuan pidana",
                "E": "Hukuman tertinggi yang pernah berlaku sebelum kemerdekaan",
            },
            "correct": "A",
            "reason": "Pasal 3 ayat (1) UU 1/2023 menganut asas lex mitior: jika terjadi perubahan peraturan sesudah perbuatan terjadi, diberlakukan peraturan yang paling menguntungkan bagi terdakwa.",
            "keywords": ["Pasal 3", "menguntungkan", "1/2023"],
        },
        {
            "rule_id": "kuhp_pasal45_korporasi",
            "topic": "Pasal 45-48 UU 1/2023 (Subjek Hukum Korporasi)",
            "stem": (
                "Direktur {org} di {city} memerintahkan pembuangan limbah berbahaya demi menekan biaya produksi, padahal {name} mengingatkan risikonya. "
                "Mengenai subjek hukum pidana menurut Pasal 45 dan Pasal 118 UU 1/2023, pernyataan yang tepat ialah..."
            ),
            "options": {
                "A": "Korporasi merupakan subjek tindak pidana dan pidana pokoknya berupa pidana denda",
                "B": "Korporasi kebal hukum pidana sehingga hanya satpam yang bisa dituntut",
                "C": "Korporasi dapat dijatuhi pidana penjara badan selama sepuluh tahun",
                "D": "Pertanggungjawaban korporasi hanya berlaku bagi badan usaha milik asing",
                "E": "Pengurus perusahaan tidak dapat dimintai pertanggungjawaban pidana sama sekali",
            },
            "correct": "A",
            "reason": "Pasal 45 UU 1/2023 menetapkan korporasi sebagai subjek tindak pidana, dengan pidana pokok berupa pidana denda (Pasal 118) serta pidana tambahan korporasi (Pasal 120).",
            "keywords": ["Pasal 45", "korporasi", "denda"],
        },
        {
            "rule_id": "kuhp_pasal75_pengawasan",
            "topic": "Pasal 75 UU 1/2023 (Pidana Pengawasan)",
            "stem": (
                "Majelis hakim di {city} mempertimbangkan pidana pengawasan bagi {name} yang melakukan kelalaian tanpa niat jahat di {org}. "
                "Berdasarkan Pasal 75 UU 1/2023, pidana pengawasan dapat dijatuhkan terhadap tindak pidana yang diancam pidana penjara..."
            ),
            "options": {
                "A": "Paling lama 5 tahun dengan syarat umum serta syarat khusus",
                "B": "Minimal 15 tahun penjara atau pidana seumur hidup",
                "C": "Khusus tindak pidana terorisme bersenjata berat saja",
                "D": "Hanya untuk korporasi yang sudah bubar permanen",
                "E": "Lebih dari 12 tahun tanpa masa pembinaan pengawasan",
            },
            "correct": "A",
            "reason": "Pasal 75 UU 1/2023 mengatur terdakwa yang melakukan tindak pidana yang diancam pidana penjara paling lama 5 tahun dapat dijatuhi pidana pengawasan.",
            "keywords": ["Pasal 75", "5 tahun", "pengawasan"],
        },
        {
            "rule_id": "kuhp_pasal411_kohabitasi",
            "topic": "Pasal 411-412 UU 1/2023 (Delik Aduan Absolut Keluarga)",
            "stem": (
                "Dalam forum penyuluhan hukum bersama {org} di {city}, {name} menanyakan siapa pihak yang sah mengadukan dugaan tindak pidana perzinaan atau hidup bersama di luar perkawinan dalam Pasal 411 dan Pasal 412 UU 1/2023. "
                "Penuntutan hanya dapat berjalan atas pengaduan dari..."
            ),
            "options": {
                "A": "Suami atau istri bagi yang terikat perkawinan, serta orang tua atau anak bagi yang tidak terikat",
                "B": "Setiap tetangga sekitar atau kelompok warga tanpa hubungan keluarga",
                "C": "Rekan kerja satu divisi perusahaan atas inisiatif pribadi",
                "D": "Aparat kelurahan secara sepihak tanpa laporan pihak keluarga",
                "E": "Pemilik kamar kos meskipun tidak memiliki ikatan darah",
            },
            "correct": "A",
            "reason": "Pasal 411 ayat (2) dan Pasal 412 ayat (2) UU 1/2023 menetapkan keduanya sebagai delik aduan absolut yang hanya dapat diadukan suami/istri (bagi yang terikat perkawinan) atau orang tua/anak (bagi yang tidak terikat).",
            "keywords": ["delik aduan", "suami", "orang tua"],
        },
        {
            "rule_id": "kuhp_pasal120_tambahan_korp",
            "topic": "Pasal 120 UU 1/2023 (Pidana Tambahan Korporasi)",
            "stem": (
                "Selain denda pokok, pengadilan menilai {org} di {city} terbukti memperoleh keuntungan ilegal berulang yang merugikan mitra usaha termasuk {name}. "
                "Di bawah Pasal 120 UU 1/2023, salah satu pidana tambahan khusus korporasi mencakup..."
            ),
            "options": {
                "A": "Penutupan seluruh atau sebagian tempat usaha, pencabutan izin, hingga pembubaran korporasi",
                "B": "Pemberian keringanan pajak UMKM selama tujuh tahun berturut-turut",
                "C": "Penahanan fisik gedung kantor oleh jaksa selama 50 tahun",
                "D": "Kewajiban menaikkan gaji lembur pegawai menjadi lima kali lipat",
                "E": "Pembatalan akta kelahiran para pemegang saham pendiri",
            },
            "correct": "A",
            "reason": "Pasal 120 UU 1/2023 merinci pidana tambahan bagi korporasi antara lain ganti rugi, pemulihan akibat pidana, penutupan sementara/seluruhnya, pembekuan kegiatan usaha, pencabutan izin, hingga pembubaran.",
            "keywords": ["Pasal 120", "korporasi", "izin"],
        },
        {
            "rule_id": "kuhp_pasal85_sosial",
            "topic": "Pasal 85 UU 1/2023 (Pidana Kerja Sosial)",
            "stem": (
                "Untuk pelanggaran administratif di {city} oleh karyawan {org} bernama {name}, hakim mempertimbangkan pidana kerja sosial Pasal 85 UU 1/2023. "
                "Syarat ancaman pidana serta rentang jam kerja sosial yang benar menurut pasal itu adalah..."
            ),
            "options": {
                "A": "Ancaman penjara di bawah 5 tahun, vonis paling lama enam bulan maupun denda hingga kategori II, berdurasi 8 sampai 240 jam dan paling lama 8 jam sehari",
                "B": "Ancaman penjara minimal 12 tahun dengan durasi kerja paksa 1.000 jam tanpa batas harian",
                "C": "Berlaku khusus korporasi besar dengan kewajiban denda kategori VIII selama 10 tahun",
                "D": "Hanya untuk tindak pidana makar dengan batas paling singkat 500 jam berturut-turut",
                "E": "Wajib dilaksanakan minimal 16 jam per hari sepanjang 24 bulan tanpa jeda",
            },
            "correct": "A",
            "reason": "Pasal 85 UU 1/2023 menetapkan pidana kerja sosial bagi ancaman penjara kurang dari 5 tahun (vonis <= 6 bulan atau denda maks kategori II), berdurasi 8 hingga 240 jam dan paling lama 8 jam per hari.",
            "keywords": ["Pasal 85", "240 jam", "8 jam"],
        },
        {
            "rule_id": "kuhp_pasal624_berlaku",
            "topic": "Pasal 624 UU 1/2023 (Tanggal Berlaku Efektif)",
            "stem": (
                "Tim kepatuhan {org} di {city} bersama {name} menyusun jadwal sosialisasi UU 1/2023 yang diundangkan tanggal 2 Januari 2023. "
                "Berdasarkan ketentuan penutup Pasal 624 UU 1/2023, waktu mulai berlakunya kitab tersebut yakni..."
            ),
            "options": {
                "A": "Setelah 3 tahun sejak diundangkan yaitu 2 Januari 2026",
                "B": "Langsung berlaku pada Januari 2023 tanpa masa transisi",
                "C": "Setelah 5 tahun sejak pengesahan yakni Januari 2028",
                "D": "Mulai berlaku serentak pada Oktober 2024 bersama UU PDP",
                "E": "Menunggu terbitnya peraturan daerah di setiap kabupaten",
            },
            "correct": "A",
            "reason": "Pasal 624 UU 1/2023 menetapkan Undang-Undang ini mulai berlaku setelah 3 (tiga) tahun terhitung sejak tanggal diundangkan (2 Januari 2023 -> 2 Januari 2026).",
            "keywords": ["Pasal 624", "2 Januari 2026", "3 (tiga) tahun"],
        },
        {
            "rule_id": "kuhp_pasal433_fitnah_aduan",
            "topic": "Pasal 433-440 UU 1/2023 (Pencemaran & Delik Aduan)",
            "stem": (
                "Karyawan {org} di {city} merasa nama baiknya diserang melalui tulisan yang disebarkan oleh pihak luar, lalu {name} menanyakan sifat penuntutan Pasal 433-440 UU 1/2023. "
                "Tindak pidana pencemaran dan fitnah terhadap orang perseorangan itu hanya dapat dituntut apabila..."
            ),
            "options": {
                "A": "Terdapat pengaduan resmi dari pihak korban yang diserang kehormatannya karena merupakan delik aduan",
                "B": "Penyidik langsung memproses tanpa memerlukan laporan dari korban bersangkutan",
                "C": "Diajukan gugatan wanprestasi ke pengadilan hubungan industrial setempat",
                "D": "Korban membayar jaminan pidana denda kategori IV terlebih dahulu",
                "E": "Dilakukan pemutusan hubungan kerja sepihak oleh bagian SDM perusahaan",
            },
            "correct": "A",
            "reason": "Pasal 440 UU 1/2023 menegaskan tindak pidana penghinaan dan pencemaran Pasal 433-439 hanya dapat dituntut atas pengaduan dari orang yang terkena tindak pidana (delik aduan).",
            "keywords": ["Pasal 440", "delik aduan", "pengaduan"],
        },
        {
            "rule_id": "kuhp_pasal81_denda_bayar",
            "topic": "Pasal 81-82 UU 1/2023 (Pelaksanaan & Angsuran Pidana Denda)",
            "stem": (
                "Sesudah hakim menjatuhkan pidana denda terhadap {name} terkait pelanggaran usaha {org} di {city}, muncul kendala likuiditas pembayaran tunai seketika. "
                "Berdasarkan Pasal 81 UU 1/2023, bila terpidana tidak langsung melunasi denda pada waktunya maka..."
            ),
            "options": {
                "A": "Denda dapat dicicil sesuai jangka waktu putusan atau diambil dari penyitaan serta lelang kekayaan maupun pendapatan",
                "B": "Terpidana otomatis dibebaskan dari segala utang perdata dan kewajiban hukum",
                "C": "Hukuman berubah otomatis menjadi penyitaan paspor seumur hidup tanpa sidang",
                "D": "Kewajiban denda dialihkan menjadi upah lembur wajib 1/173 sebulan penuh",
                "E": "Denda dinaikkan seratus kali lipat melewati kategori VIII tanpa batas",
            },
            "correct": "A",
            "reason": "Pasal 81-82 UU 1/2023 mengatur pidana denda dapat dibayar dengan cara mengangsur dan apabila tidak dibayar dalam jangka waktu yang ditentukan, kekayaan atau pendapatan terpidana dapat disita dan dilelang oleh jaksa.",
            "keywords": ["Pasal 81", "mengangsur", "disita"],
        },
    ],
    "validation": [
        {
            "rule_id": "kuhp_val_death100",
            "topic": "Pasal 100 KUHP Baru (Pidana Mati Masa Percobaan)",
            "stem": (
                "Dalam seminar hukum pidana di {city} bersama {org}, {name} mengkaji sifat khusus pidana mati di Pasal 100 KUHP Baru 2023 apabila terdakwa menyesal serta ada harapan perbaikan diri. "
                "Lama masa percobaan pidana mati yang wajib dijalani terpidana adalah..."
            ),
            "options": {
                "A": "10 tahun sebelum dapat diubah menjadi seumur hidup bila berkelakuan baik",
                "B": "2 tahun tanpa kemungkinan pengurangan hukuman apa pun",
                "C": "25 tahun pengasingan sebelum putusan kasasi diperiksa",
                "D": "6 bulan masa kerja sosial di lembaga pemasyarakatan",
                "E": "5 tahun percobaan khusus tindak pidana ringan saja",
            },
            "correct": "A",
            "reason": "Pasal 100 UU 1/2023 menetapkan pidana mati dijatuhkan dengan masa percobaan 10 tahun jika terdakwa menunjukkan rasa menyesal dan ada harapan memperbaiki diri atau perannya tidak terlalu penting.",
            "keywords": ["Pasal 100", "10 tahun", "percobaan"],
        },
        {
            "rule_id": "kuhp_val_livinglaw2",
            "topic": "Pasal 1 & 2 KUHP Baru (Asas Legalitas & Hukum yang Hidup)",
            "stem": (
                "Tokoh masyarakat bersama {org} di {city} membahas keberlakuan hukum yang hidup di masyarakat (living law) pada Pasal 2 KUHP Baru 2023 terhadap sengketa adat {name}. "
                "Agar ketentuan hukum adat tidak tertulis itu dapat berlaku sah, batas konstitusionalnya wajib sesuai..."
            ),
            "options": {
                "A": "Nilai Pancasila, UUD 1945, hak asasi manusia, dan asas hukum umum",
                "B": "Keputusan sepihak ketua panitia acara tanpa dasar hukum",
                "C": "Tarif denda komersial yang ditetapkan asosiasi pedagang",
                "D": "Ketentuan anggaran dasar perusahaan swasta lokal",
                "E": "Kebijakan internal perusahaan induk di luar negeri",
            },
            "correct": "A",
            "reason": "Pasal 2 ayat (2) UU 1/2023 menegaskan hukum yang hidup dalam masyarakat berlaku sepanjang sesuai nilai Pancasila, UUD 1945, HAM, dan asas hukum umum yang diakui masyarakat bangsa-bangsa.",
            "keywords": ["Pasal 2", "Pancasila", "HAM"],
        },
        {
            "rule_id": "kuhp_val_pokok65",
            "topic": "Pasal 65 KUHP Baru (Lima Pidana Pokok)",
            "stem": (
                "{name} menyusun ringkasan jenis pidana pokok pada Pasal 65 KUHP Baru 2023 untuk pelatihan tim kepatuhan {org} di {city}. "
                "Dua bentuk pidana pokok alternatif selain penjara, tutupan, dan denda dalam pasal tersebut yaitu..."
            ),
            "options": {
                "A": "Pidana pengawasan serta pidana kerja sosial",
                "B": "Pidana kurungan badan serta penyitaan paspor permanen",
                "C": "Pidana pengasingan pulau serta pencabutan hak waris",
                "D": "Pidana denda pajak berganda serta skorsing kontrak kerja",
                "E": "Pidana tahanan kota seumur hidup serta kerja paksa",
            },
            "correct": "A",
            "reason": "Pasal 65 ayat (1) UU 1/2023 menetapkan lima jenis pidana pokok: pidana penjara, pidana tutupan, pidana pengawasan, pidana denda, dan pidana kerja sosial.",
            "keywords": ["Pasal 65", "pengawasan", "kerja sosial"],
        },
    ],
    "test": [
        {
            "rule_id": "kuhp_tst_presiden220",
            "topic": "Pasal 218-220 UU 1/2023 (Delik Aduan Kehormatan Presiden)",
            "stem": (
                "Seorang aktivis di {city} didakwa melakukan penyerangan kehormatan terhadap Presiden dalam siaran daring oleh pelapor swasta {org} tanpa adanya surat pengaduan Presiden sendiri, sehingga kuasa hukum {name} mengajukan eksepsi. "
                "Berdasarkan Kitab Pidana Baru UU No. 1 Th. 2023 Pasal 220, status penuntutan perkara tersebut adalah..."
            ),
            "options": {
                "A": "Tidak sah karena merupakan delik aduan yang wajib diadukan tertulis oleh Presiden atau Wakil Presiden",
                "B": "Sah dijalankan otomatis oleh penyidik tanpa menunggu pengaduan pihak mana pun",
                "C": "Tetap diproses sepanjang terdapat petisi dari seratus warga setempat",
                "D": "Otomatis berubah menjadi sengketa konsumen di pengadilan niaga",
                "E": "Wajib dijatuhi pidana mati masa percobaan sepuluh tahun",
            },
            "correct": "A",
            "reason": "Pasal 220 ayat (1) dan (2) UU 1/2023 menegaskan tindak pidana Pasal 218 dan Pasal 219 hanya dapat dituntut atas dasar pengaduan secara tertulis oleh Presiden atau Wakil Presiden.",
            "keywords": ["Pasal 220", "delik aduan", "tertulis"],
        },
        {
            "rule_id": "kuhp_tst_family476",
            "topic": "Pasal 476 & 481 UU 1/2023 (Pencurian/Penggelapan Keluarga)",
            "stem": (
                "{name} melaporkan dugaan penggelapan uang kas pribadi miliknya yang dilakukan saudara kandung dalam lingkup keluarga di {city} (di luar urusan {org}). "
                "Menurut Kitab Pidana Baru UU No. 1 Th. 2023, sifat penuntutan penggelapan antar keluarga sedarah derajat kedua ialah..."
            ),
            "options": {
                "A": "Delik aduan yang penuntutannya mensyaratkan pengaduan dari pihak keluarga korban",
                "B": "Bebas dari segala bentuk pertanggungjawaban pidana maupun perdata",
                "C": "Langsung dikategorikan kejahatan korporasi berlipat denda",
                "D": "Tunduk sepenuhnya pada peraturan lembur ketenagakerjaan",
                "E": "Hanya bisa diadili apabila kerugian melebihi kategori VIII",
            },
            "correct": "A",
            "reason": "Pasal 481 jo. Pasal 476-480 UU 1/2023 mengatur pencurian dan penggelapan yang dilakukan terhadap pasangan tidak pisah harta atau keluarga sedarah/semenda garis lurus maupun menyamping derajat kedua merupakan delik aduan.",
            "keywords": ["delik aduan", "keluarga", "1/2023"],
        },
        {
            "rule_id": "kuhp_tst_social85_elig",
            "topic": "Pasal 85 UU 1/2023 (Syarat Pidana Kerja Sosial)",
            "stem": (
                "Hakim di {city} hendak menjatuhkan pidana kerja sosial kepada pekerja magang {org} yang sebelumnya dituntut tindak pidana oleh {name}. "
                "Mengacu pada Pasal 85 Kitab Pidana Baru UU No. 1 Th. 2023, syarat ancaman pidana maksimal dari pasal yang didakwakan ialah..."
            ),
            "options": {
                "A": "Diancam pidana penjara kurang dari 5 tahun dan hakim menjatuhkan paling lama 6 bulan atau denda kategori II",
                "B": "Diancam pidana penjara minimal 10 tahun dan tidak ada batas denda",
                "C": "Khusus tindak pidana narkotika berat tanpa batas ancaman hukum",
                "D": "Hanya berlaku untuk pelaku korporasi dengan denda kategori VIII",
                "E": "Minimal ancaman penjara 7 tahun dan denda Rp50 miliar",
            },
            "correct": "A",
            "reason": "Pasal 85 ayat (1) UU 1/2023 mengizinkan pidana kerja sosial bagi terdakwa tindak pidana dengan ancaman penjara kurang dari 5 tahun dan putusan hakim <= 6 bulan penjara atau denda paling banyak kategori II.",
            "keywords": ["Pasal 85", "kurang dari 5 tahun", "6 bulan"],
        },
        {
            "rule_id": "kuhp_tst_effective624",
            "topic": "Pasal 624 UU 1/2023 (Tanggal Efektif 2 Januari 2026)",
            "stem": (
                "Divisi legal {org} di {city} melakukan audit kepatuhan pidana awal 2026 atas permintaan {name}. "
                "Berdasarkan ketentuan penutup Pasal 624 Kitab Pidana Baru UU No. 1 Th. 2023 yang diundangkan pada 2 Januari 2023, undang-undang tersebut mulai berlaku penuh tepat pada..."
            ),
            "options": {
                "A": "Tanggal 2 Januari 2026 atau 3 tahun sejak diundangkan",
                "B": "Tanggal 17 Oktober 2024 bersamaan dengan UU PDP",
                "C": "Tanggal 1 Januari 2025 bersamaan dengan PMK PPN",
                "D": "Tanggal 2 Januari 2028 lima tahun pasca pengundangan",
                "E": "Segera pada hari yang sama saat disahkan DPR tahun 2023",
            },
            "correct": "A",
            "reason": "Pasal 624 UU 1/2023 menetapkan Undang-Undang ini mulai berlaku setelah 3 (tiga) tahun terhitung sejak tanggal diundangkan (2 Januari 2023 -> 2 Januari 2026).",
            "keywords": ["Pasal 624", "2 Januari 2026", "3 (tiga) tahun"],
        },
    ],
}

# Disjoint Civil Contract (KUHPerdata) & Consumer Protection (UU 8/1999) pools
CIVIL_CONSUMER_RULES: dict[str, list[dict[str, object]]] = {
    "train": [
        {
            "rule_id": "civ_1320_subjektif",
            "topic": "Pasal 1320 KUHPerdata (Syarat Subjektif vs Objektif)",
            "stem": (
                "{name} menandatangani perjanjian jual beli dengan {org} di {city} ketika usianya masih di bawah pengampuan tanpa wali yang sah, namun objek barangnya jelas dan halal. "
                "Akibat hukum cacatnya syarat subjektif kecakapan pada Pasal 1320 KUHPerdata adalah..."
            ),
            "options": {
                "A": "Perjanjian dapat dibatalkan melalui permohonan pihak berkepentingan",
                "B": "Perjanjian tetap mengikat mutlak dan mustahil dibatalkan",
                "C": "Pelaku langsung dipenjara lima tahun karena penipuan",
                "D": "Seluruh barang transaksi otomatis disita negara",
                "E": "Transaksi berubah menjadi perjanjian kerja waktu tertentu",
            },
            "correct": "A",
            "reason": "Menurut Pasal 1320 KUHPerdata, tidak terpenuhinya syarat subjektif (sepakat atau kecakapan) membuat perjanjian dapat dibatalkan (vernietigbaar), berbeda dari syarat objektif (batal demi hukum).",
            "keywords": ["1320", "dapat dibatalkan", "subjektif"],
        },
        {
            "rule_id": "civ_1243_wanprestasi",
            "topic": "Pasal 1243 KUHPerdata vs Pasal 1365 KUHPerdata",
            "stem": (
                "{org} di {city} mengikat kontrak pengadaan seragam tertulis bersama {name}, tetapi melewati tenggat pengiriman tiga bulan walau telah ditegur somasi tertulis tanpa alasan sah. "
                "Kualifikasi gugatan perdata yang paling tepat diajukan adalah..."
            ),
            "options": {
                "A": "Wanprestasi atas cidera janji kontraktual sesuai Pasal 1243 KUHPerdata",
                "B": "Perbuatan Melawan Hukum murni tanpa keberadaan perjanjian",
                "C": "Tindak pidana korupsi pengadaan barang pemerintah",
                "D": "Keadaan memaksa otomatis membebaskan seluruh kewajiban",
                "E": "Pembatalan sepihak akibat klausula baku konsumen",
            },
            "correct": "A",
            "reason": "Karena terdapat hubungan perjanjian sah dan salah satu pihak lalai memenuhi prestasi sesudah somasi (Pasal 1238 & 1243 KUHPerdata), gugatannya berdasar wanprestasi, bukan PMH Pasal 1365.",
            "keywords": ["wanprestasi", "1243", "perjanjian"],
        },
        {
            "rule_id": "civ_uupk_18_klausula",
            "topic": "Pasal 18 UU 8/1999 (Klausula Baku Terlarang)",
            "stem": (
                "Karcis parkir resmi {org} di {city} mencantumkan kalimat 'Segala kerusakan atau kehilangan kendaraan milik {name} menjadi tanggung jawab pemilik sepenuhnya dan pengelola tidak dapat dituntut'. "
                "Status klausula pengalihan tanggung jawab menurut Pasal 18 ayat (1) dan (3) UU 8/1999 adalah..."
            ),
            "options": {
                "A": "Dilarang dicantumkan dan dinyatakan batal demi hukum",
                "B": "Sah mengikat penuh berdasarkan asas kebebasan berkontrak mutlak",
                "C": "Hanya berlaku apabila nilai kendaraan di bawah Rp10 juta",
                "D": "Dapat dibatalkan hanya jika konsumen membayar biaya meterai",
                "E": "Sah sepanjang dicetak menggunakan huruf kapital tebal",
            },
            "correct": "A",
            "reason": "Pasal 18 ayat (1) huruf a UU 8/1999 melarang pelaku usaha mencantumkan klausula baku pengalihan tanggung jawab, dan Pasal 18 ayat (3) menyatakan klausula tersebut batal demi hukum.",
            "keywords": ["Pasal 18", "batal demi hukum", "8/1999"],
        },
        {
            "rule_id": "civ_1338_pacta",
            "topic": "Pasal 1338 KUHPerdata (Pacta Sunt Servanda & Itikad Baik)",
            "stem": (
                "{org} dan {name} di {city} meneken kontrak kemitraan logistik yang telah memenuhi keempat syarat Pasal 1320 KUHPerdata, lalu salah satu pihak berniat membatalkan secara sepihak tanpa dasar hukum. "
                "Berdasarkan Pasal 1338 KUHPerdata, kontrak yang sah berlaku sebagai..."
            ),
            "options": {
                "A": "Undang-undang bagi para pembuatnya dan tidak bisa ditarik kembali sepihak tanpa kesepakatan",
                "B": "Rekomendasi tidak mengikat yang bebas diingkari kapan saja",
                "C": "Peraturan daerah yang mengikat seluruh warga kota secara umum",
                "D": "Keputusan pengadilan tata usaha negara tingkat banding",
                "E": "Pedoman moral semata tanpa akibat hukum perdata",
            },
            "correct": "A",
            "reason": "Pasal 1338 ayat (1) dan (2) KUHPerdata menegakkan asas pacta sunt servanda: semua perjanjian yang dibuat secara sah berlaku sebagai undang-undang bagi pembuatnya dan tidak dapat ditarik kembali selain dengan sepakat kedua pihak.",
            "keywords": ["1338", "undang-undang", "pacta sunt servanda"],
        },
        {
            "rule_id": "civ_1244_overmacht",
            "topic": "Pasal 1244-1245 KUHPerdata (Keadaan Memaksa)",
            "stem": (
                "Gempa bumi besar meluluhlantakkan gudang {org} di {city} tepat sebelum jadwal pengiriman pesanan {name}, tanpa ada unsur kesengajaan atau kelalaian debitur sebelumnya. "
                "Apabila debitur berhasil membuktikan peristiwa tidak terduga tersebut sesuai Pasal 1244-1245 KUHPerdata, konsekuensi hukumnya ialah..."
            ),
            "options": {
                "A": "Debitur dibebaskan dari kewajiban mengganti biaya, kerugian, dan bunga akibat keadaan memaksa",
                "B": "Debitur tetap wajib membayar denda keterlambatan tiga kali lipat nilai kontrak",
                "C": "Perjanjian otomatis menjadi batal demi hukum karena sebab terlarang",
                "D": "Kreditur berhak menyita seluruh harta pribadi pengurus perusahaan secara paksa",
                "E": "Perkara beralih menjadi tindak pidana penipuan elektronik",
            },
            "correct": "A",
            "reason": "Pasal 1244 dan 1245 KUHPerdata membebaskan debitur dari penggantian biaya, kerugian, dan bunga bila tidak terpenuhinya perikatan disebabkan keadaan memaksa (overmacht) tanpa itikad buruk.",
            "keywords": ["1245", "keadaan memaksa", "overmacht"],
        },
    ],
    "validation": [
        {
            "rule_id": "civ_val_uupk_18_2_font",
            "topic": "Pasal 18 ayat (2) UU Konsumen 1999 (Format Huruf Kecil)",
            "stem": (
                "{org} di {city} mencetak klausula pengecualian klaim garansi memakai huruf mikro buram di balik resi transaksi {name} sehingga mustahil dibaca jelas. "
                "Pelanggaran bentuk penyajian tersebut diatur khusus dalam UU Konsumen 1999 pada..."
            ),
            "options": {
                "A": "Pasal 18 ayat (2) serta berakibat batal demi hukum",
                "B": "Pasal 1320 KUHPerdata mengenai batas usia dewasa",
                "C": "Pasal 31 PP PHK mengenai tarif upah lembur",
                "D": "Pasal 79 KUHP Baru mengenai kategori denda",
                "E": "Pasal 56 UU PDP mengenai pengiriman data",
            },
            "correct": "A",
            "reason": "Pasal 18 ayat (2) UU 8/1999 melarang pencantuman klausula baku yang letak atau bentuknya sulit terlihat atau tidak dapat dibaca secara jelas, yang berakibat batal demi hukum (ayat 3).",
            "keywords": ["Pasal 18 ayat (2)", "batal demi hukum"],
        },
        {
            "rule_id": "civ_val_uupk_28_burden",
            "topic": "Pasal 28 UU Konsumen 1999 (Pembuktian Terbalik)",
            "stem": (
                "{name} menggugat {org} di {city} atas kerugian konsumsi produk pangan rusak berdasarkan Pasal 19 dan Pasal 28 UU Konsumen 1999. "
                "Beban pembuktian mengenai ada atau tidaknya unsur kesalahan dalam gugatan ganti rugi konsumen berada di pundak..."
            ),
            "options": {
                "A": "Pelaku usaha melalui prinsip pembuktian terbalik",
                "B": "Konsumen korban sepenuhnya tanpa kewajiban produsen",
                "C": "Kurir pengiriman lokal sebagai pihak ketiga netral",
                "D": "Dinas perpajakan daerah tempat barang dijual",
                "E": "Saksi ahli perbankan tanpa keterlibatan penjual",
            },
            "correct": "A",
            "reason": "Pasal 28 UU 8/1999 menetapkan pembuktian terhadap ada tidaknya unsur kesalahan dalam gugatan ganti rugi Pasal 19 merupakan beban dan tanggung jawab pelaku usaha.",
            "keywords": ["Pasal 28", "pelaku usaha", "pembuktian"],
        },
        {
            "rule_id": "civ_val_1320_objektif",
            "topic": "Pasal 1320 KUHPerdata (Sebab Tidak Halal)",
            "stem": (
                "Nota kesepakatan di {city} antara oknum mitra dan {org} yang ditelaah {name} memuat perjanjian jual beli barang selundupan ilegal tanpa izin edar resmi. "
                "Karena melanggar syarat keempat Pasal 1320 KUHPerdata, sifat perjanjian tersebut adalah..."
            ),
            "options": {
                "A": "Batal demi hukum sehingga dianggap tidak pernah ada",
                "B": "Tetap sah berlaku asalkan kedua pihak dewasa dan sepakat",
                "C": "Hanya dapat dibatalkan bila pengadilan negeri menolak gugatan",
                "D": "Berlaku sementara sampai kontrak diperpanjang tahun depan",
                "E": "Sah secara perdata sepanjang pajaknya dibayar penuh",
            },
            "correct": "A",
            "reason": "Sebab yang halal adalah syarat objektif Pasal 1320 jo. Pasal 1335-1337 KUHPerdata; pelanggarannya menyebabkan perjanjian batal demi hukum (nietig van rechtswege).",
            "keywords": ["batal demi hukum", "1320", "sebab"],
        },
    ],
    "test": [
        {
            "rule_id": "civ_tst_pmh_not_contract",
            "topic": "Pasal 1365 KUHPerdata (PMH Tanpa Hubungan Kontrak)",
            "stem": (
                "Truk milik {org} menabrak serta merusak pagar ruko milik {name} di {city} akibat kelalaian rem pengemudi tanpa adanya ikatan kontrak apa pun di antara keduanya. "
                "Dasar tuntutan kompensasi perdata yang paling akurat sesuai KUHPerdata yakni..."
            ),
            "options": {
                "A": "Gugatan Perbuatan Melawan Hukum berdasarkan Pasal 1365 KUHPerdata",
                "B": "Gugatan wanprestasi karena pelanggaran jadwal serah terima barang",
                "C": "Klaim klausula baku berdasarkan UU No. 8 Th. 1999",
                "D": "Permohonan kompensasi akhir kontrak PKWT PP 35/2021",
                "E": "Kewajiban pelaporan insiden kebocoran data Pasal 46 UU PDP",
            },
            "correct": "A",
            "reason": "Tidak terdapat hubungan kontraktual antara korban dan pelaku, namun terdapat perbuatan melanggar hukum, kesalahan, kerugian, dan hubungan kausalitas sehingga tepat digugat sebagai Perbuatan Melawan Hukum (PMH) Pasal 1365 KUHPerdata.",
            "keywords": ["1365", "Perbuatan Melawan Hukum", "tanpa"],
        },
        {
            "rule_id": "civ_tst_uupk_18_1d",
            "topic": "Pasal 18 ayat (1) huruf d UU 8/1999 (Kuasa Sepihak Angsuran)",
            "stem": (
                "Formulir kredit barang elektronik {org} di {city} mewajibkan {name} menandatangani surat kuasa mutlak yang memberi hak sepihak pelaku usaha menyita barang angsuran tanpa proses hukum. "
                "Ketentuan Regulasi Konsumen UU No. 8 Th. 1999 mengenai klausula pemberian kuasa sepihak tersebut berbunyi..."
            ),
            "options": {
                "A": "Dilarang keras pada Pasal 18 ayat (1) huruf d serta batal demi hukum",
                "B": "Diperbolehkan penuh apabila disaksikan dua petugas kasir toko",
                "C": "Sah berlaku bila cicilan menunggak melebihi tiga hari kalender",
                "D": "Hanya dilarang bagi transaksi tunai di atas Rp500 juta",
                "E": "Berubah menjadi sanksi kerja sosial maksimal 240 jam",
            },
            "correct": "A",
            "reason": "Pasal 18 ayat (1) huruf d UU 8/1999 melarang pencantuman klausula yang menyatakan pemberian kuasa dari konsumen kepada pelaku usaha secara langsung maupun tidak langsung untuk melakukan tindakan sepihak atas barang yang dibeli secara angsuran, dan ayat (3) menyatakannya batal demi hukum.",
            "keywords": ["Pasal 18", "kuasa", "batal demi hukum"],
        },
        {
            "rule_id": "civ_tst_uupk_8_label",
            "topic": "Pasal 8 UU 8/1999 (Larangan Barang Tanpa Label Bahasa Indonesia)",
            "stem": (
                "Inspeksi pengawasan mutu di {city} menemukan {org} memperdagangkan suplemen kemasan impor tanpa mencantumkan label berbahasa Indonesia maupun tanggal kedaluwarsa saat dibeli {name}. "
                "Larangan memperdagangkan barang tanpa label berbahasa Indonesia beserta akibat hukumnya diatur pada Regulasi Konsumen UU No. 8 Th. 1999..."
            ),
            "options": {
                "A": "Pasal 8 ayat (1) huruf j dan huruf g dengan ancaman pidana hingga 5 tahun atau denda Rp2 miliar",
                "B": "Pasal 1338 BW mengenai kebebasan memilih bahasa kemasan",
                "C": "Pasal 57 Regulasi PDP perihal denda dua persen",
                "D": "Pasal 31 Aturan PHK perihal penghitungan upah sejam lembur",
                "E": "Pasal 60 Beleid UMKM perihal pembebasan pajak",
            },
            "correct": "A",
            "reason": "Pasal 8 ayat (1) huruf g dan j UU 8/1999 melarang pelaku usaha memproduksi/memperdagangkan barang yang tidak mencantumkan tanggal kedaluwarsa maupun tidak memasang label berbahasa Indonesia, diancam pidana Pasal 62 (maks 5 tahun penjara atau denda Rp2 miliar).",
            "keywords": ["Pasal 8", "label", "5 tahun"],
        },
        {
            "rule_id": "civ_tst_1320_fraud",
            "topic": "Pasal 1321 jo. 1328 KUHPerdata (Penipuan / Bedrog dalam Kesepakatan)",
            "stem": (
                "{org} sengaja memalsukan sertifikat keaslian mesin guna membujuk {name} di {city} meneken kontrak pembelian bernilai tinggi yang mustahil disetujui bila fakta sebenarnya terungkap. "
                "Di bawah Pasal 1320, 1321, dan 1328 KUHPerdata, cacat kehendak berupa penipuan (bedrog) mengakibatkan..."
            ),
            "options": {
                "A": "Kesepakatan menjadi cacat subjektif sehingga pihak korban berhak menuntut pembatalan kontrak beserta ganti rugi",
                "B": "Kontrak tetap sah permanen dan pembeli dilarang mengajukan pembatalan",
                "C": "Pembeli wajib melunasi sisa angsuran sebelum mengadu ke pengadilan",
                "D": "Transaksi berubah otomatis menjadi perjanjian sewa menyewa biasa",
                "E": "Pelaku cukup mengganti kemasan produk tanpa kewajiban pengembalian dana",
            },
            "correct": "A",
            "reason": "Pasal 1321 jo. 1328 KUHPerdata menyatakan tidak ada sepakat yang sah bila diberikan karena penipuan (bedrog); sebagai cacat syarat subjektif Pasal 1320, pihak yang dirugikan berhak menuntut pembatalan perjanjian dan ganti rugi.",
            "keywords": ["penipuan", "pembatalan", "1321"],
        },
    ],
}

# Disjoint conceptual labor law rules (used in labor conceptual subset)
LABOR_CONCEPT_RULES: dict[str, list[dict[str, object]]] = {
    "train": [
        {
            "rule_id": "lab_pkwt_max5y",
            "topic": "Pasal 8 PP 35/2021 (Batas Jangka Waktu PKWT)",
            "stem": (
                "Staf HR {org} di {city} menyusun rancangan kontrak kerja waktu tertentu (PKWT) berdasarkan jangka waktu bagi {name}. "
                "Menurut Pasal 8 PP 35/2021, durasi maksimal keseluruhan PKWT beserta perpanjangannya tidak boleh melampaui..."
            ),
            "options": {
                "A": "5 tahun",
                "B": "2 tahun",
                "C": "3 tahun",
                "D": "10 tahun",
                "E": "1 tahun",
            },
            "correct": "A",
            "reason": "Pasal 8 ayat (1) PP 35/2021 menetapkan PKWT berdasarkan jangka waktu dapat dibuat paling lama 5 (lima) tahun termasuk perpanjangannya.",
            "keywords": ["Pasal 8", "5 (lima) tahun", "PKWT"],
        },
        {
            "rule_id": "lab_lembur_max4h",
            "topic": "Pasal 26 PP 35/2021 (Batas Maksimal Jam Lembur)",
            "stem": (
                "{org} di {city} meminta {name} melaksanakan kerja lembur pada hari kerja normal. "
                "Berdasarkan Pasal 26 PP 35/2021 jo. UU Cipta Kerja, batas maksimal waktu kerja lembur ialah..."
            ),
            "options": {
                "A": "Paling lama 4 jam dalam 1 hari dan 18 jam dalam 1 minggu",
                "B": "Paling lama 2 jam dalam 1 hari dan 8 jam dalam 1 minggu",
                "C": "Paling lama 8 jam dalam 1 hari dan 40 jam dalam 1 minggu",
                "D": "Tanpa batas jam sepanjang mendapat persetujuan lisan",
                "E": "Paling lama 6 jam dalam 1 hari dan 30 jam dalam 1 minggu",
            },
            "correct": "A",
            "reason": "Pasal 26 ayat (1) PP 35/2021 membatasi kerja lembur paling lama 4 jam per hari dan 18 jam per minggu.",
            "keywords": ["4 jam", "18 jam", "PP 35/2021"],
        },
        {
            "rule_id": "lab_uph_komponen",
            "topic": "Pasal 40 ayat (4) PP 35/2021 (Komponen UPH)",
            "stem": (
                "Saat menghitung hak PHK {name} di {org} ({city}), tim legal menelaah hak Uang Penggantian Hak (UPH) menurut Pasal 40 ayat (4) PP 35/2021. "
                "Komponen resmi yang tergolong ke dalam UPH meliputi..."
            ),
            "options": {
                "A": "Cuti tahunan yang belum diambil dan belum gugur, biaya pulang ke tempat diterima bekerja, serta hal lain dalam perjanjian",
                "B": "Tambahan bonus tetap 15% otomatis di atas uang pesangon untuk semua alasan PHK",
                "C": "Penggantian tunjangan makan harian tidak tetap selama lima tahun ke depan",
                "D": "Kompensasi wajib sebesar 12 bulan upah bagi pekerja PKWTT yang mengundurkan diri",
                "E": "Pengembalian seluruh iuran jaminan kecelakaan kerja dari kas negara",
            },
            "correct": "A",
            "reason": "Pasal 40 ayat (4) PP 35/2021 merinci UPH meliputi cuti tahunan yang belum diambil/gugur, biaya/ongkos pulang pekerja dan keluarganya ke tempat diterima bekerja, serta hal-hal lain yang ditetapkan dalam PK/PP/PKB.",
            "keywords": ["cuti tahunan", "ongkos pulang", "40"],
        },
        {
            "rule_id": "lab_trn_up_cap8y",
            "topic": "Pasal 40 ayat (2) PP 35/2021 (Plafon Maksimal Uang Pesangon)",
            "stem": (
                "Bagian keuangan {org} di {city} menyusun tabel perhitungan pesangon dasar bagi {name} sesuai Pasal 40 ayat (2) PP 35/2021. "
                "Berapakah batas paling tinggi Uang Pesangon (UP) dasar sebelum dikalikan alasan PHK untuk pekerja dengan masa kerja 8 tahun atau lebih?"
            ),
            "options": {
                "A": "Sembilan bulan gaji tetap",
                "B": "Sepuluh bulan gaji tetap",
                "C": "Dua belas bulan gaji tetap",
                "D": "Enam bulan gaji tetap",
                "E": "Lima belas bulan gaji tetap",
            },
            "correct": "A",
            "reason": "Pasal 40 ayat (2) PP 35/2021 menetapkan besaran Uang Pesangon naik 1 bulan tiap tahun masa kerja dan mencapai plafon tertinggi 9 bulan upah bagi pekerja bermasa kerja 8 tahun atau lebih.",
            "keywords": ["9 bulan upah", "Pasal 40", "8 tahun"],
        },
    ],
    "validation": [
        {
            "rule_id": "lab_val_pkwt_probation",
            "topic": "Pasal 58 UU Ketenagakerjaan jo. PP PHK 2021 (Larangan Masa Percobaan PKWT)",
            "stem": (
                "{org} di {city} memasukkan klausula masa percobaan (probation) tiga bulan tanpa kompensasi ke dalam kontrak PKWT milik {name}. "
                "Akibat hukum pencantuman masa percobaan di perjanjian kerja waktu tertentu yakni..."
            ),
            "options": {
                "A": "Syarat masa percobaan batal demi hukum dan masa kerjanya tetap dihitung penuh",
                "B": "Kontrak tetap sah menjalankan masa percobaan maksimal enam bulan",
                "C": "Pekerja hanya memperoleh separuh upah minimum provinsi selama percobaan",
                "D": "Perusahaan bebas mengakhiri kontrak tanpa membayar hak sama sekali",
                "E": "Kontrak beralih menjadi pemborongan lepas non-ketenagakerjaan",
            },
            "correct": "A",
            "reason": "Pasal 58 UU 13/2003 jo. Pasal 12 PP 35/2021 melarang PKWT mensyaratkan masa percobaan; jika tetap dicantumkan, masa percobaan batal demi hukum dan masa kerja tetap dihitung.",
            "keywords": ["batal demi hukum", "masa percobaan", "PKWT"],
        },
    ],
    "test": [
        {
            "rule_id": "lab_tst_upmk_cap24",
            "topic": "Pasal 40 ayat (3) Aturan PHK PP No. 35 Th. 2021 (Plafon Tertinggi UPMK)",
            "stem": (
                "Karyawan senior {name} di {org} wilayah {city} telah mengabdi selama 27 tahun penuh tanpa putus sebelum mengalami pemutusan hubungan kerja. "
                "Berdasarkan ketentuan tabel Uang Penghargaan Masa Kerja (UPMK) Pasal 40 ayat (3) Peraturan Pemerintah Nomor 35 Tahun 2021, jumlah bulan upah UPMK tertinggi bagi pengabdian 24 tahun ke atas ialah..."
            ),
            "options": {
                "A": "10 bulan upah",
                "B": "9 bulan upah",
                "C": "12 bulan upah",
                "D": "8 bulan upah",
                "E": "14 bulan upah",
            },
            "correct": "A",
            "reason": "Pasal 40 ayat (3) PP 35/2021 menetapkan UPMK tertinggi sebesar 10 bulan upah bagi pekerja dengan masa kerja 24 tahun atau lebih.",
            "keywords": ["10 bulan upah", "24 tahun", "UPMK"],
        },
        {
            "rule_id": "lab_tst_resign50",
            "topic": "Pasal 50 PP 35/2021 (Hak Pekerja Mengundurkan Diri)",
            "stem": (
                "Pegawai PKWTT {name} di {org} ({city}) mengajukan pengunduran diri secara tertulis atas kemauan sendiri 30 hari sebelumnya tanpa kewajiban ikatan dinas. "
                "Menurut Pasal 50 Peraturan Pemerintah Nomor 35 Tahun 2021, komponen hak yang diterima pekerja mengundurkan diri tersebut terbatas pada..."
            ),
            "options": {
                "A": "Uang Penggantian Hak (UPH) ditambah uang pisah bila diatur dalam perjanjian kerja, peraturan perusahaan, atau PKB",
                "B": "Dua kali Uang Pesangon penuh beserta satu kali Uang Penghargaan Masa Kerja",
                "C": "Satu koma tujuh puluh lima kali Uang Pesangon layaknya batas usia pensiun",
                "D": "Kompensasi PKWT dua belas kali gaji pokok termasuk tunjangan makan harian",
                "E": "Bebas potongan pajak penghasilan beserta denda administrasi dua persen omzet",
            },
            "correct": "A",
            "reason": "Pasal 50 PP 35/2021 menetapkan pekerja yang mengundurkan diri atas kemauan sendiri dan memenuhi syarat berhak atas UPH sesuai Pasal 40 ayat (4) serta uang pisah yang besarannya diatur dalam PK, PP, atau PKB (tanpa UP dan UPMK).",
            "keywords": ["Pasal 50", "uang pisah", "UPH"],
        },
        {
            "rule_id": "lab_tst_pkwt_early17",
            "topic": "Pasal 17 PP 35/2021 (Pengakhiran Dini Kontrak PKWT)",
            "stem": (
                "Pihak manajemen {org} di {city} memutus kontrak PKWT dua tahun milik {name} tepat ketika kontrak baru berjalan sembilan bulan secara sepihak bukan karena kesalahan pekerja. "
                "Mengacu Pasal 17 Peraturan Pemerintah Nomor 35 Tahun 2021 jo. Pasal 62 UU Ketenagakerjaan, kewajiban pengusaha meliputi..."
            ),
            "options": {
                "A": "Membayar ganti rugi upah hingga akhir jangka waktu kontrak dan uang kompensasi dihitung atas masa kerja yang telah dijalani",
                "B": "Hanya menyerahkan surat keterangan pengalaman kerja tanpa pembayaran apa pun",
                "C": "Mengenakan sanksi denda kategori VIII kepada pekerja bersangkutan",
                "D": "Menahan sisa upah sembilan bulan sampai putusan pidana kerja sosial terbit",
                "E": "Membayar separuh upah lembur hari libur nasional sebanyak dua ratus empat puluh jam",
            },
            "correct": "A",
            "reason": "Pasal 17 PP 35/2021 mewajibkan pengusaha tetap membayar uang kompensasi PKWT proporsional jangka waktu yang telah dilaksanakan di samping kewajiban ganti rugi sisa masa kontrak Pasal 62 UU 13/2003.",
            "keywords": ["Pasal 17", "ganti rugi", "kompensasi"],
        },
        {
            "rule_id": "lab_tst_efisiensi_ratio",
            "topic": "Pasal 43 ayat (1) vs (2) PP 35/2021 (PHK Efisiensi)",
            "stem": (
                "Dalam rapat restrukturisasi {org} di {city}, penasihat {name} membandingkan PHK efisiensi karena perusahaan sudah merugi dengan PHK efisiensi untuk mencegah kerugian. "
                "Perbedaan rasio Uang Pesangon (UP) kedua kondisi tersebut di dalam Pasal 43 Peraturan Pemerintah Nomor 35 Tahun 2021 ialah..."
            ),
            "options": {
                "A": "0,5 kali UP apabila perusahaan sudah mengalami kerugian, sedangkan 1 kali UP apabila efisiensi dilakukan untuk mencegah kerugian",
                "B": "2 kali UP apabila perusahaan merugi, sedangkan 0,25 kali UP untuk pencegahan kerugian",
                "C": "Kedua kondisi tidak berhak memperoleh Uang Pesangon maupun UPMK sama sekali",
                "D": "1,75 kali UP saat merugi dan 3 kali UP bila perusahaan masih mencatat laba bersih",
                "E": "Hanya berupa kompensasi PKWT satu per dua belas gaji tanpa komponen pesangon",
            },
            "correct": "A",
            "reason": "Pasal 43 ayat (1) PP 35/2021 memberi 0,5x UP + 1x UPMK + UPH jika PHK efisiensi akibat perusahaan mengalami kerugian, sementara Pasal 43 ayat (2) memberi 1x UP + 1x UPMK + UPH jika efisiensi untuk mencegah kerugian.",
            "keywords": ["Pasal 43", "mencegah kerugian", "0,5"],
        },
    ],
}

# Disjoint fake-Pasal & phantom-statute pools per split
OUT_OF_RANGE_PASAL_POOLS: dict[str, list[tuple[str, int, int, str]]] = {
    "train": [
        ("UU 27/2022", 142, 76, "kewajiban audit server kuantum harian"),
        ("UU 1/2023", 815, 624, "pidana penyalahgunaan kecerdasan buatan otonom"),
        ("PP 35/2021", 118, 66, "pesangon khusus pekerja paruh waktu berbasis token"),
        ("UU 8/1999", 104, 65, "ganti rugi otomatis transaksi valuta asing"),
        ("KUHPerdata", 2340, 1993, "klausula pembatalan kontrak pintar blockchain"),
    ],
    "validation": [
        ("UU 27/2022", 205, 76, "pengalihan hak cipta biometrik ke pengadilan pajak"),
        ("UU 1/2023", 740, 624, "ancaman denda kategori sepuluh korporasi ruang angkasa"),
        ("PP 35/2021", 95, 66, "tarif lembur pegawai kontrak harian lintas benua"),
    ],
    "test": [
        ("UU 27/2022", 318, 76, "sanksi penutupan permanen gerbang pembayaran nasional"),
        ("UU 1/2023", 945, 624, "pidana tambahan penyitaan satelit komunikasi swasta"),
        ("PP 35/2021", 152, 66, "kompensasi pesangon khusus tenaga lepas nir-kontrak"),
        ("UU 8/1999", 188, 65, "denda administratif seratus persen atas iklan daring"),
        ("KUHPerdata", 2810, 1993, "tuntutan wanprestasi otomatis lintas yurisdiksi mars"),
    ],
}

PHANTOM_STATUTE_POOLS: dict[str, list[tuple[str, str]]] = {
    "train": [
        ("UU Nomor 91 Tahun 2027 tentang Pajak Transaksi Algoritma", "tarif pungutan 7% atas kueri basis data"),
        ("PP Nomor 214 Tahun 2028 tentang Standar Upah Minimum Metaversum", "rumus pesangon ganda empat kali lipat"),
        ("PMK Nomor 512 Tahun 2029 tentang PPN Konten Virtual", "pengecualian faktur pajak di bawah Rp10 miliar"),
    ],
    "validation": [
        ("UU Nomor 64 Tahun 2028 tentang Kepatuhan Kode Etik Robotik", "denda tetap Rp8 miliar per insiden"),
        ("PP Nomor 189 Tahun 2027 tentang Asuransi Kontrak Elektronik Nasional", "pembebasan bea meterai otomatis"),
    ],
    "test": [
        ("UU Nomor 83 Tahun 2029 tentang Tata Kelola Data Kuantum", "batas pelaporan insiden 96 jam kerja"),
        ("PP Nomor 275 Tahun 2028 tentang Pesangon Otomasi Industri", "pengali pesangon lima kali gaji pokok"),
        ("PMK Nomor 640 Tahun 2027 tentang Pajak Imbalan Aset Sintetis", "tarif PPh Final khusus sebesar 1,25%"),
    ],
}

CROSS_STATUTE_SWAP_POOLS: dict[str, list[dict[str, str]]] = {
    "train": [
        {
            "claimed": "Pasal 46 UU 8/1999",
            "claimed_topic": "kewajiban pelaporan kebocoran data pribadi 3 x 24 jam",
            "truth": "Pasal 46 UU 8/1999 mengatur pemeriksaan sengketa konsumen di BPSK, sedangkan notifikasi 3 x 24 jam diatur di Pasal 46 UU 27/2022.",
        },
        {
            "claimed": "Pasal 1320 KUHP Nasional (UU 1/2023)",
            "claimed_topic": "empat syarat sah perjanjian perdata",
            "truth": "UU 1/2023 hanya memuat hingga Pasal 624; empat syarat sah perjanjian tercantum pada Pasal 1320 KUHPerdata.",
        },
    ],
    "validation": [
        {
            "claimed": "Pasal 57 PP 35/2021",
            "claimed_topic": "denda administratif paling tinggi 2% pendapatan tahunan pelanggaran data pribadi",
            "truth": "Pasal 57 PP 35/2021 mengatur hak PHK pekerja meninggal dunia, bukan denda PDP 2% (yang ada di Pasal 57 UU 27/2022).",
        },
    ],
    "test": [
        {
            "claimed": "Pasal 1365 UU 8/1999",
            "claimed_topic": "gugatan Perbuatan Melawan Hukum perdata umum",
            "truth": "UU 8/1999 hanya memiliki 65 pasal; Perbuatan Melawan Hukum diatur dalam Pasal 1365 KUHPerdata.",
        },
        {
            "claimed": "Pasal 40 ayat (2) UU 27/2022",
            "claimed_topic": "tabel besaran bulan Uang Pesangon karyawan PHK",
            "truth": "Tabel Uang Pesangon tercantum di Pasal 40 ayat (2) PP 35/2021, sedangkan Pasal 40 UU 27/2022 mengatur kewajiban pencatatan pemrosesan Data Pribadi.",
        },
        {
            "claimed": "Pasal 18 ayat (3) UU 1/2023",
            "claimed_topic": "batal demi hukum klausula baku pengalihan tanggung jawab konsumen",
            "truth": "Klausula baku batal demi hukum diatur dalam Pasal 18 ayat (3) UU 8/1999 (UUPK), bukan Pasal 18 UU 1/2023.",
        },
    ],
}
