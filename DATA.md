# DATA.md — Pemetaan Data Pribadi Modul `knr_order`

| Tanggal | Perubahan |
|---|---|
| 2026-12-05 | Pemetaan pertama untuk modul `knr_order` versi 17.0.1.7.0 (CR-01, CR-02, CR-03). Masa simpan dan prosedur insiden masih berupa usulan yang perlu disahkan Direktur Operasional. |

> Dokumen ini adalah pemetaan kesadaran pelindungan data untuk sistem pesanan institusi Kedai Nyonya Rumah (KNR), **bukan opini hukum**. Acuannya UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi (UU PDP) dan kebutuhan kepatuhan CR-01 sampai CR-03 pada dokumen kebutuhan (M3).

## Ringkasan

- Data pribadi utama adalah **narahubung klien institusi** (nama, nomor kontak, email, alamat) dan **identitas pegawai** pengguna sistem.
- Narahubung, nomor kontak, email, dan alamat klien dibatasi di tingkat field untuk lima peran yang membutuhkannya (CR-01). Kepala Cake Shop, Bakery, dan Dapur Saji tidak dapat membacanya.
- Sistem tidak menyimpan resep, data kepegawaian, atau data pembayaran (CR-01, ruang lingkup M3). Pembayaran diperiksa di POS CSA; modul hanya menyimpan hasil pencocokan.
- Setiap perubahan pesanan, akun, dan hak akses tercatat beserta pelaku dan waktunya (CR-03).

## Data pribadi yang disimpan

| Entitas (model) | Field | Perlu? | Tujuan | Siapa yang boleh mengakses |
|---|---|---|---|---|
| Klien Institusi (`knr.client`) | `contact_name` Nama Narahubung, `phone` Nomor Kontak | Ya | Konfirmasi pesanan dan koordinasi pengiriman (FR-01, DF-13) | Baca: Kepala Controller, Petugas Pengganti, Kepala Administrasi, Kepala Marketing, Petugas Pengiriman. Ubah: Kepala Controller, Kepala Administrasi |
| Klien Institusi (`knr.client`) | `email` | Opsional | Kontak cadangan | Sama dengan baris di atas |
| Klien Institusi (`knr.client`) | `address` Alamat | Ya | Alamat awal pesanan dan pengiriman | Sama dengan baris di atas |
| Klien Institusi (`knr.client`) | `name` Nama Institusi, `partnership` | Ya | Identitas klien; nama institusi bukan data pribadi | Semua peran KNR (baca) |
| Pesanan (`knr.order`) | `delivery_address` Alamat Tujuan | Ya | Pengiriman | Semua peran KNR yang membaca pesanan; diubah Controller/Pengganti |
| Pesanan (`knr.order`) | `client_contact_name`, `client_phone` (diambil dari klien) | Ya | Jadwal pengiriman | Sama dengan pembatasan field klien |
| Pesanan (`knr.order`) | `special_notes` Catatan Khusus | Ya, tanpa identitas perorangan | Kebutuhan khusus pesanan (alergi, kemasan) | Semua peran KNR yang membaca pesanan |
| Riwayat Perubahan (`knr.order.history`) | Nilai lama/baru, alasan, pengubah | Ya | Jejak perubahan pesanan (FR-05, CR-03) | Peran yang membaca pesanan; tidak dapat diubah lewat aplikasi |
| Peluang (`knr.opportunity`) | `need_description`, `interaction_notes`, `followup_plan` | Ya | Tindak lanjut pemasaran (FR-11) | Ubah: Kepala Marketing. Baca: Kepala Controller, Petugas Pengganti |
| Pengguna (`res.users`, `res.partner`) | Nama, login, email (opsional), zona waktu | Ya | Autentikasi dan pencatatan siapa melakukan apa | Kepala Administrasi; pemilik akun untuk data sendiri; nama terlihat oleh pengguna lain pada catatan |
| Log Perubahan Akun (`knr.access.log`) | Nama dan login akun target, pelaku, waktu, keterangan grup | Ya | Pencatatan perubahan akun dan hak akses (FR-12, CR-03) | Baca: Kepala Administrasi. Tidak dapat diubah atau dihapus lewat aplikasi |
| Penetapan Pengganti (`knr.substitute.assignment`) | Petugas pengganti, Kepala Controller yang digantikan, periode, nama pengesah, keterangan | Ya | Kewenangan pengganti berbatas waktu (FR-12, D-20) | Ubah: Kepala Administrasi. Baca: Kepala Controller, Petugas Pengganti |
| Pesanan (`knr.order`) | Pencatat, penyetuju formulir sementara, pemverifikasi Cake Shop | Ya | Akuntabilitas proses | Peran yang membaca pesanan |
| Chatter (`mail.message`) | Penulis, isi pemberitahuan dan catatan | Ya | Pemberitahuan antarbagian dan jejak proses | Pengguna yang dapat membaca record terkait |

Yang **tidak** disimpan: resep, data kepegawaian (gaji, NIK, alamat rumah pegawai), data kartu atau rekening pembayaran, dan data perorangan peserta acara klien.

### Aturan pengisian

- **Catatan Khusus**, catatan verifikasi, dan catatan interaksi ditulis tanpa identitas perorangan. Contoh: "5 porsi tanpa kacang", bukan "Bu Ani alergi kacang". Informasi kesehatan perorangan termasuk data pribadi yang bersifat spesifik menurut UU PDP.
- Narahubung yang dicatat adalah kontak kerja yang diberikan institusi untuk urusan pesanan.
- Komunikasi dengan klien tetap melalui WhatsApp; isi percakapan tidak disalin ke sistem kecuali ringkasan yang diperlukan pesanan.

## Siklus data

| Tahap | Apa yang dilakukan sistem | Kontrol atau bukti |
|---|---|---|
| Pemerolehan / pengumpulan | Kepala Controller atau Kepala Administrasi mencatat klien dari permintaan institusi; Controller/Pengganti mencatat pesanan; Marketing mencatat peluang | Field wajib dibatasi pada data relevan FR-01; peringatan kemungkinan duplikasi klien |
| Pengolahan / penganalisisan | Pesanan diteruskan ke Cake Shop, produksi, dan pengiriman; laporan kebutuhan produksi, jadwal pengiriman, rekap pencocokan | Hak akses per grup; field kontak klien hanya untuk lima peran; laporan produksi tidak memuat kontak klien |
| Penyimpanan | PostgreSQL (volume `odoo-db-data`) dan filestore (volume `odoo-web-data`); kredensial dari `.env` yang tidak di-commit | `.gitignore` menolak `.env` dan dump; container database tidak membuka port ke host |
| Perbaikan / pembaruan | Klien diperbarui Controller/Kepala Administrasi; pesanan diubah dengan alasan wajib | Tracking chatter pada klien; Riwayat Perubahan pesanan menyimpan nilai lama/baru, alasan, pengubah, dan waktu |
| Penampilan / pengungkapan / transfer | Layar sesuai peran; PDF jadwal pengiriman untuk kurir; ekspor rekap oleh Kepala Administrasi; cadangan database oleh administrator | Ekspor hanya untuk Kepala Administrasi; PDF jadwal dimusnahkan setelah pengiriman; dump di `dump/` tidak di-commit dan tidak dibagikan antaranggota |
| Penghapusan / pemusnahan | Klien dan produk diarsipkan, tidak dihapus, agar riwayat pesanan utuh; akun pegawai dinonaktifkan | Tidak ada peran yang berhak menghapus klien, pesanan, atau log lewat aplikasi; penghapusan permanen hanya oleh administrator sistem sesuai masa simpan di bawah |

## Masa simpan (usulan, perlu disahkan Direktur Operasional)

| Data | Usulan masa simpan | Tindakan setelahnya |
|---|---|---|
| Pesanan, riwayat perubahan, rekap pencocokan | 10 tahun sejak akhir tahun transaksi, mengikuti masa simpan dokumen pembukuan dalam ketentuan perpajakan; pastikan dengan konsultan pajak KNR | Dihapus permanen oleh administrator sistem |
| Narahubung klien yang tidak memesan selama 2 tahun | 2 tahun sejak pesanan terakhir | Klien diarsipkan; nama narahubung, nomor, dan email diganti "Dihapus" |
| Peluang berstatus Batal | 1 tahun | Catatan interaksi dikosongkan |
| Akun pegawai yang keluar | Dinonaktifkan pada hari terakhir bekerja | Tetap tersimpan selama pesanan dan log yang merujuknya disimpan |
| Log perubahan akun dan penetapan pengganti | Sama dengan data pesanan | Dihapus bersama data pesanan |
| Cadangan database | 30 hari bergulir | Cadangan lama dihapus dari media penyimpanan |

Permintaan klien untuk melihat, memperbaiki, atau menghapus data narahubungnya diterima Kepala Administrasi. Perbaikan dilakukan lewat form klien (tercatat di chatter). Penghapusan dilakukan dengan cara pada baris narahubung di atas, kecuali data masih dibutuhkan untuk pesanan yang berjalan.

## Jika terjadi kegagalan pelindungan data

- **Pihak yang memberi tahu:** Kepala Administrasi, setelah berkoordinasi dengan Direktur Operasional.
- **Kepada siapa:** narahubung klien institusi yang datanya terdampak, dan lembaga pengawas pelindungan data pribadi sesuai UU PDP; untuk tugas besar ini juga dosen/asisten pembimbing.
- **Saluran:** surat elektronik resmi KNR atau WhatsApp kantor kepada narahubung, disusul pemberitahuan tertulis.
- **Batas waktu:** paling lambat 3 × 24 jam sejak kegagalan diketahui, sesuai UU PDP. Langkah segera: nonaktifkan akun yang disalahgunakan, ganti password, periksa **Log Perubahan Akun** dan chatter pesanan untuk menentukan data yang terdampak.

## Penanggung jawab sistem di perusahaan

- **Peran / jabatan:** Kepala Administrasi sebagai pengelola akun dan hak akses; Direktur Operasional sebagai pengesah matriks akses dan penetapan pengganti.
- **Kontak:** diisi KNR (alamat email atau nomor kantor bagian administrasi).
