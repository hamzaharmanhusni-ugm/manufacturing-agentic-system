# Manufacturing Agentic System

Prototipe akademik **Global Manufacturing & Cement Supply Chain: Multi-Enterprise Agentic AI Decision Support System** untuk mata kuliah *AI Agentic Technology Systems for Digital Enterprise Ecosystem*.

Sebuah pabrik semen mengirim semen curah dari satu load port ke sembilan packing plant (PP A sampai PP I) dengan 19 kapal milik anak perusahaan pelayaran. Empat enterprise independen (Manufacturer, Shipping, Distribution, Supplier) masing-masing menjalankan API, basis data, agent, dan kebijakan berbagi data sendiri. Global Orchestrator memanggil sepuluh agent di keempat enterprise secara paralel, Dispatch Planner memilih kapal dengan SAW dan pemeriksaan bobot AHP, Narrator (Claude Haiku) menjelaskan, dan manusia memberi persetujuan.

Informasi sampai ke kantor pusat melalui dua jalur:

1. **Alarm berbasis event.** Saat silo turun di bawah ambang, agent bekerja tanpa diminta, lalu mengirim alarm yang sudah berisi jawabannya (pop-up, Alert history, dan Telegram apabila sudah dikonfigurasi).
2. **Tanya agent.** Pengguna bertanya dengan bahasa sehari-hari; Claude Haiku memanggil agent sebagai tool dan menjawab hanya dengan angka dari agent.

> Prinsip utama: **code decides, AI explains, people act.** Seluruh angka berasal dari kode deterministik dan model yang diuji; LLM hanya merangkai fakta yang sudah diverifikasi; keputusan akhir tetap di tangan manusia.

Seluruh data bersifat **sintetis**. Angka performa model menggambarkan kecocokan pada data sintetis, bukan performa model nyata.

## Tur singkat: satu siklus kerja

Gambar di bawah diambil dari aplikasi yang berjalan, lalu diberi nomor dan penjelasan. Urutannya mengikuti satu cerita: silo menipis, agent bekerja, manusia menyetujui, kapal berangkat, badai datang, dan rencana disusun ulang.

**Gambaran besar.** Sistem bekerja dalam empat tahap yang terus berulang: Amati, Pikirkan, Putuskan, Bertindak. Kode menghitung angka, AI menjelaskan, dan tidak ada kapal yang berangkat tanpa persetujuan manusia.

![Alur kerja secara garis besar](Penjelasan%20Agentic/00a-alur-kerja-garis-besar.png)

**1. Pusat kendali.** Control Center merangkum kondisi keempat enterprise: pita KPI, alarm yang sudah berisi rekomendasi kapal, dan lonceng notifikasi di kanan atas.

![Control Center](Penjelasan%20Agentic/01-dashboard-control-center.png)

**2. Sensor membangunkan agent.** Di Live Operations, dunia simulasi berjalan sendiri. Saat stok silo PP C lebih pendek daripada waktu pengiriman, sensor memicu agent tanpa ada yang menekan tombol. Robot di kantor 3D menunjukkan agent yang sedang bekerja secara paralel.

![Sensor membangunkan agent](Penjelasan%20Agentic/06-live-sensor-memicu-agent.png)

**3. Rencana, penjelasan, dan tanda tangan.** Dispatch Planner memilih kapal dengan SAW dan pemeriksaan bobot AHP, Narrator menjelaskan alasannya, lalu rencana menunggu di kotak Approval. Penolakan wajib disertai alasan.

![Rencana, penjelasan, dan persetujuan](Penjelasan%20Agentic/03-rencana-penjelasan-persetujuan.png)

**4. Tindakan dijalankan.** Setelah disetujui, rencana dikirim ke API Shipping dan Manufacturer, lalu kapal berlayar di peta.

![Kapal berlayar](Penjelasan%20Agentic/08-live-kapal-berlayar.png)

**5. Badai memicu perencanaan ulang.** Layanan cuaca laut melaporkan gelombang tinggi di rute PP F. Agent menyusun rencana baru tanpa diperintah, dan alarm muncul di kanan atas.

![Badai memicu perencanaan ulang](Penjelasan%20Agentic/09-live-badai-replanning.png)

**6. Siklus tertutup.** Kapal tiba, silo terisi, dan sensor membaca kondisi baru. Setiap langkah tercatat di audit trail.

![Kapal tiba dan silo terisi](Penjelasan%20Agentic/10-live-kapal-tiba-silo-terisi.png)

![Audit trail](Penjelasan%20Agentic/11-audit-trail-governance.png)

Penjelasan lengkap setiap langkah dan setiap menu (25 gambar) tersedia di folder [Penjelasan Agentic](Penjelasan%20Agentic/BACA_DULU.md).

<details>
<summary>Peta kode agent</summary>

![Peta kode agent](docs/agent-code-map.svg)

</details>

## Isi repositori

| Folder | Isi |
|---|---|
| `backend/manufacturer_api/` | Enterprise 1, port 8001. Stock Monitoring, ML Forecasting, Demand & Priority Agent |
| `backend/shipping_api/` | Enterprise 2, port 8002. Fleet Tracking Agent, Voyage Weather Agent (Open-Meteo Marine) |
| `backend/distribution_api/` | Enterprise 3, port 8003. Distribution Agent (ekstensi prototipe) |
| `backend/supplier_api/` | Enterprise 4, port 8004. Procurement Agent (ekstensi prototipe) |
| `backend/global_orchestrator/` | Port 8000. Orchestrator, Dispatch Planner, Narrator, skenario, approval, KPI |
| `shared/` | Decision engine (SAW, Pers. 14), model ML, keamanan dan RBAC, konektor basis data |
| `data/generate.py` | Generator data sintetis berbasis seed |
| `frontend/` | Dashboard Streamlit (port 3000), termasuk Live Operations 3D (`office3d.html`: three.js dan Leaflet) |
| `scripts/` | Smoke test end-to-end, pembuat diagram, gambar beranotasi, dan ZIP pengumpulan |
| `Penjelasan Agentic/` | Gambar beranotasi setiap langkah demo dan menu, dengan `BACA_DULU.md` |
| `tests/` | Uji unit decision engine |
| `docs/` | Arsitektur, dokumentasi API, skrip demo, presentasi, riset API publik |
| `.claude/` | Agent dan skill Claude Code yang membantu pengembangan proyek ini |

## Menjalankan

Prasyarat: Python 3.10 atau lebih baru, Docker Desktop (opsional).

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt      # Windows; di macOS/Linux: .venv/bin/pip
.venv/Scripts/python run_all.py                    # Docker DB + 5 API + Streamlit
```

Buka http://localhost:3000. Perintah `run_all.py` menyalakan PostgreSQL dan MongoDB melalui `docker compose`. Apabila Docker tidak tersedia, sistem otomatis beralih ke penyimpanan lokal (SQLite dan JSON) dengan perilaku yang sama. Mode lokal juga dapat dipilih langsung:

```bash
.venv/Scripts/python run_all.py --no-docker        # tanpa Docker
.venv/Scripts/python run_all.py --no-ui            # hanya API
```

| Layanan | Port | Dokumentasi API |
|---|---|---|
| Global Orchestrator | 8000 | http://localhost:8000/docs |
| Manufacturer API | 8001 | http://localhost:8001/docs |
| Shipping API | 8002 | http://localhost:8002/docs |
| Distribution API | 8003 | http://localhost:8003/docs |
| Supplier API | 8004 | http://localhost:8004/docs |
| Dashboard Streamlit | 3000 | http://localhost:3000 |
| PostgreSQL (Docker) | 5442 | basis data `manufacturer` dan `supplier` |
| MongoDB (Docker) | 27027 | basis data `shipping` |

Kunci opsional disimpan di `.env` (salin dari `.env.example`, tidak pernah di-commit): `CLAUDE_API_KEY` untuk Narrator dan Tanya agent (model bawaan `claude-haiku-5-5`), serta `TELEGRAM_TOKEN` dan `TELEGRAM_USERID` untuk kanal alarm Telegram. Tanpa kunci, Narrator menggunakan template deterministik dan alarm tetap tampil di aplikasi.

### Mengapa basis datanya berbeda

Setiap enterprise mewakili perusahaan yang berbeda, dan di dunia nyata setiap perusahaan memiliki sistemnya sendiri. Pilihan basis data juga disesuaikan dengan bentuk datanya:

| Enterprise | Basis data | Alasan |
|---|---|---|
| Manufacturer | PostgreSQL | Data relasional dan transaksional: penjualan, silo, level stok, rencana S&OP |
| Shipping | MongoDB | Dokumen bersarang dan fleksibel: posisi kapal, rute, cuaca per segmen, riwayat perawatan; data AIS dan Open-Meteo sudah berbentuk JSON |
| Distribution | SQLite | Distributor kecil dengan sistem sederhana: satu berkas tanpa server, satuan sak 50 kg |
| Supplier | PostgreSQL dari ekspor CSV ERP | Meniru data pemasok yang hanya tersedia sebagai ekspor sistem lama |

Karena sistemnya berbeda, Global Orchestrator tidak membaca basis data enterprise secara langsung. Orchestrator memanggil endpoint agent dengan API key, menyamakan format dan satuan (misalnya 20 sak = 1 ton), dan menghormati kebijakan data setiap perusahaan.

## Pengujian

```bash
.venv/Scripts/python -m pytest -q tests            # 7 uji unit decision engine
.venv/Scripts/python scripts/smoke_test.py         # 21 pemeriksaan end-to-end (stack harus menyala)
```

Smoke test (21 pemeriksaan) memeriksa kesehatan 4 API, autentikasi 401/403, enam skenario, eksekusi paralel, adaptive replanning, approve dan reject lintas enterprise, dunia langsung (silo terkuras, sensor memicu agent, kapal berangkat dan bongkar, disrupsi alur cerita), perubahan KPI, serta reset.

## Kriteria penerimaan

| Kriteria | Bukti |
|---|---|
| Empat lingkungan enterprise terlihat dan dapat diakses terpisah | Halaman Enterprises, API 8001 sampai 8004 |
| Setiap enterprise memiliki dashboard, API, data lokal, dan agent sendiri | `backend/*_api/`, halaman per enterprise |
| Global Control Center memantau semua enterprise | Halaman Control Center |
| Komunikasi lintas enterprise berjalan | Log pesan antar-agent, log API di Governance |
| Orkestrasi agent dapat dipicu dan berjalan paralel | Simulation Center, `ThreadPoolExecutor` di orchestrator |
| Minimal satu workflow ML prediktif | LightGBM, Random Forest ETA, ARIMA, Weibull, DBSCAN |
| Perhitungan SAW berjalan | `shared/decision_engine.py`, uji unit |
| Alert berbasis event | Notifikasi low stock, sailing not advised, supplier disruption |
| Disrupsi memicu adaptive replanning | Skenario 4, tabel rencana awal vs adaptif |
| Manusia dapat menyetujui atau menolak | Box 10 Approval pada docket dan Live Operations; penolakan wajib beralasan, lalu rencana dihitung ulang |
| KPI berubah saat simulasi | Halaman KPI & Analytics, smoke test |
| Aplikasi dijalankan dengan perintah terdokumentasi | Bagian "Menjalankan" di atas |

## Dokumentasi lanjutan

- [Laporan proyek](docs/report/Laporan-Manufacturing-Agentic-System.pdf): 27 halaman, disusun berdasarkan materi kuliah Bab 1 sampai 5, termasuk proses agentic coding (DOCX dan PDF).
- [Proses agentic coding](docs/agentic-coding-process.md): cara prototipe ini dibangun bersama coding agent.
- [Arsitektur](docs/architecture.md): representasi E_i, alur agent, model, decision engine, keamanan.
- [Dokumentasi API](docs/api.md): endpoint setiap layanan dan contoh pemanggilan.
- [Skrip demo](docs/demo-script.md): urutan presentasi enam skenario.
- [Panduan pengguna](docs/user-guide.md): cara membaca dashboard.
- [Presentasi v3](docs/presentation/Manufacturing-Agentic-System-v3.pdf): 33 slide beserta catatan pembicara (PPTX dan PDF).
- Naskah presentasi per anggota (PDF di `docs/presentation/naskah/`): naskah, konsep yang perlu dikuasai, pertanyaan dosen beserta jawabannya, dan glosarium istilah produksi semen.
- [Penjelasan Agentic](Penjelasan%20Agentic/BACA_DULU.md): gambar beranotasi setiap langkah demo.
- [Sistem desain](DESIGN.md): gaya visual awal "Dispatch Manifest"; tampilan sekarang telah diperbarui menjadi konsol operasi biru laut dengan aksen teal.
- [Riset API publik](docs/public-api-research.md): kandidat sumber data nyata untuk integrasi berikutnya.
- [Roadmap](docs/ROADMAP.md): checklist pengerjaan.

## Batasan

- Data sintetis; nama perusahaan, lokasi, dan kapal disamarkan seperti pada proposal.
- Temporal Fusion Transformer tidak dilatih (membutuhkan data historis panjang); challenger ditampilkan dalam mode simulasi.
- Narrator menggunakan template deterministik. Claude Haiku aktif apabila `CLAUDE_API_KEY` diisi, dan keluarannya ditolak bila memuat angka baru.
- Alarm tampil di aplikasi; pengiriman Telegram aktif hanya apabila token bot sudah dikonfigurasi.
- Distribution dan Supplier merupakan ekstensi prototipe, bukan bagian proposal asli.
- Live Operations 3D membutuhkan browser dengan WebGL; basemap OpenStreetMap dimuat daring, sedangkan plant dan kapal tetap tampil tanpa koneksi. Model robot (RobotExpressive, CC0) dan three.js (MIT) disajikan lokal dari `frontend/static/`.
