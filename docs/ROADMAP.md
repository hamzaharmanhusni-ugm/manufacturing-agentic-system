# Roadmap Penyempurnaan Sistem Agentic dan Materi Presentasi

Status per 1 Desember 2026. Tanda `[x]` berarti selesai dan sudah diuji, `[ ]` berarti belum.

## Fase 0. Titik simpan
- [x] Tag `checkpoint-2026-12-01` di GitHub sebelum perbaikan dimulai

## Fase 1. Fondasi agentic (backend)
- [x] Model Claude Haiku (`claude-haiku-5-5`), kunci dari `.env`
- [x] `.env` dan `.env.example` (CLAUDE_API_KEY, TELEGRAM_TOKEN, TELEGRAM_USERID)
- [x] Jalur 1: alarm event-driven ke kantor pusat (pop-up, Riwayat alert, Telegram opsional)
- [x] Jalur 2: chat "Tanya agent", Claude memanggil agent sebagai tool
- [x] Voyage Weather Agent: prakiraan ombak Open-Meteo Marine, jendela keberangkatan 72 jam, toleransi keterlambatan
- [x] Prediktif maintenance Weibull: kapal dengan risiko di atas 50 % diblokir
- [x] Satu ETA di semua tempat: ETA Random Forest + tunggu cuaca + tambahan karena ombak
- [x] Aturan slack, celah pasokan, opsi mitigasi, dan nilai ekonomi dalam rupiah
- [x] Kapal yang sudah bermuatan tidak ditawarkan ke plant lain
- [x] Semua dispatch masuk antrean persetujuan (batas 3 dihapus)
- [x] Penolakan wajib disertai alasan, lalu rencana dihitung ulang (umpan balik)
- [x] Metode keputusan SPKC: SAW + pemeriksaan bobot AHP (CR 0,002) + analisis sensitivitas + veto
- [x] Chat wajib merujuk rencana dispatch aktif
- [x] Tes unit mesin keputusan lulus (7/7)

## Fase 2. Redesign setiap halaman
- [x] Tanya agent: sesi chat seperti ChatGPT (chat baru, pilih, hapus, contoh pertanyaan)
- [x] Live Operations: peta berwarna, rute berwarna sesuai ombak, label tidak bertumpuk
- [x] Control Center: status yang konsisten, label "Terlambat: mitigasi wajib", penomoran box seragam
- [x] Riwayat alert: tanpa tombol hapus riwayat, status tindak lanjut (disetujui/ditolak, oleh siapa, alasan)
- [x] Simulation Center dan docket: run sesuai tab, kolom rapi, alasan penolakan
- [x] KPI: grafik terbaca (6 skenario terakhir), tingkat persetujuan dan override
- [x] Manufacturer, Shipping, Distribution, Supplier: kolom terbaca, tanpa "None", data lengkap
- [x] Arsitektur: diagram terbaca, 10 agent termasuk Voyage Weather, panel asal bobot AHP
- [x] Governance: API key disamarkan, aturan persetujuan
- [x] Bahasa Indonesia lengkap untuk teks baru

## Fase 2b. Redesign konsol operasi modern (keputusan owner 1 Desember 2026)
- [x] Gaya baru diterapkan global: panel putih membulat, sidebar biru laut, aksi teal, pil status
- [x] Audit panel persona (pemilik, manajer silo, lima CEO, dosen)
- [x] Audit reviewer desain (AI slop, kemudahan dibaca)
- [x] Satu putaran perbaikan dari kedua audit
- [x] Gambar arsitektur baru dari ChatGPT di halaman Arsitektur (10 agent termasuk Voyage Weather, dua jalur informasi, Claude Haiku, Open-Meteo); bagian lain yang butuh gambar juga dibuat dengan ChatGPT
- [x] Putaran konfirmasi panel persona; temuan sisa diperbaiki (narasi bocor, sesi chat uji, teks panduan Live Ops)
- [x] Tangkapan layar ulang semua halaman, lalu PPT v3 dibangun ulang

## Fase 3. Verifikasi alur
- [x] Jalankan ulang stack dengan backend baru
- [x] Uji alur alarm: silo kritis, agent menghitung, pop-up, persetujuan, kapal berangkat, silo terisi
- [x] Uji alur penolakan: alasan wajib, rencana ulang muncul
- [x] Uji chat: jawaban sama dengan rencana dispatch
- [x] Smoke test semua endpoint dan tangkapan layar setiap halaman (EN dan ID)

## Fase 4. Presentasi (PPT v3)
- [x] Alur cerita: masalah, konsep agentic, arsitektur, 10 agent, dua jalur informasi, keputusan, hasil, penutup
- [x] Metode setiap agent dan alasannya (LightGBM, TFT, Random Forest, ARIMA, Weibull, DBSCAN, SAW, AHP, Haiku, Open-Meteo)
- [x] Tangkapan layar aplikasi terbaru dan ikon agent
- [x] Pemeriksaan visual setiap slide

## Fase 5. Naskah dan materi bacaan (PDF)
- [x] Pembagian tugas 4 anggota beserta urutan slide dan durasi
- [x] PDF per anggota: naskah, konsep yang perlu dikuasai, pertanyaan dosen dan jawabannya
- [x] Glosarium istilah produksi dan operasional semen di setiap PDF
- [x] PDF gabungan untuk latihan bersama

Pembahasan 10 agent dan metodenya dibagi ke keempat anggota, sesuai urutan alur kerja sistem.

| Anggota | Bagian | Agent dan metode yang dijelaskan |
|---|---|---|
| Nur Ilham Iskandar | Latar belakang masalah, konsep agentic AI, alur besar | Orchestrator Agent (loop perceive, reason, act); Stock Monitoring Agent (ARIMA untuk perkiraan stok habis) |
| Hamzah Arman Husni | Arsitektur multi-enterprise dan protokol A2A | ML Forecasting Agent (LightGBM quantile, pembanding TFT); Demand & Priority Agent (penilaian berbobot) |
| Balma Bahira Adzkia | Dua jalur informasi (alarm dan chat), demo aplikasi | Fleet Tracking Agent (geofence + DBSCAN, Random Forest ETA, Weibull); Voyage Weather Agent (Open-Meteo, toleransi keterlambatan); Narrator (Claude Haiku, number guard) |
| Aulia Gita Pratiwi | Metode keputusan, hasil KPI, tata kelola, penutup | Dispatch Planner Agent (veto, slack, SAW, AHP, sensitivitas); Distribution Agent dan Procurement Agent (ekstensi) |

Setiap anggota juga membaca ringkasan metode milik anggota lain, karena pertanyaan dosen bisa diarahkan ke siapa pun.

## Fase 6. Dokumen dan penyerahan
- [x] Perbarui laporan Word (fitur baru, metode keputusan) dan folder Penjelasan Agentic
- [x] Commit dan push ke GitHub (`main` dan `docs`), `.env` tidak ikut (titik simpan Fase 1 sampai 3 sudah di-push: 16db3e6)
- [x] Susun ulang ZIP pengumpulan dan salin ke folder Tugas Agentic

## Fase 7. Video pengantar sistem (motion video)
- [x] Kaji daftar skill video Claude (awesome-claude-video-skills) dan pilih gaya serta alat terbaik
  - Keputusan: HyperFrames (HTML + GSAP, render deterministik), karena sudah terpasang dan sudah teruji pada alur konten Aijen bersama ElevenLabs. Alternatif yang dikaji: Remotion (React, perlu build), explainroo (TTS lokal Kokoro, bukan suara kloning).
  - Gaya: product explainer dengan tangkapan layar asli, diagram beranimasi, kinetic text; visual mendarat tepat pada kata kunci narasi; caption per kata dari transkrip ElevenLabs.
  - Praktik yang diadopsi dari agent-video-toolkit dan saas-product-demo-video: sulih suara per adegan, durasi adegan mengikuti suara, caption dari timing kata ElevenLabs, musik latar di bawah suara, pemeriksaan contact sheet.
  - Suara: "Hamzah Aijen (PVC)", model eleven_multilingual_v2 (endpoint with-timestamps), stability 0,55, similarity 0,8, style 0,15, speed 1,0. Lebih tenang dari pengaturan iklan Aijen karena domain bisnisnya berbeda; versi uji adegan 1 disetujui owner.
  - Musik: "Shoulder Closures" (Gunnar Olsen, pustaka bebas hak cipta dari folder Aset Editing Video) pada volume 0,13; swoosh di pergantian adegan dan bunyi UI lembut saat penanda muncul.
  - Hasil: `video/video-pengantar.mp4` (sekitar 63 detik, 1920x1080, 30 fps) dan `video/video-pengantar.srt`; dibangun ulang dengan `python video/tts.py`, `python video/build_film.py`, lalu `npx hyperframes render` di `video/film`.
- [x] Naskah video pengantar 60 sampai 90 detik: masalah, sistem agentic, dua jalur informasi, hasil
- [x] Sulih suara ElevenLabs dengan suara kloning profesional milik sendiri (kunci dari folder Konten Aijen, tidak dicetak, tidak di-commit)
- [x] Storyboard, animasi, dan cuplikan layar aplikasi terbaru
- [x] Render MP4, subtitle, dan pemeriksaan visual setiap adegan

## Fase 8. Opsional (setelah penyerahan)
- [ ] Deploy: satu container Docker (Railway, Render, atau Hugging Face Spaces); basis data ke Supabase/Neon dan MongoDB Atlas
