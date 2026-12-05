# KNR - Pengelolaan Pesanan Institusi

Addon Odoo 17 untuk mendukung proses PB-04 Pemesanan dan Pengiriman Catering/Snack Box institusi Kedai Nyonya Rumah.

Dokumen ini untuk pengembang dan administrator. Panduan pemakaian per peran ada di [docs/README.md](../../docs/README.md); pemetaan data pribadi ada di [DATA.md](../../DATA.md).

## Fitur dan layar

1. **Daftar Pesanan / Form Pesanan** — nomor unik, klien, item, kuantitas, jadwal, alamat, jarak, catatan, total dan ongkos kirim. Pencarian mendukung filter rentang Tanggal Layanan serta filter Belum Diverifikasi dan Perlu Perbaikan.
2. **Detail & Riwayat Pesanan** — chatter, riwayat perubahan, konfirmasi kapasitas yang berlaku beserta **Riwayat Konfirmasi** yang tidak berlaku lagi, progres produksi per bagian, ketentuan ongkos kirim yang dipakai, status pemenuhan, dan catatan pengiriman.
3. **Verifikasi Cake Shop** — Kepala Cake Shop mencatat hasil Sesuai atau Perlu Perbaikan beserta catatan melalui tombol pada form pesanan. Catatan wajib untuk Perlu Perbaikan, dan hasil itu diberitahukan kepada Controller dan Petugas Pengganti. Verifikasi tidak menahan konfirmasi kapasitas maupun produksi.
4. **Konfirmasi Kapasitas dan Produksi** — Kepala Bakery dan Kepala Dapur Saji mencatat Sanggup/Tidak Sanggup beserta alasan. Status Kapasitas Dikonfirmasi hanya tercapai jika seluruh bagian yang dibutuhkan menyatakan sanggup. Setelah itu setiap bagian menekan **Tandai Produksi Bagian Selesai** untuk bagiannya sendiri; pesanan menjadi Diproduksi setelah semua bagian menandai.
5. **Kebutuhan Produksi per Tanggal** — filter tanggal lokal, bagian produksi (terisi otomatis sesuai grup pengguna), dan status; daftar pesanan menampilkan progres produksi per bagian. Cetak PDF memuat total per produk dan rincian pesanan. Menu membuka form filter baru dan tidak menyimpan data.
6. **Jadwal Pengiriman per Tanggal** — filter tanggal lokal dan status, daftar terurut berdasarkan jam layanan dengan narahubung dan nomor kontak penerima, serta cetak PDF. Menu membuka form filter baru dan tidak menyimpan data.
7. **CRM & Peluang** — tahap Baru, Ditawarkan, Disepakati, Batal yang dipindahkan Kepala Marketing dengan mengklik statusbar, pengelompokan per tahap dan penanggung jawab, aktivitas pengingat otomatis, dan kelanjutan pesanan oleh Controller/Pengganti.
8. **Master Data & Administrasi** — klien, produk/paket, ketentuan ongkos kirim, pengguna/hak akses, **Penetapan Pengganti** (petugas pengganti, Kepala Controller yang digantikan, tanggal mulai/selesai, dan pengesah), serta **Log Perubahan Akun** (hanya baca) yang mencatat pembuatan akun, perubahan grup, aktif/nonaktif, dan perubahan login beserta pelaku dan waktunya.
9. **Rekap Pencocokan POS CSA** — setiap pesanan otomatis masuk rekap sejak dibuat dengan hasil Belum Dicocokkan; filter bawaan **Tidak Dibatalkan** menampilkan seluruh pesanan yang tidak dibatalkan, dan pesanan batal tetap dapat dilihat dengan filter **Dibatalkan**. Kepala Administrasi mencatat hasil manual Sesuai/Selisih (Selisih wajib berisi catatan tindak lanjut) dan dapat **Buka Kembali** hasil yang sudah dicatat dengan alasan; hasil lama dan alasannya tercatat pada chatter. Tidak ada integrasi atau pemrosesan pembayaran.

## Instalasi

Dari root repository:

```bash
docker compose up -d
docker compose run --rm web odoo -d odoo_app -i knr_order --stop-after-init
```

Kemudian buka Odoo, aktifkan Developer Mode bila perlu, lalu Apps → Update Apps List. Jika modul sudah terpasang dan kode diperbarui:

```bash
docker compose run --rm web odoo -d odoo_app -u knr_order --stop-after-init
```

Setelah itu masuk kembali ke Odoo. Grup **Kepala Administrasi** otomatis diberikan ke user admin saat modul diinstal; user lain ditetapkan melalui menu **Pengguna dan Hak Akses** → tab Access Rights → kategori Kedai Nyonya Rumah, dalam mode pengembang (lihat Pembuatan akun).

## Pembuatan akun

Akun dibuat satu per satu melalui Odoo setelah modul KNR terpasang:

1. Login sebagai `admin` (atau Kepala Administrasi), aktifkan mode pengembang dengan menambahkan `?debug=1` setelah `/web` pada alamat browser, lalu buka **Pengelolaan Pesanan KNR → Master Data & Administrasi → Pengguna dan Hak Akses**. Odoo hanya menampilkan grup kategori **Kedai Nyonya Rumah** pada form pengguna dalam mode pengembang.
2. Buat pengguna, isi nama dan login/email, lalu pilih tipe **Internal User**.
3. Pada tab **Access Rights**, pilih grup di kategori **Kedai Nyonya Rumah** sesuai matriks role di bawah. Grup **Petugas Pengganti** tidak dipilih di sini: buat data pada menu **Penetapan Pengganti**, dan grup itu diberikan selama periode penetapan lalu dicabut otomatis setelah Tanggal Selesai (sinkronisasi setiap kali penetapan disimpan dan setiap hari pukul 00.05). Akun yang memiliki grup itu tanpa penetapan yang berlaku dicabut pada sinkronisasi berikutnya. Pengganti tidak diberi grup Controller agar tidak memperoleh akses ubah data klien.
4. Simpan, lalu gunakan **Action → Change Password** untuk menetapkan password. Ulangi untuk akun berikutnya.

Grup Kepala Administrasi sudah mencakup hak bawaan Odoo **Administration: Access Rights**, **Contact Creation**, dan **Export**, sehingga setiap akun cukup diberi satu grup KNR. Akibatnya Kepala Administrasi dapat memberi dirinya grup apa pun; persetujuan Direktur Operasional (OW-04) tetap dijalankan melalui prosedur.

`.env` hanya mengatur koneksi PostgreSQL, nama database, dan port. Akun, password, dan data operasional diisi manual melalui Odoo.

## Matriks role

- Kepala Controller: mengelola klien, membuat/mengubah/membatalkan/menyalin pesanan, meminta konfirmasi ulang, serta melanjutkan peluang yang disepakati menjadi pesanan.
- Petugas Pengganti (selama penetapan berlaku): penerimaan/perubahan/pembatalan/penyalinan pesanan dan kelanjutan peluang; data klien, produk, peluang, dan penetapan pengganti hanya dapat dibaca. Tidak dapat mengelola akun atau data utama.
- Kepala Administrasi: mengelola master data, tarif ongkir, akun/hak akses, penetapan pengganti, penyesuaian ongkos kirim manual dengan alasan, dan pencocokan POS CSA; membaca log perubahan akun.
- Kepala Cake Shop: melihat rincian dan kapasitas pesanan serta mencatat verifikasi pesanan.
- Kepala Bakery / Kepala Dapur Saji: mengonfirmasi kapasitas bagiannya dan menandai produksi bagiannya selesai.
- Petugas Pengiriman: melihat jadwal, menandai Dikirim dan Selesai.
- Kepala Marketing: mengelola peluang dan meninjau riwayat klien.

Narahubung, nomor kontak, email, dan alamat klien hanya terlihat oleh Kepala Controller, Petugas Pengganti, Kepala Administrasi, Kepala Marketing, dan Petugas Pengiriman (CR-01). Kepala Cake Shop, Bakery, dan Dapur Saji melihat nama klien dan alamat tujuan pesanan saja.

## Konfigurasi awal

1. Sebagai `admin`, atur mata uang perusahaan ke **IDR** (Settings → Users & Companies → Companies → Currency) sebelum data dimasukkan; nilai baru memakai mata uang perusahaan saat dibuat.
2. Buat data **Ketentuan Ongkos Kirim** dengan tarif per kilometer, batas jarak gratis, dan tanggal **Berlaku Mulai** sesuai keputusan manajemen. Nilai tidak diisi otomatis karena dokumen kebutuhan tidak menetapkan angka tarif. Pesanan baru memakai ketentuan aktif dengan tanggal berlaku terbaru yang tidak melewati hari pencatatan, dan menyimpan ketentuan itu. Ketentuan yang sudah dipakai pesanan tidak dapat diubah tarif, batas jarak, maupun tanggal berlakunya; untuk tarif baru buat ketentuan baru, sehingga ongkos kirim pesanan lama tidak berubah ketika pesanan itu diedit. Pesanan yang tercatat sebelum ada ketentuan memakai ketentuan yang berlaku saat pesanan itu diedit berikutnya.
3. Masukkan data klien institusi dan produk/paket. Nama produk harus unik dalam satu kategori tanpa membedakan huruf besar/kecil; produk yang diarsipkan tidak menghalangi nama baru.
4. Pastikan setiap produk mempunyai bagian produksi penanggung jawab (Bakery atau Dapur Saji).
5. Buat akun Odoo untuk pegawai dan tetapkan grup sesuai matriks akses.
6. Buat pesanan dengan minimal satu baris produk.

## Catatan ruang lingkup

- Resep, data kepegawaian, inventaris, akuntansi, pembayaran dan optimasi rute tidak dibuat.
- Komunikasi pelanggan tetap dapat dilakukan melalui WhatsApp. Pemberitahuan peristiwa pesanan masuk ke Inbox Odoo penerima dan tercatat pada chatter, terhubung ke pesanan. Pemberitahuan tetap terkirim walaupun akun pengirim tidak memiliki alamat email; pengirim tetap tercatat sebagai penulis pesan.
- Pengingat aktivitas untuk penerima yang memilih notifikasi *email* hanya terkirim jika server email keluar dan `mail.default.from` dikonfigurasi. Tanpa itu, gunakan notifikasi *Handle in Odoo* (Inbox) pada preferensi pengguna.
- Pembayaran tetap diperiksa manual di POS CSA. Modul hanya menyimpan hasil pencocokan.
- Nilai ongkos kirim manual hanya dapat diisi Kepala Administrasi beserta alasan penyesuaian.
- Perubahan produk/jumlah/waktu setelah kapasitas dikonfirmasi mengembalikan pesanan ke Diterima dan meminta konfirmasi ulang. Keputusan dan tanda produksi sebelumnya tidak dihapus: barisnya ditandai tidak berlaku lagi (Masih Berlaku dimatikan, beserta waktu Tidak Berlaku Sejak) dan tampil pada Riwayat Konfirmasi, lalu baris baru berstatus Menunggu dibuat. Hal yang sama berlaku untuk **Minta Konfirmasi Ulang** dan untuk bagian produksi yang tidak lagi dibutuhkan pesanan. Perubahan produk/jumlah/waktu kapan pun juga mengembalikan verifikasi Cake Shop ke Belum Diperiksa.
- Pesanan Selesai/Dibatalkan mengunci rincian, item, dan ongkir. Pencocokan pembayaran tetap dapat dicatat Kepala Administrasi.
- **Salin Pesanan** (Controller/Pengganti) membuka form pesanan baru yang belum tersimpan, berisi klien, alamat, jarak, catatan, serta produk dan jumlah dari pesanan asal dengan harga katalog yang berlaku. Produk yang sudah diarsipkan tidak ikut disalin. Tanggal layanan wajib diisi ulang. Nomor, konfirmasi kapasitas, dan pemberitahuan baru dibuat saat form disimpan; pesanan baru mencatat pesanan asalnya pada kolom **Disalin dari Pesanan**.
- Pesanan yang dicatat dari formulir kertas saat sistem tidak tersedia diisi dengan **Nomor Formulir Sementara** dan **Formulir Disetujui Oleh** (wajib bila nomor diisi), lalu dijalankan melalui setiap status sesuai SOP. Nomor formulir tidak dapat dipakai ulang, dan perubahan penyetuju tercatat pada riwayat.

## Pengujian dan upgrade

Jalankan pengujian pada database terpisah:

```bash
docker compose up -d db
docker compose run --rm --no-deps web odoo -d knr_test -i knr_order --test-enable --test-tags /knr_order --stop-after-init --without-demo=all
```

Untuk pengujian ulang pada database tersebut, gunakan `-u knr_order`. `tests/common.py` menyediakan satu akun uji per role (bukan superuser) beserta data master. `test_order.py` mencakup penomoran, status awal, prasyarat kapasitas, dan larangan mengubah status langsung; `test_review_fixes.py` mencakup akun tanpa email, perpindahan tahap peluang, keunikan nama produk, dan layar laporan yang tidak menyimpan data; `test_roles.py` memeriksa matriks role (QR-02) untuk setiap grup; `test_order_workflow.py` mencakup verifikasi Cake Shop, produksi per bagian, penyalinan pesanan, dan penyetuju formulir sementara; `test_rekap.py` mencakup rekap otomatis, filter pesanan batal, dan pembukaan kembali hasil pencocokan; `test_design_gaps.py` mencakup ketentuan ongkos kirim per pesanan dan riwayat konfirmasi kapasitas; `test_access.py` mencakup log perubahan akun dan penetapan pengganti.

Pada database yang sudah ada, jalankan upgrade modul sesuai petunjuk instalasi. Perubahan data saat upgrade:

- Grup **Pengguna Berwenang** dihapus; akun yang hanya memiliki grup itu perlu diberi grup KNR yang sesuai. Anggota Kepala Administrasi memperoleh hak Access Rights, Contact Creation, dan Export.
- 17.0.1.4.0: produksi seluruh bagian ditandai selesai untuk pesanan yang telah Diproduksi, Dikirim, atau Selesai; pesanan lama dimulai dengan verifikasi Cake Shop Belum Diperiksa.
- 17.0.1.5.0: setiap pesanan yang belum memiliki baris rekap memperoleh baris Belum Dicocokkan; hasil yang sudah dicatat tidak berubah.
- 17.0.1.6.0: tanggal Berlaku Mulai setiap ketentuan ongkos kirim diisi tanggal pembuatannya, dan pesanan lama dihubungkan ke ketentuan aktif terbaru tanpa menghitung ulang ongkos kirim yang tersimpan.
- 17.0.1.7.0: setiap anggota Petugas Pengganti memperoleh penetapan tanpa tanggal selesai dengan pengesah "Belum dicatat", sehingga aksesnya tidak hilang. Kepala Administrasi perlu melengkapi periode dan pengesahnya. Akun yang masih memiliki grup Kepala Controller dan Petugas Pengganti sekaligus sebaiknya dilepas dari grup Controller.

### Penerima pemberitahuan

| Peristiwa | Penerima |
|---|---|
| Pesanan baru, revisi, pembatalan | Cake Shop dan bagian produksi terkait |
| Produk/bagian produksi berubah | Cake Shop, bagian produksi lama dan baru |
| Kapasitas ditolak | Controller dan Petugas Pengganti |
| Cake Shop mencatat Perlu Perbaikan | Controller dan Petugas Pengganti |
| Alamat/waktu berubah setelah konfirmasi kapasitas | Penerima revisi serta Petugas Pengiriman |

Marketing mengisi peluang dan tenggatnya; aktivitas tindak lanjut otomatis ditugaskan kepada Penanggung Jawab. Aktivitas dijadwalkan ulang jika tenggat berubah dan dihapus saat peluang Disepakati/Batal. Controller/Pengganti membuka menu CRM, memilih peluang Disepakati, lalu melengkapi produk dan jumlah pada form pesanan. Klien, kebutuhan, alamat, serta perkiraan waktu diteruskan. Hubungan pesanan tersimpan setelah form disimpan; membuka form lalu membatalkannya tidak membuat pesanan.

## Pemetaan layar Milestone 4 ke use case

| Layar | Use case yang didukung |
|---|---|
| Daftar Pesanan | UC-03, UC-05, UC-06, UC-08, UC-12 |
| Form Pesanan | UC-03, UC-04, UC-05, UC-06 |
| Detail & Riwayat Pesanan | UC-05, UC-06, UC-08, UC-09, UC-12 |
| Konfirmasi Kapasitas | UC-07 |
| Daftar Produksi & Pengiriman | UC-10, UC-11 |
| CRM & Peluang | UC-13 |
| Master Data & Akses | UC-01, UC-02, UC-04, UC-14 |
| Rekap Pencocokan | UC-15 |

UC-08/UC-09 dan kebutuhan FR-08 juga didukung dari tampilan detail pesanan melalui statusbar, tombol proses, chatter, serta catatan konfirmasi. Rekap mempunyai kolom Nilai Pesanan (produk saja), Ongkos Kirim, Total, dan Status Pesanan beserta jumlah per kolom; filter periode, status pesanan, dan hasil pencocokan; pengelompokan per klien, status, dan hasil; serta ekspor lembar kerja melalui fitur Export bawaan Odoo. Tombol **Buka Rekap** pada form pesanan (tab Pengiriman dan Rekap) membuka baris rekap pesanan itu, dan daftar pesanan menampilkan kolom Pencocokan Pembayaran untuk Kepala Administrasi.
