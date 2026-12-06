# Panduan Pengguna Sistem Informaasi Pengelolaan Pesanan Institusi Kedai Nyonya Rumah

Panduan ini untuk pegawai Kedai Nyonya Rumah (KNR) yang memakai aplikasi **Pengelolaan Pesanan KNR** di Odoo. Bab 1 dan 2 berlaku untuk semua pengguna; bab berikutnya cukup dibaca sesuai peran Anda. Petunjuk teknis (instalasi, upgrade, pengujian) ada di [README modul](../custom_addons/knr_order/README.md), dan pemetaan data pribadi ada di [DATA.md](../DATA.md).

**Daftar isi**

1. [Mengenal aplikasi](#1-mengenal-aplikasi)
2. [Untuk semua pengguna](#2-untuk-semua-pengguna)
3. [Kepala Controller](#3-kepala-controller)
4. [Petugas Pengganti](#4-petugas-pengganti)
5. [Kepala Cake Shop](#5-kepala-cake-shop)
6. [Kepala Bakery dan Kepala Dapur Saji](#6-kepala-bakery-dan-kepala-dapur-saji)
7. [Petugas Pengiriman](#7-petugas-pengiriman)
8. [Kepala Marketing](#8-kepala-marketing)
9. [Kepala Administrasi](#9-kepala-administrasi)
10. [Prosedur saat sistem tidak dapat diakses](#10-prosedur-saat-sistem-tidak-dapat-diakses)
11. [Masalah yang sering ditemui](#11-masalah-yang-sering-ditemui)

---

## 1. Mengenal aplikasi

Aplikasi mencatat pesanan snack box dan catering dari klien institusi, sejak pesanan diterima sampai selesai dikirim, lalu menyiapkan rekap untuk pencocokan pembayaran di POS CSA. Pembayaran tidak diproses di aplikasi ini.

### Peran

| Peran | Pekerjaan utama di aplikasi |
|---|---|
| Kepala Controller | Mengelola data klien; mencatat, mengubah, membatalkan, dan menyalin pesanan; meminta konfirmasi ulang kapasitas; melanjutkan peluang menjadi pesanan |
| Petugas Pengganti | Pekerjaan pesanan Kepala Controller selama masa penetapan, tanpa mengelola data klien |
| Kepala Cake Shop | Memeriksa rincian dan jadwal pesanan, lalu mencatat hasil verifikasi |
| Kepala Bakery / Kepala Dapur Saji | Menyatakan sanggup atau tidak sanggup, menandai produksi bagiannya selesai, mencetak kebutuhan produksi |
| Petugas Pengiriman | Melihat dan mencetak jadwal pengiriman, menandai pesanan Dikirim dan Selesai |
| Kepala Marketing | Mengelola peluang pesanan dan tindak lanjutnya |
| Kepala Administrasi | Produk, ketentuan ongkos kirim, ongkos kirim manual, rekap pencocokan POS CSA, akun dan hak akses, penetapan pengganti, log perubahan akun |

Setiap akun mendapat satu peran. Menu dan tombol yang tampil menyesuaikan peran itu, jadi jika sebuah tombol pada panduan ini tidak terlihat, kemungkinan tombol itu bukan untuk peran Anda.

### Alur status pesanan

```
Diterima → Kapasitas Dikonfirmasi → Diproduksi → Dikirim → Selesai
    (Dibatalkan dapat terjadi sebelum Selesai)
```

| Status | Artinya | Siapa yang memindahkan |
|---|---|---|
| Diterima | Pesanan tercatat dan menunggu konfirmasi kapasitas | Otomatis saat pesanan disimpan |
| Kapasitas Dikonfirmasi | Setiap bagian produksi yang dibutuhkan menyatakan Sanggup | Otomatis setelah konfirmasi terakhir |
| Diproduksi | Setiap bagian produksi menandai bagiannya selesai | Otomatis setelah tanda terakhir |
| Dikirim | Pesanan berangkat ke klien | Petugas Pengiriman |
| Selesai | Pesanan diterima klien | Petugas Pengiriman |
| Dibatalkan | Pesanan tidak dilanjutkan; alasan wajib diisi | Kepala Controller / Petugas Pengganti |

Status tidak dapat diubah langsung. Jika produk, jumlah, atau tanggal/jam layanan diubah setelah kapasitas dikonfirmasi, pesanan kembali ke **Diterima** dan bagian produksi diminta mengonfirmasi ulang. Pesanan **Selesai** atau **Dibatalkan** tidak dapat diubah lagi.

---

## 2. Untuk semua pengguna

### Masuk dan pemberitahuan

1. Buka alamat Odoo KNR, isi login dan password dari Kepala Administrasi.
2. Pilih aplikasi **Pengelolaan Pesanan KNR**.

![Halaman masuk](screenshots/01-login.png)

3. Pemberitahuan pesanan (pesanan baru, perubahan, pembatalan, penolakan kapasitas, temuan Cake Shop) masuk ke ikon percakapan di kanan atas (**Inbox** Odoo) dan tercatat di bagian bawah form pesanan (chatter). Pemberitahuan tetap terkirim walaupun akun Anda tidak memiliki alamat email.

Untuk menerima pemberitahuan di Odoo, buka nama Anda di kanan atas → **My Profile/Preferences** → pilih **Handle in Odoo** pada bagian notifikasi.

![Pemberitahuan di Inbox Kepala Controller](screenshots/15-pemberitahuan.png)

### Daftar pesanan

Menu **Pesanan → Daftar Pesanan** menampilkan semua pesanan yang boleh Anda lihat.

![Daftar pesanan](screenshots/18-daftar-pesanan.png)

- Ketik nomor pesanan atau nama klien di kotak pencarian.
- Buka panah di kotak pencarian untuk filter: **Tanggal Layanan** (rentang tanggal), status (Diterima, Produksi, Pengiriman, Selesai, Dibatalkan), **Belum Diverifikasi**, dan **Perlu Perbaikan**. Bagian **Kelompokkan** mengelompokkan per status atau per klien.
- Kolom **Verifikasi Cake Shop** menunjukkan hasil pemeriksaan Cake Shop.

### Membaca form pesanan

Klik sebuah pesanan untuk membuka form-nya.

![Form pesanan](screenshots/06-rincian-pesanan.png)

| Bagian | Isi |
|---|---|
| Baris atas | Tombol tindakan sesuai peran dan status pesanan saat ini |
| Informasi Klien / Jadwal dan Tujuan | Klien, pencatat, waktu penerimaan, tanggal dan jam layanan, alamat, jarak, nomor formulir sementara, asal peluang, pesanan asal salinan |
| Verifikasi Cake Shop | Hasil pemeriksaan Cake Shop, catatan, pemeriksa, dan waktunya |
| Tab Rincian Produk | Produk, bagian produksi, jumlah, harga satuan, subtotal, ongkos kirim, total |
| Tab Ongkos Kirim | Ongkos kirim, dasar perhitungannya, dan ketentuan tarif yang dipakai |
| Tab Catatan | Catatan khusus, alasan perubahan, alasan pembatalan |
| Tab Konfirmasi Kapasitas | Keputusan setiap bagian produksi, tanda produksi selesai, dan **Riwayat Konfirmasi** yang tidak berlaku lagi |
| Tab Riwayat Perubahan | Setiap perubahan rincian: waktu, alasan, pengubah, nilai lama, nilai baru |
| Tab Pengiriman dan Rekap | Waktu dikirim, waktu selesai, status pencocokan pembayaran |
| Chatter (bawah) | Pemberitahuan, perubahan status, dan catatan dengan nama pengirim dan waktunya |

![Riwayat perubahan pesanan](screenshots/09-riwayat-perubahan-pesanan.png)

---

## 3. Kepala Controller

### 3.1 Mengelola klien institusi

Menu **Klien Institusi** → **New**. Isi nama institusi, nama narahubung, nomor kontak, email (bila ada), alamat, dan status kemitraan (**Mitra** atau **Non-mitra**; klien mitra bebas ongkos kirim). Jika nama atau nomor kontak mirip klien yang sudah ada, muncul peringatan **Kemungkinan Duplikasi**: periksa dulu, lalu simpan bila memang klien berbeda.

![Data klien beserta riwayat pesanannya](screenshots/02-data-klien.png)

![Peringatan kemungkinan duplikasi](screenshots/03-peringatan-duplikasi-klien.png)

Klien yang tidak lagi aktif diarsipkan (matikan **Aktif**), tidak dihapus, agar riwayat pesanannya tetap ada. Tombol **Pesanan** pada form klien membuka riwayat pesanan klien itu.

Narahubung, nomor kontak, email, dan alamat klien hanya terlihat oleh Kepala Controller, Petugas Pengganti, Kepala Administrasi, Kepala Marketing, dan Petugas Pengiriman.

### 3.2 Mencatat pesanan baru

1. Menu **Pesanan → Buat Pesanan**.
2. Isi **Klien Institusi**, **Tanggal dan Jam Layanan**, **Alamat Tujuan**, dan **Jarak Pengiriman (km)**.
3. Pada tab **Rincian Produk**, klik **Add a line**, pilih produk, isi jumlah. Harga satuan terisi dari katalog. Minimal satu produk.
4. Isi **Catatan Khusus** pada tab **Catatan** bila perlu (alergi, kemasan, dan sebagainya).
5. Klik ikon simpan (awan). Nomor pesanan dibuat, status menjadi **Diterima**, dan Kepala Cake Shop serta bagian produksi terkait mendapat pemberitahuan.

![Form pesanan baru](screenshots/05-buat-pesanan.png)

Ongkos kirim dihitung otomatis: gratis untuk klien mitra atau jarak sampai batas jarak gratis; di atas batas itu, **tarif per km × jarak total**. Ketentuan tarif yang dipakai tersimpan pada pesanan, sehingga perubahan tarif kemudian tidak mengubah ongkos kirim pesanan ini.

### 3.3 Mengubah pesanan

1. Buka pesanan, ubah data yang perlu (klien, produk/jumlah, tanggal/jam, alamat, jarak, catatan, nomor formulir sementara).
2. Pada tab **Catatan**, isi **Alasan Perubahan**. Perubahan tanpa alasan ditolak.
3. Simpan. Nilai lama, nilai baru, dan alasannya masuk ke tab **Riwayat Perubahan**, dan bagian terkait mendapat pemberitahuan.

Akibat perubahan:

- Produk, jumlah, atau tanggal/jam layanan berubah: pesanan kembali ke **Diterima**, konfirmasi kapasitas diminta ulang (keputusan lama tetap terlihat di **Riwayat Konfirmasi**), dan verifikasi Cake Shop kembali ke **Belum Diperiksa**.
- Alamat atau tanggal/jam berubah setelah kapasitas dikonfirmasi: Petugas Pengiriman ikut diberi tahu.

### 3.4 Membatalkan pesanan

1. Buka pesanan, isi **Alasan Pembatalan** pada tab **Catatan**, lalu simpan.
2. Klik **Batalkan Pesanan** dan konfirmasi. Status menjadi **Dibatalkan** dan bagian terkait diberi tahu.

![Pesanan yang dibatalkan beserta alasannya](screenshots/10-pembatalan-pesanan.png)

### 3.5 Menyalin pesanan lama

Gunakan untuk klien yang memesan ulang dengan isi serupa.

1. Buka pesanan lama, klik **Salin Pesanan**.
2. Form pesanan baru terbuka **dan belum tersimpan**. Klien, alamat, jarak, catatan, produk, dan jumlah sudah terisi; harga memakai harga katalog saat ini; produk yang sudah tidak dijual tidak ikut.
3. Isi **Tanggal dan Jam Layanan** (wajib), periksa isian lain, lalu simpan. Pesanan baru mencatat pesanan asalnya pada **Disalin dari Pesanan**. Jika form ditutup tanpa disimpan, tidak ada pesanan yang dibuat.

![Salinan pesanan sebelum disimpan](screenshots/19-salin-pesanan.png)

### 3.6 Meminta konfirmasi kapasitas ulang

Jika sebuah bagian menyatakan **Tidak Sanggup**, Anda dan Petugas Pengganti mendapat pemberitahuan beserta alasannya. Setelah masalahnya diselesaikan (misalnya jumlah atau jadwal disesuaikan bersama klien), buka pesanan dan klik **Minta Konfirmasi Ulang** (hanya saat status **Diterima**). Keputusan lama pindah ke **Riwayat Konfirmasi** dan bagian produksi diminta memutuskan lagi.

![Konfirmasi kapasitas dan riwayatnya](screenshots/13-konfirmasi-kapasitas-pesanan.png)

### 3.7 Menindaklanjuti temuan Cake Shop

Jika Kepala Cake Shop mencatat **Perlu Perbaikan**, Anda mendapat pemberitahuan berisi catatannya. Perbaiki pesanan bila perlu (bagian 3.3) atau konfirmasi ke klien. Hasil verifikasi tidak menahan konfirmasi kapasitas maupun produksi.

### 3.8 Melanjutkan peluang menjadi pesanan

Menu **CRM & Peluang**, filter **Siap Dibuat Pesanan**, buka peluang berstatus **Disepakati**, klik **Buat Pesanan dari Peluang**. Form pesanan terbuka dengan klien, alamat, kebutuhan, dan perkiraan waktu terisi; lengkapi produk dan jumlah lalu simpan. Satu peluang hanya dapat menjadi satu pesanan.

---

## 4. Petugas Pengganti

Petugas Pengganti menjalankan pekerjaan pesanan Kepala Controller ketika Kepala Controller berhalangan: mencatat (3.2), mengubah (3.3), membatalkan (3.4), dan menyalin pesanan (3.5), meminta konfirmasi ulang (3.6), menindaklanjuti temuan Cake Shop (3.7), serta melanjutkan peluang (3.8).

Batasan:

- Hak ini hanya berlaku selama periode **Penetapan Pengganti** yang dibuat Kepala Administrasi. Setelah Tanggal Selesai, menu pesanan untuk pengganti hilang otomatis (diperiksa setiap hari pukul 00.05).
- Data klien, produk, dan peluang hanya dapat dibaca. Klien baru dicatat oleh Kepala Controller atau Kepala Administrasi.
- Tidak ada akses ke akun pengguna dan data utama.

---

## 5. Kepala Cake Shop

Kepala Cake Shop memeriksa rincian dan jadwal setiap pesanan baru, lalu mencatat hasilnya.

1. Buka pesanan dari pemberitahuan atau dari **Daftar Pesanan** dengan filter **Belum Diverifikasi**.
2. Periksa produk, jumlah, tanggal/jam layanan, dan catatan khusus.
3. Klik **Verifikasi Sesuai** jika semuanya benar, atau **Perlu Perbaikan** jika ada temuan.
4. Pada jendela **Verifikasi Cake Shop**, isi **Catatan Verifikasi** (wajib untuk Perlu Perbaikan), lalu **Simpan Verifikasi**.

![Jendela verifikasi Cake Shop](screenshots/11-verifikasi-cake-shop.png)

Hasil **Perlu Perbaikan** dikirim ke Kepala Controller dan Petugas Pengganti. Jika kemudian produk, jumlah, atau jadwal pesanan diubah, hasil verifikasi kembali ke **Belum Diperiksa** dan pesanan perlu diperiksa lagi. Verifikasi tidak menahan proses produksi; bagian produksi tetap dapat mengonfirmasi kapasitas.

---

## 6. Kepala Bakery dan Kepala Dapur Saji

### 6.1 Konfirmasi kapasitas

1. Menu **Pesanan → Konfirmasi Kapasitas** menampilkan baris konfirmasi yang masih berlaku untuk setiap pesanan dan bagian. Baris bagian Anda yang berstatus **Menunggu** perlu diputuskan; ketik nama bagian atau nomor pesanan di kotak pencarian untuk menyaringnya.
2. Buka baris, lalu klik **Sanggup**; atau isi **Alasan jika tidak sanggup** dan klik **Tidak Sanggup**.
3. Setelah semua bagian yang dibutuhkan menyatakan Sanggup, pesanan otomatis menjadi **Kapasitas Dikonfirmasi**. Jika ada yang Tidak Sanggup, Kepala Controller diberi tahu.

![Daftar konfirmasi kapasitas](screenshots/12-daftar-konfirmasi-kapasitas.png)

Keputusan hanya dapat diberikan selama pesanan berstatus **Diterima**. Jika pesanan diubah dan diminta konfirmasi ulang, baris baru **Menunggu** muncul; keputusan lama tetap tercatat sebagai riwayat.

### 6.2 Menandai produksi bagian selesai

Setelah bagian Anda selesai memproduksi, buka pesanan dan klik **Tandai Produksi Bagian Selesai**. Untuk pesanan yang melibatkan Bakery dan Dapur Saji, status baru menjadi **Diproduksi** setelah kedua bagian menandai; progresnya terlihat di tab **Konfirmasi Kapasitas**. Tombol hilang setelah bagian Anda menandai.

![Produksi per bagian](screenshots/14-produksi-per-bagian.png)

### 6.3 Kebutuhan produksi per tanggal

Menu **Pesanan → Kebutuhan Produksi**. Pilih **Tanggal Layanan**; **Bagian Produksi** terisi sesuai peran Anda; **Status Pesanan** boleh dikosongkan (semua kecuali dibatalkan). Daftar menunjukkan pesanan, progres produksi, dan rincian produk. **Cetak Kebutuhan Produksi** membuat PDF berisi total per produk dan rincian per pesanan. Layar ini tidak menyimpan data; buka menu lagi untuk tanggal lain.

![Kebutuhan produksi per tanggal](screenshots/16-kebutuhan-produksi.png)

---

## 7. Petugas Pengiriman

### 7.1 Jadwal pengiriman

Menu **Pesanan → Jadwal Pengiriman**. Pilih **Tanggal Layanan** dan, bila perlu, status. Daftar diurutkan menurut jam layanan dan memuat klien, narahubung, nomor kontak, alamat, dan status. **Cetak Jadwal Pengiriman** membuat PDF untuk dibawa kurir.

![Jadwal pengiriman](screenshots/17-jadwal-pengiriman.png)

### 7.2 Memperbarui status pengiriman

1. Saat pesanan berangkat, buka pesanan berstatus **Diproduksi** dan klik **Tandai Dikirim**. Waktu dikirim tercatat.
2. Setelah diterima klien, klik **Tandai Selesai**. Waktu selesai tercatat dan pesanan terkunci.

Jika alamat atau jadwal pesanan berubah setelah kapasitas dikonfirmasi, Anda mendapat pemberitahuan berisi nilai lama dan baru.

---

## 8. Kepala Marketing

Menu **CRM & Peluang** berisi peluang pesanan dari calon klien atau klien lama.

![Daftar peluang](screenshots/20-daftar-peluang.png)

1. Klik **New**, isi **Nama Peluang**, **Klien Institusi**, perkiraan nilai dan waktu pesanan, serta **Kebutuhan Klien**.
2. Pada tab **Interaksi dan Tindak Lanjut**, isi **Catatan Interaksi**, **Rencana Tindak Lanjut**, dan **Tenggat Tindak Lanjut**. Aktivitas pengingat dibuat otomatis untuk **Penanggung Jawab** dan dijadwalkan ulang jika tenggat berubah.
3. Pindahkan tahap dengan mengklik statusbar di kanan atas: **Baru → Ditawarkan → Disepakati** atau **Batal**. Aktivitas pengingat dihapus saat peluang Disepakati atau Batal.
4. Peluang **Disepakati** dilanjutkan menjadi pesanan oleh Kepala Controller atau Petugas Pengganti (bagian 3.8).

![Form peluang](screenshots/21-form-peluang.png)

Filter **Tindak Lanjut: Lewat / 3 Hari Lagi** menampilkan peluang yang tenggatnya sudah lewat atau dekat. Riwayat pesanan klien dapat dibaca dari menu **Klien Institusi**.

---

## 9. Kepala Administrasi

### 9.1 Produk dan paket

Menu **Master Data & Administrasi → Produk dan Paket**. Isi nama, kategori (Snack Box/Catering), satuan, harga jual, dan **Bagian Produksi** penanggung jawab. Nama produk harus unik dalam satu kategori tanpa membedakan huruf besar/kecil. Produk yang tidak dijual lagi diarsipkan; pesanan lama tetap menyimpan produk dan harganya.

![Produk dan paket](screenshots/04-produk-dan-paket.png)

### 9.2 Ketentuan ongkos kirim

Menu **Master Data & Administrasi → Ketentuan Ongkos Kirim**. Setiap ketentuan berisi tarif per kilometer, batas jarak gratis, dan **Berlaku Mulai**. Pesanan baru memakai ketentuan aktif dengan tanggal berlaku terbaru yang tidak melewati hari pencatatan.

![Ketentuan ongkos kirim yang sudah dipakai](screenshots/07-ketentuan-ongkos-kirim.png)

Ketentuan yang sudah dipakai pesanan terkunci (kolom **Dipakai Pesanan** lebih dari 0). Untuk mengubah tarif, buat ketentuan **baru** dengan tanggal berlaku yang sesuai; ketentuan lama boleh diarsipkan. Pesanan lama tetap memakai ketentuan lamanya.

### 9.3 Ongkos kirim manual

Untuk lokasi atau kondisi khusus:

1. Buka pesanan, tab **Ongkos Kirim**.
2. Centang **Penyesuaian Manual**, isi **Ongkos Kirim Manual** dan **Alasan Penyesuaian Ongkir**, lalu simpan.
3. Klik **Catat Penyesuaian Manual** untuk menulis catatan di chatter. Nilai lama dan baru tercatat pada **Riwayat Perubahan**.

![Ongkos kirim manual pada pesanan](screenshots/08-ongkos-kirim-pesanan.png)

### 9.4 Rekap pencocokan POS CSA

Menu **Master Data & Administrasi → Rekap Pencocokan POS CSA**. Setiap pesanan otomatis masuk rekap sejak dibuat. Filter bawaan **Tidak Dibatalkan** menampilkan semua pesanan yang tidak dibatalkan; tambahkan filter **Periode Layanan** untuk memilih periode, atau filter **Dibatalkan** untuk melihat pesanan batal.

![Rekap pencocokan](screenshots/25-rekap-pencocokan.png)

Kolom **Nilai Pesanan** (produk saja), **Ongkos Kirim**, dan **Total** dijumlahkan di bawah daftar. Kelompokkan per klien, status pesanan, atau hasil pencocokan.

![Rekap dikelompokkan per hasil pencocokan](screenshots/26-rekap-per-hasil.png)

Mencatat hasil:

1. Cocokkan pembayaran di POS CSA secara manual.
2. Buka baris rekap (atau tombol **Buka Rekap** pada tab **Pengiriman dan Rekap** di form pesanan).
3. Klik **Tandai Sesuai**; atau isi **Catatan Tindak Lanjut** lalu klik **Tandai Selisih**.

Jika hasil yang sudah dicatat ternyata keliru, isi **Alasan Membuka Kembali** lalu klik **Buka Kembali**. Hasil kembali ke **Belum Dicocokkan**, dan hasil lama beserta alasannya tercatat di chatter.

![Hasil pencocokan](screenshots/27-hasil-pencocokan.png)

Untuk lembar kerja: pilih baris di daftar rekap (centang kotak di kiri), lalu **Action → Export**.

### 9.5 Akun dan hak akses

Grup peran KNR pada form pengguna hanya tampil dalam **mode pengembang (Developer Mode)**. Aktifkan dengan menambahkan `?debug=1` setelah `/web` pada alamat browser (misalnya `https://alamat-odoo/web?debug=1`), lalu buka menu pengguna. Ikon serangga di kanan atas menandakan mode ini aktif; klik ikon itu lalu **Leave the Developer Tools** untuk mematikannya.

1. Menu **Master Data & Administrasi → Pengguna dan Hak Akses** → **New**.
2. Isi nama dan login. Email boleh kosong.
3. Pada tab **Access Rights**, pilih **satu** grup di bagian **Kedai Nyonya Rumah** sesuai matriks akses yang disahkan Direktur Operasional. Jangan memilih **Petugas Pengganti** di sini; gunakan **Penetapan Pengganti** (9.6).
4. Simpan, lalu **Action → Change Password** untuk menetapkan password awal.

![Form pengguna dengan grup KNR (mode pengembang)](screenshots/22-pengguna-dan-hak-akses.png)

Akun pegawai yang keluar dinonaktifkan (**Action → Archive**), tidak dihapus. Grup Kepala Administrasi sudah mencakup hak bawaan Odoo untuk mengelola pengguna, membuat kontak, dan ekspor data. Kepala Administrasi secara teknis dapat memberi dirinya grup apa pun, sehingga persetujuan Direktur Operasional tetap dijalankan sebagai prosedur dan setiap perubahan terekam di **Log Perubahan Akun**.

### 9.6 Penetapan Pengganti

Menu **Master Data & Administrasi → Penetapan Pengganti** → **New**. Isi **Petugas Pengganti**, **Menggantikan** (Kepala Controller), **Tanggal Mulai**, **Tanggal Selesai** (kosong berarti sampai diakhiri), dan **Disahkan Oleh**.

![Penetapan pengganti](screenshots/24-penetapan-pengganti.png)

- Grup Petugas Pengganti diberikan otomatis saat penetapan disimpan (jika periodenya sudah mulai) dan setiap hari pukul 00.05, lalu dicabut setelah Tanggal Selesai.
- Untuk mengakhiri lebih awal, isi Tanggal Selesai dengan tanggal kemarin; grup langsung dicabut.
- Penetapan tidak dapat dihapus. Perubahan tanggal dan pengesah tercatat di chatter.
- Akun yang diberi grup Petugas Pengganti langsung dari form pengguna, tanpa penetapan yang berlaku, dicabut pada sinkronisasi berikutnya.

Status penetapan: **Terjadwal** (belum mulai), **Berlaku**, **Berakhir**.

### 9.7 Log Perubahan Akun

Menu **Master Data & Administrasi → Log Perubahan Akun** mencatat pembuatan akun, perubahan grup (termasuk hak yang ikut terbawa grup lain), aktif/nonaktif, dan perubahan login, beserta pelaku dan waktunya. Perubahan otomatis dari penetapan pengganti ditandai **Otomatis (Penetapan Pengganti)**; perubahan oleh sistem saat upgrade modul tercatat atas nama OdooBot. Log hanya dapat dibaca dan tidak dapat diubah atau dihapus.

![Log perubahan akun](screenshots/23-log-perubahan-akun.png)

---

## 10. Prosedur saat sistem tidak dapat diakses

1. Controller atau Petugas Pengganti mencatat pesanan pada **formulir kertas bernomor** dan meminta persetujuan kepala bagian terkait.
2. Paling lambat 1 hari kerja setelah sistem pulih, pesanan dimasukkan ke aplikasi dengan **Nomor Formulir Sementara** dan **Formulir Disetujui Oleh** (wajib bila nomor formulir diisi). Nomor formulir yang sama tidak dapat dipakai dua kali.
3. Pesanan kemudian dijalankan melalui setiap status seperti biasa (konfirmasi kapasitas, produksi, pengiriman) agar riwayatnya lengkap, walaupun pekerjaan fisiknya sudah berjalan.
4. Formulir kertas disimpan sebagai arsip.

---

## 11. Masalah yang sering ditemui

| Pesan atau gejala | Penyebab dan penyelesaian |
|---|---|
| "Alasan perubahan pesanan wajib diisi." | Isi **Alasan Perubahan** pada tab Catatan sebelum menyimpan perubahan. |
| "Alasan pembatalan wajib diisi." | Isi **Alasan Pembatalan** pada tab Catatan, simpan, lalu klik Batalkan Pesanan. |
| "Pesanan selesai atau dibatalkan tidak dapat diubah." | Pesanan terkunci. Buat pesanan baru, atau salin pesanan itu (3.5). |
| "Konfirmasi hanya dapat dilakukan saat pesanan Diterima dan keputusan Menunggu." | Keputusan sudah diberikan, atau pesanan sudah lanjut. Minta Controller meminta konfirmasi ulang bila perlu. |
| "Bagian Anda sudah menandai produksi selesai untuk pesanan ini." | Tunggu bagian produksi lain menandai bagiannya. |
| "Ketentuan ini sudah dipakai pesanan…" | Buat ketentuan ongkos kirim baru (9.2). |
| "Pesanan dari formulir sementara wajib mencantumkan penyetuju formulir." | Isi **Formulir Disetujui Oleh** (bagian 10). |
| Grup Kedai Nyonya Rumah tidak terlihat di form pengguna | Aktifkan mode pengembang (9.5). |
| Petugas pengganti tidak lagi melihat menu pesanan | Periode penetapannya sudah berakhir atau belum mulai (9.6). |
| Tidak menerima pemberitahuan | Pilih **Handle in Odoo** pada preferensi (bagian 2). Pemberitahuan email hanya terkirim jika server email dikonfigurasi. |
| Mata uang tampil sebagai `$` | Mata uang perusahaan belum diatur ke Rupiah. Administrator sistem (akun `admin`) membuka **Settings → Users & Companies → Companies**, mengganti **Currency** menjadi IDR, sekali sebelum data dimasukkan. |
