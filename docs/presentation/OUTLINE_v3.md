# Kerangka PPT v3 (acuan slide dan naskah)

Durasi sasaran 30 sampai 35 menit (sekitar 1 menit per slide). Bahasa Indonesia baku. Setiap slide mencantumkan nama pembicara di kicker.

## Bagian A. Nur Ilham Iskandar: masalah dan konsep agentic
1. Sampul: judul, empat anggota beserta NIM, dosen pengampu Prof. Dr. Azhari, M.T.
2. Agenda dan pembagian pembicara (empat bagian, siapa membawakan apa)
3. Masalah: tiga departemen, dua perusahaan, satu keputusan dispatch (silo pabrik ke 9 packing plant, 19 kapal)
4. Mengapa agentic, bukan sekadar dashboard atau otomasi: loop perceive, reason, act; agent memutuskan sendiri kapan bekerja
5. Alur besar sistem (diagram alur kerja garis besar)
6. Orchestrator Agent: menerima event, menyusun tugas, fan-out paralel, menggabungkan hasil; alasan memilih orkestrasi terpusat
7. Stock Monitoring Agent: usable stock dan days of cover (Pers. 1 dan 2), ARIMA untuk proyeksi stok habis; alasan memilih ARIMA

## Bagian B. Hamzah Arman Husni: arsitektur dan agent perencanaan permintaan
8. Empat enterprise independen, E_i = (U, M, D, A, P, G)
9. Arsitektur berlapis: dashboard, orchestrator, API enterprise, basis data (10 agent)
10. Protokol A2A dan kebijakan berbagi data (X-API-Key, endpoint /agents/*/run, data yang boleh keluar)
11. ML Forecasting Agent: LightGBM quantile P10, P50, P90; pembanding TFT; alasan memilih LightGBM
12. Demand & Priority Agent: penilaian berbobot lima kriteria (Pers. 14)
13. Integrasi data heterogen: camelCase, UPPER_SNAKE, satuan sak

## Bagian C. Balma Bahira Adzkia: armada, cuaca, dan dua jalur informasi
14. Fleet Tracking Agent (1): geofence + DBSCAN untuk status kapal; alasan memilih DBSCAN
15. Fleet Tracking Agent (2): Random Forest untuk ETA dan Weibull untuk risiko kerusakan; alasan masing-masing
16. Voyage Weather Agent: Open-Meteo Marine, jendela keberangkatan 72 jam, toleransi keterlambatan
17. Satu ETA: ETA Random Forest + menunggu cuaca + tambahan karena ombak
18. Dua jalur informasi: alarm (push) dan prompt (pull)
19. Jalur 1, alarm ke kantor pusat: pop-up, Riwayat alert, Telegram
20. Jalur 2, Tanya agent: Claude Haiku sebagai pemanggil tool, sesi chat; alasan memilih Haiku
21. Narrator Agent dan number guard: AI menjelaskan, tidak membuat angka
22. Live Operations: dunia simulasi berjalan, langkah demo

## Bagian D. Aulia Gita Pratiwi: keputusan, hasil, dan tata kelola
23. Dispatch Planner (1): veto (filter keras) dan aturan slack
24. Dispatch Planner (2): SAW untuk peringkat kapal, bobot dan rumus
25. AHP untuk asal bobot: matriks berpasangan, lambda max, CI, CR
26. Analisis sensitivitas dan rank reversal
27. Kotak persetujuan: human in the loop, penolakan wajib beralasan, rencana ulang otomatis
28. Distribution Agent dan Procurement Agent (ekstensi)
29. Hasil KPI: sebelum dan sesudah AI
30. Tata kelola dan keamanan
31. Pengujian: tes unit 7/7, smoke test 21/21
32. Batasan dan langkah berikutnya
33. Penutup dan sesi tanya jawab
