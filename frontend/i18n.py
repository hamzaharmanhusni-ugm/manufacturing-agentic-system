"""Two languages (English, Bahasa Indonesia). T(text) returns the Indonesian version when the user picked it.
English stays the source text, so a missing entry simply shows English."""
import streamlit as st

ID = {
    # navigation
    "Global": "Global", "Enterprises": "Enterprise", "System": "Sistem",
    "Control Center": "Pusat Kendali", "Live Operations 3D": "Operasi Langsung 3D", "Ask the agents": "Tanya agent",
    "Alert history": "Riwayat alert", "Simulation Center": "Pusat Simulasi", "KPI & Analytics": "KPI & Analitik",
    "Cement Manufacturing": "Pabrik Semen", "Shipping & Logistics": "Pelayaran & Logistik", "Distribution": "Distribusi",
    "Supplier & Procurement": "Pemasok & Pengadaan", "Architecture": "Arsitektur", "Governance & Security": "Tata Kelola & Keamanan",
    "Synthetic data": "Data sintetis",
    # sidebar
    "Signed in as": "Masuk sebagai", "Language": "Bahasa", "Notifications": "Notifikasi",
    "No notifications for this role.": "Belum ada notifikasi untuk peran ini.",
    "Code decides · AI explains · People act": "Kode memutuskan · AI menjelaskan · Manusia bertindak",
    "Can sign dispatches": "Boleh menyetujui dispatch", "Can run scenarios": "Boleh menjalankan skenario", "yes": "ya", "no": "tidak",
    # page headers
    "Global Agentic Control Center": "Pusat Kendali Agentic Global",
    "Four enterprises, ten agents, one dispatch docket. Code decides, AI explains, people act.":
        "Empat enterprise, sepuluh agent, satu docket dispatch. Kode memutuskan, AI menjelaskan, manusia bertindak.",
    "Live Operations": "Operasi Langsung",
    "One simulated clock for the whole ecosystem: watch the agents think on the left and the real supply chain move on the right.":
        "Satu jam simulasi untuk seluruh ekosistem: peta rantai pasok di tengah, kerja para agent dapat dibuka sebagai tampilan AI.",
    "Alert history": "Riwayat alert",
    "Every alarm pushed by the agents, newest first. Alarms are kept here even when Telegram is not configured.":
        "Semua alarm yang dikirim para agent, terbaru di atas. Alarm tetap tercatat di sini walaupun Telegram belum diatur.",
    "Ask in your own words. Claude calls the enterprise agents as tools and answers only with their numbers.":
        "Tanyakan dengan kalimat sendiri. Claude memanggil agent setiap enterprise sebagai tool dan hanya menjawab dengan angka dari mereka.",
    "Trigger an event and watch the Orchestrator dispatch agents across enterprises":
        "Picu sebuah event dan lihat Orchestrator menugaskan agent lintas enterprise",
    "All values are computed live from the enterprise APIs on synthetic data; before-AI values are illustrative assumptions":
        "Semua nilai dihitung langsung dari API enterprise dengan data sintetis; nilai sebelum AI adalah asumsi ilustratif",
    "Every enterprise is an independent environment E_i = (U_i, M_i, D_i, A_i, P_i, G_i)":
        "Setiap enterprise adalah lingkungan mandiri E_i = (U_i, M_i, D_i, A_i, P_i, G_i)",
    "Code decides, AI explains, people act": "Kode memutuskan, AI menjelaskan, manusia bertindak",
    # sections
    "Enterprise ledger": "Buku besar enterprise",
    "each enterprise runs its own API, database, agents and data-sharing policy":
        "setiap enterprise menjalankan API, basis data, agent, dan kebijakan berbagi data sendiri",
    "Supply chain": "Rantai pasok", "packing plant stock and the live fleet": "stok packing plant dan armada langsung",
    "Agent registry": "Daftar agent", "Cross-enterprise message log": "Log pesan lintas enterprise",
    "agent to agent, newest first": "antar-agent, terbaru di atas",
    "How to read this view": "Cara membaca tampilan ini",
    "concepts from the course, shown by the agents and the world": "konsep agentic yang diperankan agent dan dunia nyata",
    "pull channel: ask in your own words, Claude calls the agents as tools":
        "kanal tarik: tanya dengan kalimat sendiri, Claude memanggil agent sebagai tool",
    "Alarms": "Alarm",
    "event-driven: the agents already did the work, nobody had to ask":
        "event-driven: agent sudah bekerja, tidak ada yang perlu bertanya",
    # alarm card
    "Agents recommend": "Agent merekomendasikan", "arrival in": "tiba dalam", "days": "hari", "stock lasts": "stok cukup",
    "No eligible vessel: escalate to Shipping": "Tidak ada kapal yang memenuhi syarat: eskalasi ke Pelayaran",
    "Available vessels found by the Fleet Tracking Agent (distance: vessel -> factory load port -> plant)":
        "Kapal tersedia dari Fleet Tracking Agent (jarak: kapal -> pelabuhan pabrik -> plant)",
    "Gap before arrival": "Celah sebelum kapal tiba", "without stock": "tanpa stok", "short": "kekurangan",
    "Money at stake (illustrative)": "Nilai uang (ilustratif)", "Voyage cost": "Biaya pelayaran", "margin protected": "margin terselamatkan",
    "Acknowledge": "Tandai dibaca",
    "Approve or reject the dispatch in Box 8 of the docket below. The clock waits for a person.":
        "Setujui atau tolak dispatch di Box 8 pada docket. Jam menunggu keputusan manusia.",
    "Telegram not configured (set TELEGRAM_TOKEN and TELEGRAM_USERID in .env)":
        "Telegram belum diatur (isi TELEGRAM_TOKEN dan TELEGRAM_USERID di .env)",
    "older alarm(s)": "alarm sebelumnya",
    # alert history
    "Low stock at a packing plant = ships found + distance + gap": "Stok packing plant rendah = kapal tersedia + jarak + celah",
    "Disruption (storm, delay, supplier) = replan": "Gangguan (badai, terlambat, pemasok) = rencana ulang",
    "Clear history": "Kosongkan riwayat", "acknowledged": "sudah dibaca",
    "No alarms yet. Try Live Operations 3D (Reset story, Play) or Simulation Center, scenario 2 Low stock at PP C.":
        "Belum ada alarm. Coba Operasi Langsung 3D (Reset story, Play) atau Pusat Simulasi, skenario 2 Low stock at PP C.",
    # ask page
    "Ask the agents about silos, ships, weather, maintenance or the dispatch plan":
        "Tanyakan ke agent soal silo, kapal, cuaca, perawatan, atau rencana dispatch",
    "The agents are working...": "Para agent sedang bekerja...", "New chat": "Chat baru", "Chat sessions": "Sesi chat",
    "Delete this chat": "Hapus chat ini", "Examples": "Contoh", "What do you want to know?": "Apa yang ingin Anda ketahui?",
    "Pick an example or type your own question below.": "Pilih contoh atau ketik pertanyaan Anda di bawah.",
    "No chats yet. Your questions are saved here.": "Belum ada percakapan. Pertanyaan Anda tersimpan di sini.", "Agents consulted": "Agent yang ditanya",
    "Open the chat: ask about silos, ships, weather, maintenance or the plan":
        "Buka chat: tanya soal silo, kapal, cuaca, perawatan, atau rencana",
    "Open the full dispatch docket": "Buka docket dispatch lengkap", "Analyse one scenario step by step": "Analisis satu skenario langkah demi langkah",
    "Full scenario analysis": "Analisis skenario lengkap",
    "Channel 1 · Alarm to head office": "Jalur 1 · Alarm ke kantor pusat", "Channel 2 · Prompt": "Jalur 2 · Prompt (bertanya)",
    "The system watches silos, ships and weather by itself. When something crosses a limit, the agents work out the answer and send it to head office (pop-up, Alert history, Telegram).":
        "Sistem memantau silo, kapal, dan cuaca sendiri. Saat ada yang melewati batas, agent menghitung jawabannya dan mengirimnya ke kantor pusat (pop-up, Riwayat alert, Telegram).",
    "A person asks in their own words. Claude calls the agents as tools (silos, forecast, ships, weather, maintenance, plan) and answers only with their numbers.":
        "Pengguna bertanya dengan kalimat sendiri. Claude memanggil agent sebagai tool (silo, forecast, kapal, cuaca, perawatan, rencana) dan menjawab hanya dengan angka dari mereka.",
    "open alarm(s)": "alarm terbuka", "Open Alert history": "Buka Riwayat alert",
    "Packing plant (green safe, amber watch, red critical)": "Packing plant (hijau aman, oranye waspada, merah kritis)",
    "Factory (load port)": "Pabrik (load port)", "Factory main silos (load port)": "Silo utama pabrik (load port)",
    # enterprise and KPI pages
    "No decisions yet": "Belum ada keputusan", "approved / decided": "disetujui / diputuskan", "rejected / decided": "ditolak / diputuskan",
    "Avg days of cover": "Rata-rata hari ketersediaan", "Stock-out risk series": "Seri berisiko kehabisan stok", "On-time delivery": "Pengiriman tepat waktu",
    "Vessels delayed": "Kapal terlambat", "Min material coverage": "Cakupan bahan terendah",
    "Values after each run. The chart shows the last six runs; the table lists every run.": "Nilai setelah setiap simulasi. Grafik menampilkan enam simulasi terakhir; tabel memuat seluruh simulasi.",
    "Scenario run": "Simulasi skenario", "Time": "Waktu", "before": "sebelum", "after": "sesudah",
    "Packing plant": "Packing plant", "Original vessel": "Kapal rencana awal", "Adaptive vessel": "Kapal rencana adaptif",
    "Original arrival (h)": "Kedatangan rencana awal (jam)", "Adaptive arrival (h)": "Kedatangan rencana adaptif (jam)", "Stock-out (days)": "Kehabisan stok (hari)",
    "Vessel changed": "Kapal berganti", "Days of cover": "Hari ketersediaan", "Daily demand P50 (t)": "Permintaan harian P50 (t)", "Cement type": "Jenis semen",
    "Yes": "Ya", "No": "Tidak", "Vessel": "Kapal", "Status": "Status", "Mode": "Mode", "Cargo": "Muatan", "Destination": "Tujuan", "ETA (h)": "ETA (jam)",
    "ETA range (± h)": "Rentang ETA (± jam)", "Speed (kn)": "Kecepatan (kn)", "Heading (°)": "Haluan (°)", "Failure risk 14 d (%)": "Risiko kerusakan 14 hari (%)",
    "Blocked (risk > 50 %)": "Diblokir (risiko > 50 %)", "Data flags": "Catatan data", "Route weather": "Cuaca rute", "Wave here (m)": "Gelombang di lokasi (m)",
    "Wind here (kn)": "Angin di lokasi (kn)", "GPS age (h)": "Usia data GPS (jam)",
    "stale GPS ping": "data GPS kedaluwarsa", "geofence/DBSCAN status conflict": "status geofence dan DBSCAN tidak sesuai", "failure risk above 30 %": "risiko kerusakan di atas 30 %",
    "low": "rendah", "medium": "sedang", "high": "tinggi", "not advised": "tidak disarankan", "normal": "normal", "disrupted": "terganggu",
    "Blocked: Weibull failure risk over the next 14 days above 50 %; the vessel should dock for maintenance instead of sailing. Route weather: highest wave on the route to the destination for a departure now.":
        "Diblokir: risiko kerusakan Weibull dalam 14 hari ke depan di atas 50 %; kapal sebaiknya menjalani perawatan dan tidak berlayar. Cuaca rute: gelombang tertinggi pada rute menuju tujuan untuk keberangkatan saat ini.",
    "Source": "Sumber", "Highest wave on each route for a departure now": "Gelombang tertinggi pada setiap rute untuk keberangkatan saat ini",
    "Max wave (m)": "Gelombang maksimum (m)", "Sailing risk": "Risiko pelayaran", "Status (geofence)": "Status (geofence)", "Status (DBSCAN)": "Status (DBSCAN)",
    "DBSCAN cluster size": "Ukuran klaster DBSCAN", "Voyage": "Pelayaran", "From": "Asal", "To": "Tujuan", "Departed": "Berangkat", "Arrived": "Tiba",
    "Distance (nm)": "Jarak (nm)", "Avg speed (kn)": "Kecepatan rata-rata (kn)", "Avg wave (m)": "Gelombang rata-rata (m)", "Cargo (t)": "Muatan (t)",
    "Duration (h)": "Durasi (jam)", "Planned (h)": "Rencana (jam)", "On time": "Tepat waktu", "Quantity (t)": "Jumlah (t)", "Assigned at": "Waktu penugasan",
    "Decision": "Keputusan", "Maintenance status": "Status perawatan", "Failure risk 14 d (Weibull)": "Risiko kerusakan 14 hari (Weibull)",
    "Engine temperature (°C)": "Suhu mesin (°C)", "Vibration (mm/s)": "Getaran (mm/s)", "Running hours since service": "Jam operasi sejak servis",
    "At risk: stock below safety stock, under 3 days of stock, or order fill rate under 50 %.": "Berisiko: stok di bawah stok pengaman, stok kurang dari 3 hari, atau tingkat pemenuhan pesanan di bawah 50 %.",
    "Region": "Wilayah", "Served by": "Dilayani oleh", "Stock (bags)": "Stok (sak)", "Safety stock (bags)": "Stok pengaman (sak)", "Daily offtake (bags)": "Penyerapan harian (sak)",
    "Open orders (bags)": "Pesanan terbuka (sak)", "Fill rate": "Tingkat pemenuhan", "Days of stock": "Hari stok", "Below safety stock": "Di bawah stok pengaman",
    "At risk": "Berisiko", "Regions at risk": "Wilayah berisiko", "of": "dari", "regions": "wilayah", "Stock": "Stok", "Safety stock": "Stok pengaman",
    "50 % risk threshold": "Ambang risiko 50 %", "Order": "Pesanan", "Distributor": "Distributor", "Order date": "Tanggal pesanan", "Due date": "Tanggal jatuh tempo",
    "Ordered (bags)": "Dipesan (sak)", "Fulfilled (bags)": "Terpenuhi (sak)", "served by": "dilayani oleh", "bags in stock": "sak dalam stok",
    "days of stock": "hari stok", "safety stock": "stok pengaman", "bags": "sak", "fill rate": "tingkat pemenuhan", "open orders": "pesanan terbuka",
    "90+ days": "90+ hari", "Single-supplier materials": "Bahan dengan satu pemasok", "one supplier only": "hanya satu pemasok",
    "Supplier ID": "ID pemasok", "Supplier": "Pemasok", "Material": "Bahan", "Capacity per day": "Kapasitas per hari", "Availability (%)": "Ketersediaan (%)",
    "OTIF (%)": "OTIF (%)", "Lead time (days)": "Waktu tunggu (hari)", "Risk flag": "Status risiko",
    "Coverage = available supplier capacity / daily use, capped at 100 %. Days of supply shows 90+ when supplier inflow covers daily use, because stock is then not falling; on-hand days counts stock alone without new deliveries.":
        "Cakupan = kapasitas pemasok yang tersedia / pemakaian harian, dengan batas atas 100 %. Hari pasokan bernilai 90+ ketika pasokan pemasok menutup pemakaian harian sehingga stok tidak berkurang; hari stok di gudang menghitung stok saat ini tanpa pengiriman baru.",
    "On-hand stock in days of use (no new deliveries)": "Stok di gudang dalam hari pemakaian (tanpa pengiriman baru)", "Days": "Hari",
    "Code": "Kode", "On hand": "Stok di gudang", "Daily use": "Pemakaian harian", "On-hand days": "Hari stok di gudang", "Supply coverage": "Cakupan pasokan",
    "Days of supply": "Hari pasokan", "Suppliers": "Jumlah pemasok", "Single supplier": "Satu pemasok", "Critical for production": "Kritis bagi produksi", "Risk": "Risiko",
    "PO number": "Nomor PO", "Quantity": "Jumlah", "PO date": "Tanggal PO", "open": "terbuka", "received": "diterima", "late": "terlambat", "in transit": "dalam pengiriman",
    "risk": "risiko", "coverage": "cakupan", "days of supply": "hari pasokan", "on-hand days": "hari stok di gudang", "critical for production": "kritis bagi produksi",
    "single supplier": "satu pemasok", "Override rate": "Tingkat penolakan",
    # architecture and governance pages
    "{n} agents across one orchestrator and four enterprise APIs": "{n} agent pada satu orchestrator dan empat API enterprise",
    "Layer view": "Tampilan lapisan", "1. People and channels": "1. Pengguna dan kanal", "2. Global Orchestrator :8000": "2. Global Orchestrator :8000",
    "3. Enterprise APIs, agents and data stores": "3. API enterprise, agent, dan penyimpanan data", "Head office and enterprise managers": "Kantor pusat dan manajer enterprise",
    "Streamlit dashboards :3000": "Dashboard Streamlit :3000", "Pages and actions filtered by role": "Halaman dan tindakan disaring sesuai peran",
    "Approve, or reject with a reason": "Setujui, atau tolak dengan alasan", "Channel 1: event alarm (push)": "Kanal 1: alarm berbasis event (push)",
    "Pop-up in the dashboard": "Pop-up di dashboard", "Telegram when TELEGRAM_TOKEN is set": "Telegram apabila TELEGRAM_TOKEN diisi",
    "Channel 2: Ask the agents (prompt)": "Kanal 2: Tanya agent (prompt)", "Question in plain language": "Pertanyaan dalam bahasa sehari-hari",
    "Claude Haiku calls the agents as tools": "Claude Haiku memanggil agent sebagai tool", "prototype extension": "ekstensi prototipe",
    "The orchestrator calls each agent over HTTP with an X-API-Key (A2A task call). Each agent reads only its own enterprise database. Results return to the Dispatch Planner, the Narrator explains them, and a person approves or rejects; a rejection starts a replan.":
        "Orchestrator memanggil setiap agent melalui HTTP dengan X-API-Key (A2A task call). Setiap agent hanya membaca basis data enterprise miliknya. Hasil kembali ke Dispatch Planner, Narrator menjelaskannya, dan seorang pengguna menyetujui atau menolak; penolakan memulai penyusunan rencana ulang.",
    "Two information channels": "Dua kanal informasi", "1. Event-driven alarm (push)": "1. Alarm berbasis event (push)",
    "A sensor crosses a rule (silo below threshold, vessel delay, high wave). The orchestrator runs the agents on its own and pushes the result to head office: a pop-up in the dashboard, an entry in Alert history, and a Telegram message when TELEGRAM_TOKEN is set.":
        "Sensor melewati aturan (silo di bawah ambang, kapal terlambat, gelombang tinggi). Orchestrator menjalankan agent secara mandiri dan mengirim hasilnya ke kantor pusat: pop-up di dashboard, entri di Riwayat alert, dan pesan Telegram apabila TELEGRAM_TOKEN diisi.",
    "2. Ask the agents (prompt)": "2. Tanya agent (prompt)",
    "A user asks a question in plain language. Claude Haiku (claude-haiku-5-5) calls the agents as tools and answers only with the numbers they return. A number guard rejects any figure that did not come from an agent.":
        "Pengguna mengajukan pertanyaan dalam bahasa sehari-hari. Claude Haiku (claude-haiku-5-5) memanggil agent sebagai tool dan menjawab hanya dengan angka dari agent. Number guard menolak setiap angka yang tidak berasal dari agent.",
    "Decision method": "Metode keputusan",
    "SAW ship ranking with AHP-derived weights; code decides, people approve": "Peringkat kapal SAW dengan bobot hasil AHP; kode memutuskan, manusia menyetujui",
    "Arrival time": "Waktu kedatangan", "Capacity": "Kapasitas", "Proven calls": "Riwayat sandar", "Evidence": "Bukti data", "Wave height": "Tinggi gelombang",
    "Criterion": "Kriteria", "Type": "Jenis", "Weight used": "Bobot yang digunakan", "AHP weight": "Bobot AHP",
    "**Hard filters (veto) before ranking:** vessel in maintenance; committed or loaded with cargo for another plant; cement type not carried; wave above 2.5 m; Weibull 14-day failure risk above 50 %. **Slack rule:** arrival less than 24 h before stock-out is flagged. **Assignment:** greedy, highest-priority plant first, one vessel per plant.":
        "**Filter keras (veto) sebelum pemeringkatan:** kapal dalam perawatan; kapal sudah berkomitmen atau memuat kargo untuk plant lain; jenis semen tidak sesuai; gelombang di atas 2,5 m; risiko kerusakan Weibull 14 hari di atas 50 %. **Aturan slack:** kedatangan kurang dari 24 jam sebelum stock-out ditandai. **Penugasan:** greedy, dimulai dari plant berprioritas tertinggi, satu kapal per plant.",
    "**Sensitivity:** the arrival and capacity weights are moved by +/-20 % and the planner reports whether the winning vessel changes.":
        "**Sensitivitas:** bobot waktu kedatangan dan kapasitas digeser +/-20 %, lalu planner melaporkan apakah kapal terbaik berubah.",
    "Where the weights come from": "Asal bobot",
    "AHP pairwise comparison (Saaty scale). Row criterion compared with column criterion.": "Perbandingan berpasangan AHP (skala Saaty). Kriteria baris dibandingkan dengan kriteria kolom.",
    "consistent": "konsisten", "inconsistent": "tidak konsisten",
    "CR below 0.10 means the judgements are consistent. The planner keeps the proposal weights; AHP confirms their order and consistency. The largest gap is evidence: 0.185 by AHP, 0.15 used.":
        "CR di bawah 0,10 berarti penilaian konsisten. Planner tetap menggunakan bobot proposal; AHP mengonfirmasi urutan dan konsistensinya. Selisih terbesar ada pada bukti data: 0,185 menurut AHP, 0,15 yang digunakan.",
    "Enterprise environments E_i": "Lingkungan enterprise E_i", "U · Users and roles": "U · Pengguna dan peran", "M · Application modules": "M · Modul aplikasi",
    "D · Local datasets": "D · Dataset lokal", "A · AI agents": "A · Agent AI", "P · Protocols and APIs": "P · Protokol dan API", "G · Governance policy": "G · Kebijakan tata kelola",
    "Hosted by the Global Orchestrator": "Dijalankan oleh Global Orchestrator", "Heterogeneous technology choices": "Pilihan teknologi heterogen",
    "prototype, not the organisations' real systems": "prototipe, bukan sistem nyata organisasi",
    "What comes from the proposal and what was added": "Komponen dari proposal dan tambahan prototipe",
    "API keys are masked (first 4 characters). A Packing Plant Manager role is planned: read access to one plant's silos and incoming vessels, no approval rights. It is not active in this prototype.":
        "API key ditampilkan tersamar (empat karakter pertama). Peran Packing Plant Manager direncanakan: akses baca ke silo dan kapal masuk pada satu plant, tanpa hak persetujuan. Peran ini belum aktif pada prototipe.",
    "Approval rules": "Aturan persetujuan", "Who can approve a dispatch": "Peran yang berwenang menyetujui dispatch",
    "Agents only recommend. Every dispatch waits in the state 'Requires human approval'.": "Agent hanya memberi rekomendasi. Setiap dispatch menunggu dengan status 'Requires human approval'.",
    "A rejection requires a written reason; the request is refused without one.": "Penolakan wajib disertai alasan tertulis; permintaan tanpa alasan ditolak sistem.",
    "After a rejection the planner drops that vessel for that plant and plans again (replan), so the next option is proposed.":
        "Setelah penolakan, planner mengeluarkan kapal tersebut untuk plant itu dan menyusun rencana ulang (replan), sehingga opsi berikutnya diajukan.",
    "The audit log is append-only: approvals, rejections with reason, denied attempts, scenario runs and resets are added, never edited.":
        "Audit log bersifat append-only: persetujuan, penolakan beserta alasan, upaya yang ditolak, run skenario, dan reset hanya ditambahkan, tidak pernah diubah.",
    # docket, control center, alert history, simulation
    "chosen: fastest, none arrives in time": "dipilih: tercepat, tidak ada kapal yang tiba tepat waktu", "Stable": "Stabil", "Sensitive": "Sensitif",
    "Gap": "Celah", "Weather wait": "Menunggu cuaca", "warning(s)": "peringatan", "none eligible": "tidak ada yang memenuhi syarat", "Plant": "Plant",
    "Rank": "Peringkat", "Score": "Skor", "Stock-out": "Stok habis", "Qty t": "Jumlah t",
    "arrival including loading and weather": "perkiraan tiba, termasuk pemuatan dan cuaca",
    "hours between pessimistic arrival and stock-out": "selisih jam antara perkiraan tiba terlambat dan stok habis", "Slack": "Selisih waktu",
    "Chosen by": "Dasar pemilihan", "illustrative: Rp 150 million per vessel-day": "ilustrasi: Rp 150 juta per hari kapal", "Cost Rp M": "Biaya Rp jt",
    "illustrative: Rp 250,000 margin per ton": "ilustrasi: margin Rp 250.000 per ton", "Margin kept Rp M": "Margin terjaga Rp jt", "Alternatives": "Alternatif",
    "Notes": "Catatan", "after stock-out": "setelah stok habis", "Approval box": "Kotak persetujuan", "cannot sign": "tidak berwenang menyetujui",
    "pending": "menunggu", "Waiting for the agents to finish.": "Menunggu para agent selesai bekerja.",
    "No dispatch needs a signature for this run.": "Tidak ada dispatch yang memerlukan persetujuan pada run ini.", "priority": "prioritas",
    "High": "Tinggi", "Medium": "Sedang", "Low": "Rendah", "stock-out": "stok habis", "slack": "selisih", "Reason": "Alasan",
    "Late: mitigation required": "Terlambat: mitigasi wajib", "Approve": "Setujui", "Reject": "Tolak", "Reason for rejection (required)": "Alasan penolakan (wajib)",
    "For example: vessel needed for maintenance; prefer a transfer from another plant": "Contoh: kapal dijadwalkan untuk perawatan; utamakan transfer dari plant lain",
    "Confirm rejection": "Konfirmasi penolakan", "Write a reason of at least 3 characters.": "Tuliskan alasan minimal 3 karakter.",
    "APIs operational": "API beroperasi", "APIs degraded": "API menurun", "APIs down": "API tidak aktif", "APIs unknown": "Status API tidak diketahui",
    "need attention": "perlu ditangani", "all clear": "semua aman", "system": "sistem", "Mitigation options": "Opsi mitigasi",
    "Approve or reject the dispatch in the Approval box of the docket (last box). The clock waits for a person.":
        "Setujui atau tolak dispatch di kotak persetujuan pada docket (kotak terakhir). Jam menunggu keputusan manusia.",
    "audit trail, append-only": "jejak audit, hanya dapat ditambah", "No dispatch decision linked": "Tidak ada keputusan dispatch yang terkait",
    "decision not found": "keputusan tidak ditemukan", "Pending": "Menunggu persetujuan", "Approved": "Disetujui", "Rejected": "Ditolak",
    "Superseded": "Digantikan", "No decision": "Tanpa keputusan", "by": "oleh", "acknowledged": "sudah dikonfirmasi", "Acknowledged": "Dikonfirmasi pada",
    "LATE": "TERLAMBAT", "Follow-up": "Tindak lanjut", "Displayed run": "Run yang ditampilkan", "started": "dimulai",
    "The selected scenario has not been run yet. The docket below still shows the previous run. Press Run scenario to replace it.":
        "Skenario yang dipilih belum dijalankan. Docket di bawah masih menampilkan run sebelumnya. Tekan Run scenario untuk menggantinya.",
    # redesign round 2: control center, alarms, alert history, architecture
    "plant critical": "packing plant kritis", "plants critical": "packing plant kritis", "runs out in": "habis dalam", "days": "hari",
    "All packing plants have enough stock.": "Stok seluruh packing plant mencukupi.",
    "dispatch waits for your approval.": "pengiriman menunggu persetujuan Anda.", "dispatches wait for your approval.": "pengiriman menunggu persetujuan Anda.",
    "No dispatch waits for your approval.": "Tidak ada pengiriman yang menunggu persetujuan Anda.", "To sign": "Perlu disetujui",
    "dispatch decisions": "keputusan pengiriman", "Plants at risk": "Packing plant berisiko",
    "stock lasts less than the next delivery": "stok habis sebelum kiriman berikutnya tiba", "behind planned arrival": "melewati jadwal tiba",
    "Open alarms": "Alarm terbuka", "open alarm": "alarm terbuka", "open alarms": "alarm terbuka", "No open alarm.": "Tidak ada alarm terbuka.",
    "Enterprises online": "Enterprise aktif", "all systems answering": "seluruh sistem merespons", "check the enterprise systems": "periksa sistem enterprise",
    "Ask in your own words. Claude calls the agents and answers with their numbers.":
        "Ajukan pertanyaan dengan kalimat Anda sendiri. Claude memanggil para agent dan menjawab berdasarkan angka dari mereka.",
    "agents active": "agent aktif", "synced": "tersinkron", "Open dashboard": "Buka dasbor",
    "the agents already did the work, nobody had to ask": "para agent sudah menyelesaikan analisisnya tanpa perlu diminta",
    "In-app only": "Hanya di aplikasi", "Telegram + in-app": "Telegram dan aplikasi",
    "Available vessels found by the Fleet Tracking Agent": "Kapal tersedia yang ditemukan Fleet Tracking Agent",
    "arrives after stock-out": "tiba setelah stok habis", "Mitigation": "Mitigasi", "voyage cost": "biaya pelayaran", "Approval": "Persetujuan",
    "alarm(s), last 50 kept": "alarm, 50 terakhir disimpan", "Two kinds": "Dua jenis",
    "People use one dashboard. The orchestrator asks the agents inside each enterprise over A2A; every agent reads only its own data.":
        "Pengguna bekerja melalui satu dasbor. Orchestrator menghubungi agent di setiap enterprise melalui A2A; setiap agent hanya membaca datanya sendiri.",
    "The same layers as text": "Lapisan yang sama dalam bentuk teks",
    # redesign round 2: KPI and enterprise pages
    "Forecast error (WAPE)": "Galat prakiraan (WAPE)", "lower is better": "makin rendah makin baik", "Arrival time error": "Selisih waktu tiba",
    "average miss per voyage": "rata-rata selisih per pelayaran", "Products at stock-out risk": "Produk berisiko kehabisan stok",
    "under 3 days of cover": "ketahanan stok di bawah 3 hari", "all plants and cement types": "seluruh packing plant dan jenis semen",
    "synthetic voyages": "pelayaran sintetis", "last run": "run terakhir", "no run yet": "belum ada run", "Plan changes": "Perubahan rencana",
    "after a disruption": "setelah gangguan", "Dispatch response (minutes)": "Waktu respons dispatch (menit)", "Before AI": "Sebelum AI", "After AI": "Sesudah AI",
    "On-time delivery is lower after AI because the 78 % before value is an assumed baseline, while the after-AI value is measured on synthetic voyages that include weather and equipment delays.":
        "Ketepatan waktu pengiriman lebih rendah sesudah AI karena nilai 78 % sebelum AI merupakan asumsi dasar, sedangkan nilai sesudah AI diukur pada pelayaran sintetis yang mencakup keterlambatan akibat cuaca dan peralatan.",
    "On-time delivery (%)": "Ketepatan waktu pengiriman (%)", "Lowest material coverage (%)": "Cakupan bahan baku terendah (%)", "Run": "Run",
    "Values after each run, last six runs": "Nilai setelah setiap run, enam run terakhir",
    "Metrics that stayed at zero are hidden. The table lists every run.": "Metrik yang tetap bernilai nol disembunyikan. Tabel memuat seluruh run.",
    "Hours until arrival": "Jam hingga tiba",
    "Silo stock, demand forecast and delivery priority for the nine packing plants": "Stok silo, prakiraan permintaan, dan prioritas pengiriman untuk sembilan packing plant",
    "level sensors": "sensor level", "Expected daily demand": "Perkiraan permintaan harian", "median forecast, next 14 days": "prakiraan median, 14 hari ke depan",
    "Low-stock silos": "Silo berstok rendah", "level under 25 %": "level di bawah 25 %",
    "Which plant to supply first (priority score 1 to 5)": "Packing plant yang dipasok lebih dahulu (skor prioritas 1 sampai 5)",
    "Priority score (5 = supply first)": "Skor prioritas (5 = dipasok lebih dahulu)", "Days until stock-out": "Hari hingga stok habis",
    "Expected daily demand (t)": "Perkiraan permintaan harian (t)", "Days of cover vs days until stock-out": "Hari ketahanan stok dibanding hari hingga stok habis",
    "Red band: stock runs out within 3 days. Hover a point for the plant name.": "Pita merah: stok habis dalam 3 hari. Arahkan kursor ke titik untuk melihat nama packing plant.",
    "Where each vessel is, when it arrives and whether it is fit to sail. Shipment is a separate subsidiary and shares only position, status, arrival times and voyage history":
        "Posisi setiap kapal, waktu tibanya, dan kelayakannya untuk berlayar. Shipment merupakan anak perusahaan terpisah dan hanya membagikan posisi, status, waktu tiba, serta riwayat pelayaran",
    "Dock after arrival": "Sandar setelah tiba", "Arrives in (h)": "Tiba dalam (jam)", "Arrival range (± h)": "Rentang waktu tiba (± jam)",
    "Breakdown risk (14 d)": "Risiko kerusakan (14 hari)", "Must dock": "Wajib sandar",
    "Must dock: chance of an engine breakdown in the next 14 days is above 50 %. A berthed or anchored vessel stays in port for maintenance; a vessel at sea finishes its voyage and docks on arrival. Route weather: highest wave on the route to the destination for a departure now.":
        "Wajib sandar: peluang kerusakan mesin dalam 14 hari ke depan di atas 50 %. Kapal yang sedang sandar atau berlabuh tetap di pelabuhan untuk perawatan; kapal yang sedang berlayar menyelesaikan pelayarannya dan sandar setelah tiba. Cuaca rute: gelombang tertinggi pada rute menuju tujuan untuk keberangkatan saat ini.",
    "Failure risk 14 d": "Risiko kerusakan 14 hari", "Wave (m)": "Gelombang (m)", "Arrival (h)": "Tiba (jam)", "Capacity (t)": "Kapasitas (t)",
    "Distributor stock, orders and fill rate per region. Prototype extension beyond the original proposal. Unit: 50 kg bags, 20 bags = 1 t":
        "Stok distributor, pesanan, dan fill rate per wilayah. Perluasan prototipe di luar proposal awal. Satuan: sak 50 kg, 20 sak = 1 t",
    "A region is at risk when any one of three rules holds: stock below safety stock, under 3 days of stock, or order fill rate under 50 %. The reason column shows which rule applies.":
        "Suatu wilayah dinyatakan berisiko apabila salah satu dari tiga aturan terpenuhi: stok di bawah stok pengaman, stok kurang dari 3 hari, atau fill rate pesanan di bawah 50 %. Kolom alasan menunjukkan aturan yang berlaku.",
    "per day": "per hari", "reason per region in the table": "alasan per wilayah tercantum di tabel", "below safety stock": "di bawah stok pengaman",
    "at risk because of": "berisiko karena", "unfulfilled": "belum terpenuhi",
    "Raw material stock, supplier reliability and purchase orders. Prototype extension beyond the original proposal":
        "Stok bahan baku, keandalan pemasok, dan pesanan pembelian. Perluasan prototipe di luar proposal awal",
    "single source": "pemasok tunggal",
    "Single source: only one supplier delivers this material, so any disruption at that supplier stops supply. The supplier itself can still be running normally.":
        "Pemasok tunggal: hanya satu pemasok yang mengirim bahan ini, sehingga gangguan pada pemasok tersebut menghentikan pasokan. Pemasok itu sendiri dapat tetap beroperasi normal.",
    "agent": "agent", "agents": "agent", "runs on demand": "berjalan sesuai kebutuhan", "Data quality (GPS evidence)": "Kualitas data (bukti GPS)",
    "Loading the latest data from the four enterprises...": "Memuat data terbaru dari keempat perusahaan...",
    # supply chain map (Leaflet, same icons as Live Operations)
    "days left": "hari tersisa", "d": "h", "label = days of stock left": "label = sisa hari stok",
    "Vessel, outline = state (blue sailing loaded, grey empty, orange loading, light grey maintenance)": "Kapal, warna garis tepi = keadaan (biru berlayar bermuatan, abu-abu kosong, oranye memuat, abu-abu muda perawatan)",
    "Dashed blue line = loaded vessel to its packing plant": "Garis biru putus-putus = kapal bermuatan menuju packing plant tujuannya",
    "for this role": "untuk peran ini",
}


def lang():
    return st.session_state.get("lang", "English")


def T(text):
    return ID.get(text, text) if lang() == "Bahasa Indonesia" else text
