# Pengelolaan Pesanan Institusi Kedai Nyonya Rumah (KNR)

Tugas besar IF3141 Sistem Informasi, kelompok K03-G09. Sistem ini berupa modul Odoo 17 `knr_order` (`custom_addons/knr_order`) untuk mencatat pesanan snack box dan catering dari klien institusi Kedai Nyonya Rumah, sejak pesanan diterima sampai selesai dikirim, beserta rekap pencocokan pembayaran POS CSA. Odoo 17 dan PostgreSQL 16 dijalankan dengan Docker.

## Dokumentasi

| Dokumen | Isi |
|---|---|
| [docs/README.md](docs/README.md) | Panduan pengguna per peran beserta screenshot |
| [custom_addons/knr_order/README.md](custom_addons/knr_order/README.md) | Fitur, instalasi, upgrade, pengujian, dan pembuatan akun (untuk pengembang dan administrator) |
| [docs/DATA.md](docs/DATA.md) | Pemetaan data pribadi: field, peran yang mengakses, tujuan, dan masa simpan |

## Menjalankan

Prasyarat: Docker (Docker Desktop di Windows/Mac) dan Git.

```bash
cp .env.example .env        # Windows: copy .env.example .env
# ubah POSTGRES_PASSWORD di .env
docker compose up -d
docker compose run --rm web odoo -d odoo_app -i knr_order --stop-after-init
docker compose restart web
```

Buka http://localhost:8069 dan masuk dengan `admin` / `admin`. **Ganti password admin** setelah login, lalu buat akun pegawai sesuai [panduan pembuatan akun](custom_addons/knr_order/README.md#pembuatan-akun).

## Perintah

| Keperluan | Perintah |
|---|---|
| Mulai | `docker compose up -d` |
| Lihat log | `docker compose logs -f web` |
| Berhenti (data tetap) | `docker compose down` |
| Berhenti dan **MENGHAPUS data** | `docker compose down -v` |
| Upgrade modul | `docker compose run --rm web odoo -d odoo_app -u knr_order --stop-after-init` |
| Test modul | `docker compose run --rm web odoo -d odoo_test -i knr_order --test-enable --test-tags /knr_order --stop-after-init --without-demo=all` |
| Backup database | `./scripts/export_db.sh` (Windows: `scripts\export_db.cmd`) |
| Restore database | `./scripts/import_db.sh` (Windows: `scripts\import_db.cmd`) |

Gunakan `docker compose run --rm web odoo ...`, bukan `exec`, agar koneksi database dari `.env` terpasang. Backup menyimpan dump dan filestore ke `dump/` (tidak di-commit); restore **menimpa** database `ODOO_DB_NAME` dengan nama yang sama seperti saat export.

## Struktur folder

| Path | Isi |
|---|---|
| `custom_addons/knr_order/` | Modul KNR |
| `custom_addons/starter_cats/` | Modul contoh bawaan templat kuliah (tidak dipakai KNR) |
| `config/` | `odoo.conf` untuk development dan `odoo.prod.conf.example` untuk deployment |
| `docs/` | Panduan pengguna, pemetaan data pribadi, dan screenshot |
| `scripts/` | Skrip backup/restore (`.sh` dan `.cmd`) |
| `dump/` | Hasil backup (di-ignore git) |

## Troubleshooting

- **Port 8069 terpakai**: ubah `ODOO_PORT` di `.env`, lalu `docker compose up -d`.
- **`variable is missing a value`**: `.env` belum dibuat atau belum diisi.
- **Skrip `.sh` error `Permission denied` atau `\r`**: jalankan `chmod +x scripts/*.sh` dan pastikan file memakai LF.
- **Modul tidak muncul di Apps**: aktifkan Developer Mode, lalu **Apps → Update Apps List**.

## Keamanan

Konfigurasi ini untuk development lokal. `config/odoo.conf` memuat hash `admin_passwd` yang ikut ter-commit dan tidak boleh dipakai di server lain. Untuk deployment, mulai dari `config/odoo.prod.conf.example` (set `admin_passwd`, `list_db = False`, `proxy_mode`, worker, batas memori) dan jangan memakai `--dev`.
