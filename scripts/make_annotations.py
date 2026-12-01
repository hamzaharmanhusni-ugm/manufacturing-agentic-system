"""Annotated, step-by-step screenshots of the running app (the app itself is not restyled).

python scripts/make_annotations.py  ->  "Penjelasan Agentic/NN-*.png"
Raw captures: docs/screenshots/walk-*.png and data-*.png, 1600x950 viewport, taken from the running app with Playwright.
Live Operations shots (walk-live-1..6) follow one story after Reset story with "AI view: show agents" on, page scrolled 150 px."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "docs" / "screenshots"
OUT = ROOT / "Penjelasan Agentic"
F = lambda n, b=False: ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf" if b else "C:/Windows/Fonts/segoeui.ttf", n)
NAVY, INK, MUTED, PAPER = (11, 27, 51), (15, 23, 42), (71, 85, 105), (246, 248, 251)
COL = {"GLB": (11, 27, 51), "MFG": (29, 78, 216), "SHP": (14, 116, 144), "DST": (146, 64, 14), "SUP": (91, 33, 182), "HUM": (217, 119, 6), "RED": (185, 28, 28), "SKY": (2, 132, 199)}
PANEL = 760


def wrap(d, text, font, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) > width:
            lines.append(cur)
            cur = w
        else:
            cur = t
    return lines + [cur]


def make(name, shot, step, title, subtitle, marks, concept, crop=None):
    """marks: list of (x, y, w, h, colour, heading, text) on the 1600x950 screenshot."""
    im = Image.open(SHOTS / shot).convert("RGB")
    if crop:
        im = im.crop((0, 0, im.width, crop))  # ponytail: keep only the part the marks explain
    W, H = im.width, 950
    canvas = Image.new("RGB", (W + PANEL, H), PAPER)
    canvas.paste(im, (0, 0))
    over = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(over)
    for i, (x, y, w, h, c, _, _) in enumerate(marks):
        col = COL[c]
        od.rectangle([x, y, x + w, y + h], fill=col + (28,), outline=col + (255,), width=5)
    canvas = Image.alpha_composite(canvas.convert("RGBA"), over).convert("RGB")
    d = ImageDraw.Draw(canvas)
    for i, (x, y, w, h, c, _, _) in enumerate(marks):
        cx, cy = max(x + 2, 22), max(y + 2, 22)
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=COL[c], outline="white", width=3)
        d.text((cx, cy), str(i + 1), fill="white", font=F(24, True), anchor="mm")
    # side panel
    px = W + 32
    d.rectangle([W, 0, W + PANEL, H], fill=PAPER)
    d.line([W, 0, W, H], fill=(203, 213, 225), width=2)
    d.text((px, 30), step if isinstance(step, str) else f"LANGKAH {step}", fill=COL["SKY"], font=F(17, True))
    y = 56
    for line in wrap(d, title, F(30, True), PANEL - 64):
        d.text((px, y), line, fill=NAVY, font=F(30, True))
        y += 38
    for line in wrap(d, subtitle, F(17), PANEL - 64):
        d.text((px, y + 4), line, fill=MUTED, font=F(17))
        y += 24
    y += 22
    for i, (_, _, _, _, c, head, text) in enumerate(marks):
        d.ellipse([px, y, px + 34, y + 34], fill=COL[c])
        d.text((px + 17, y + 17), str(i + 1), fill="white", font=F(18, True), anchor="mm")
        d.text((px + 48, y + 2), head, fill=NAVY, font=F(18, True))
        yy = y + 28
        for line in wrap(d, text, F(16), PANEL - 112):
            d.text((px + 48, yy), line, fill=INK, font=F(16))
            yy += 22
        y = yy + 14
    # concept box at the bottom
    lines = wrap(d, concept, F(16), PANEL - 104)
    bh = 52 + 22 * len(lines)
    by = max(y + 6, H - bh - 28)
    d.rounded_rectangle([px, by, W + PANEL - 32, by + bh], 14, fill=NAVY)
    d.text((px + 20, by + 16), "KONSEP AGENTIC", fill=(125, 211, 252), font=F(15, True))
    for k, line in enumerate(lines):
        d.text((px + 20, by + 42 + 22 * k), line, fill=(228, 235, 245), font=F(16))
    if by + bh > H:
        raise SystemExit(f"{name}: panel text too long")
    OUT.mkdir(exist_ok=True)
    canvas.save(OUT / name)
    print("wrote", name)


def main():
    make("01-dashboard-control-center.png", "walk-01-control.png", 1, "Pusat kendali ekosistem",
         "Halaman pertama: Control Center. Status ekosistem, alarm, dan keempat enterprise terlihat dari satu tempat.",
         [(1362, 8, 188, 32, "HUM", "Lonceng notifikasi dan peran", "Lonceng di kanan atas menghitung notifikasi yang belum dibaca. Di sebelahnya peran aktif (Global Administrator) yang menentukan hak menyetujui dispatch."),
          (343, 158, 1128, 122, "GLB", "Ringkasan dan pita KPI", "Satu kalimat status (2 plant kritis, PP C habis dalam 1,2 hari, 3 dispatch menunggu persetujuan), lalu lima angka: To sign, Plants at risk, Vessels delayed, Open alarms, Enterprises online."),
          (343, 306, 1128, 80, "SKY", "Dua kanal informasi", "Kanal 1: alarm yang didorong ke kantor pusat. Kanal 2: pertanyaan bebas di Ask the agents, dijawab Claude dengan memanggil agent."),
          (343, 440, 1128, 280, "RED", "Alarm yang sudah berisi jawaban", "Alarm Day 1 13:00: silo PCC PP C 20%, habis dalam 1,17 hari. Agent sudah merekomendasikan Ship H (4.900 t) dan menampilkan kapal tersedia beserta jarak, kapasitas, risiko rusak, dan gelombang."),
          (343, 780, 1128, 160, "MFG", "Empat enterprise dan tombol Run", "Manufacturing, Shipping, Distribution, dan Supplier masing-masing memiliki API, basis data, dan agent sendiri. Di bawahnya skenario dapat dipilih lalu dijalankan secara manual.")],
         "Lingkungan (environment) dan para agent berada pada satu layar. Agent mengamati kondisi ini, bertindak melalui API enterprise masing-masing, lalu melapor ke manusia.")

    make("02-event-dan-agent-paralel.png", "walk-02-docket.png", 2, "Event memicu enam agent sekaligus",
         "Docket R-DC1CFD: enam agent dari tiga enterprise bekerja paralel selama 6,1 detik dari total 14,83 detik.",
         [(355, 93, 268, 290, "GLB", "Box 1: Event", "IIoT silo sensor: PCC PP C 20% (aturan di bawah 25%). Orchestrator menugaskan 6 agent."),
          (634, 93, 268, 140, "MFG", "Box 2: Stock Monitoring", "PCC PP C habis dalam 1,17 hari, PCC PP B dalam 2,12 hari."),
          (913, 93, 268, 140, "MFG", "Box 3: ML Forecasting", "Forecast P50 14 hari untuk 14 series; WAPE LightGBM 0,0738 lebih baik daripada TFT 0,0937."),
          (1192, 93, 268, 140, "SHP", "Box 4: Fleet Tracking", "12 dari 19 kapal tersedia; risiko rusak tinggi pada Ship B, Ship C, dan Ship F."),
          (634, 245, 268, 140, "SHP", "Box 5: Voyage Weather", "Prakiraan Open-Meteo live untuk 9 rute selama 72 jam; seluruh rute tenang."),
          (913, 245, 268, 140, "MFG", "Box 6: Demand & Priority", "PP C peringkat 1 dengan skor 4,6, disusul PP B 3,75 dan PP F 3,25."),
          (1192, 245, 268, 140, "SUP", "Box 7: Procurement", "Agent ekstensi pemasok: tidak ada dampak pada kapasitas produksi.")],
         "Pola orchestrator-worker: satu orchestrator membagi tugas, enam worker bekerja bersamaan di dalam API enterprise masing-masing, dan setiap hasil ditandatangani agent pemiliknya.")

    make("03-rencana-penjelasan-persetujuan.png", "walk-02b-plan.png", 3, "Rencana, penjelasan, dan tanda tangan manusia",
         "Hasil Box 2 sampai 7 digabung menjadi rencana, dijelaskan, lalu menunggu keputusan manusia.",
         [(343, 28, 1128, 205, "GLB", "Box 8: Dispatch plan", "PP C mendapat Ship H (4.900 t, ETA 1,4 hari, slack -8 jam). Tidak ada kapal yang tiba sebelum stok habis, sehingga planner memilih yang tercepat. PP B mendapat Ship G (SAW 0,8761), PP F mendapat Ship Q (SAW 0,7727)."),
          (343, 240, 370, 158, "GLB", "Box 9: Narrator remarks", "Claude Haiku menuliskan rencana dalam kalimat; angka dijaga agar sama dengan Box 8. Ship H diberi label Late."),
          (725, 240, 746, 335, "HUM", "Box 10: Approval", "3 dari 3 keputusan menunggu. Untuk PP C disertakan mitigasi: transfer 148 t PCC dari PP E, penjatahan distributor, dan percepatan loading. Approve atau Reject (alasan wajib)."),
          (343, 640, 1128, 310, "SHP", "Peta supply chain", "Setiap plant menampilkan sisa hari stok dengan warna aman, waspada, atau kritis. Ikon kapal bergerak di laut; garis biru putus-putus menandai kapal bermuatan menuju plant.")],
         "Code decides, AI explains, people act: kode menghitung rencana, AI menjelaskan, dan manusia memegang keputusan akhir (human-in-the-loop).")

    make("04-registry-dan-pesan-antar-agent.png", "walk-03-messages.png", 4, "Siapa bekerja dan apa yang mereka katakan",
         "Bagian bawah Control Center merekam status setiap agent dan setiap pesan antar-agent.",
         [(343, 310, 626, 480, "GLB", "Agent registry", "Sepuluh kartu agent dengan status Completed, Requires human approval (Dispatch Planner), atau Idle, lengkap dengan ringkasan hasil, waktu run terakhir, dan durasi."),
          (993, 310, 478, 465, "SKY", "Cross-enterprise message log", "Setiap pesan tercatat dengan pengirim, penerima, dan jenisnya: request, response, recommendation, notification. Alarm ke manusia juga tercatat di sini."),
          (343, 804, 1128, 28, "HUM", "Decision history", "Riwayat 10 keputusan yang sudah ditandatangani atau digantikan."),
          (343, 866, 1128, 52, "GLB", "Ask the agents", "Kanal kedua: pengguna bertanya dengan kalimat sendiri, lalu Claude memanggil agent sebagai tools dan menjawab dengan angka mereka.")],
         "Komunikasi antar-agent menggunakan format pesan baku, sehingga kerja sama lintas enterprise dapat diaudit.")

    bar, office, mapp, ops, steps, story = (343, 110, 1128, 46), (343, 177, 430, 606), (779, 177, 453, 606), (1239, 177, 232, 606), (343, 793, 560, 68), (910, 793, 561, 68)
    make("05-live-dunia-berjalan.png", "walk-live-1.png", 5, "Dunia berjalan sendiri",
         "Halaman Live Operations setelah Reset story dan Play. Jam simulasi berjalan 1 jam per detik.",
         [(*bar, "GLB", "Jam simulasi", "Day 1 pukul 15.00. Tombol Play berganti menjadi Pause; tersedia juga kecepatan, AI view, dan Reset story."),
          (*office, "GLB", "Kantor agent 3D (AI view)", "Setiap robot adalah satu agent di atas platform enterprise-nya. Saat ini semua agent masih Idle."),
          (*mapp, "SHP", "Dunia nyata", "Silo di setiap plant terkuras sesuai permintaan harian, dan ikon kapal bergerak di perairan Indonesia."),
          (*ops, "GLB", "Operations now", "9 plant, 5 kapal berlayar, 1 kritis: PCC PP C tinggal 2,49 hari."),
          (*story, "SKY", "Story log", "Baris pertama: jam mulai berjalan, plant menjual semen setiap jam.")],
         "Environment terus berubah tanpa campur tangan agent. Agent belum bertindak selama belum ada percept yang melampaui ambang.")

    make("06-live-sensor-memicu-agent.png", "walk-live-2.png", 6, "Sensor membangunkan agent",
         "Day 1 pukul 16.00: silo PCC PP C melampaui ambang. Tidak ada yang menekan tombol.",
         [(*story, "RED", "Percept dari sensor", "IIoT silo sensor: PCC PP C 32%, stok 2,45 hari lebih pendek daripada lead time pengiriman 2,6 hari."),
          (*bar, "RED", "Jam berhenti", "Clock waiting: agent sedang bekerja, dunia menunggu rencana."),
          (*office, "MFG", "Agent mulai bekerja", "Orchestrator mengirim amplop tugas ke robot di setiap platform; Dispatch Planner berstatus Running."),
          (*steps, "GLB", "Langkah 3: Work", "Strip langkah menandai fase saat ini: agent bekerja paralel."),
          (*mapp, "SHP", "Pemicu di peta", "Ikon PP C berwarna merah (kritis).")],
         "Otonomi event-driven: run dimulai oleh perubahan lingkungan, bukan oleh perintah manusia.")

    office2, map2, ops2 = (343, 328, 430, 455), (779, 328, 453, 455), (1239, 328, 232, 455)
    make("07-live-menunggu-persetujuan.png", "walk-live-3.png", 7, "Rencana menunggu tanda tangan",
         "Agent selesai bekerja. Jam tetap berhenti sampai manusia memutuskan.",
         [(343, 167, 1128, 142, "HUM", "Approval box", "Empat rekomendasi: Ship K ke PP C 4.404 t PCC (High), Ship J ke PP F (Medium), Ship L ke PP G dan Ship N ke PP I (Low). Setiap baris memiliki tombol Approve dan Reject."),
          (893, 357, 226, 92, "RED", "Alarm di peta", "Alarm Day 1 16:00: PCC PP C 32%, sisa 2,45 hari. Kapal dan jaraknya sudah disiapkan di Approval box."),
          (*office2, "GLB", "Dispatch Planner menunggu", "Robot Dispatch Planner berstatus Requires human approval; agent lain Completed."),
          (*steps, "HUM", "Langkah 6: Act", "Fase saat ini: A person signs."),
          (*bar, "HUM", "Dunia ikut menunggu", "Clock waiting: kapal dan silo diam sampai keputusan diambil.")],
         "Tingkat otonomi Approve (human-in-the-loop): agent mengusulkan, manusia memutuskan. Dispatch Planner bersifat deliberatif dan utility-based.")

    make("08-live-kapal-berlayar.png", "walk-live-4.png", 8, "Tindakan dijalankan",
         "Setelah keempat rekomendasi disetujui, Shipping memuat kapal dan dunia kembali bergerak.",
         [(*bar, "SHP", "Jam berjalan lagi", "Day 2 pukul 04.00, Clock running: plant menjual semen, silo terkuras, kapal berlayar."),
          (*story, "SHP", "Kapal berangkat", "Day 2 pukul 02.00: Ship J, K, L, dan N selesai memuat (sekitar 12 jam) lalu berlayar; Ship K membawa 4.404 t ke PP C."),
          (*mapp, "SHP", "Kapal di peta", "Ikon kapal bergerak dari load port; garis biru putus-putus menandai kapal bermuatan menuju plant."),
          (*ops, "GLB", "Status berubah", "0 kritis: PP C turun menjadi Watch karena kapal bermuatan tiba dalam 1,84 hari."),
          (*steps, "GLB", "Langkah 7: World", "Fase saat ini: kapal berlayar dan silo akan terisi.")],
         "Act: keputusan berubah menjadi tindakan nyata melalui API Shipping dan Manufacturer.")

    office3, map3 = (343, 240, 430, 543), (779, 240, 453, 543)
    make("09-live-badai-replanning.png", "walk-live-5.png", 9, "Badai memicu perencanaan ulang",
         "Day 2 pukul 21.00: layanan cuaca laut melaporkan gelombang 3,4 m di rute PP F.",
         [(*story, "RED", "Event baru", "Badai di rute PP F; Ship J yang sedang menuju PP F mengurangi kecepatan dan terlambat sekitar 14 jam."),
          (*map3, "RED", "Rute badai", "Rute ke PP F ditandai merah karena gelombang di atas 2,5 m."),
          (343, 167, 1128, 58, "HUM", "Rencana baru menunggu", "Run ulang mengusulkan Ship I ke PP H dengan 1.008 t OPC; tidak ada kapal baru yang dikirim melalui rute badai."),
          (1336, 52, 252, 74, "HUM", "Alarm push", "Alarm muncul di pojok kanan atas dan angka di lonceng bertambah, tanpa perlu membuka halaman lain."),
          (*bar, "RED", "Jam berhenti lagi", "Clock waiting: agent bekerja ulang tanpa perintah manusia.")],
         "Adaptive replanning dan feedback loop: rencana tidak dianggap final, melainkan dievaluasi ulang ketika lingkungan berubah.")

    make("10-live-kapal-tiba-silo-terisi.png", "walk-live-6.png", 10, "Kapal tiba, silo terisi",
         "Day 3 pukul 11.00: Ship K sudah membongkar muatan di PP C.",
         [(*story, "SHP", "Dampak fisik", "Day 3 pukul 05.00: Ship K sandar di PP C dan membongkar 4.404 t PCC. Pada jam yang sama sensor membaca silo 17%, sehingga agent menambah Ship O (1.062 t)."),
          (*ops, "SHP", "PCC PP C aman kembali", "PCC PP C keluar dari daftar kritis; yang tersisa untuk PP C hanya OPC berstatus Watch."),
          (*mapp, "SHP", "Peta diperbarui", "Ikon PP C tidak lagi merah (kritis), melainkan oranye (Watch)."),
          (*bar, "GLB", "Siklus berlanjut", "Clock running: sensor membaca kondisi baru setiap jam."),
          (*office, "GLB", "Agent kembali memantau", "Agent siap bekerja lagi apabila ada silo lain yang melampaui ambang.")],
         "Loop perceive, reason, act tertutup: tindakan yang disetujui mengubah lingkungan, dan pembacaan sensor berikutnya mencerminkan perubahan itu.")

    make("11-audit-trail-governance.png", "data-governance-audit-trail.png", 11, "Semua tercatat dan dapat diaudit",
         "Halaman Governance & Security, tab Audit trail, setelah cerita Live Operations dijalankan.",
         [(349, 342, 1118, 28, "RED", "Run otonom", "Orchestrator mencatat run yang dipicu sensor: PCC PP C 17% (aturan di bawah 25%), sisa 0,91 hari."),
          (349, 490, 1118, 28, "HUM", "Persetujuan manusia", "Global Administrator menyetujui D-9723F2: Ship I ke PP H dengan 1.008 t OPC; waktu dan pelaku tercatat."),
          (349, 550, 1118, 28, "RED", "Run karena badai", "Event cuaca di rute PP F (gelombang 3,4 m) juga memicu run otonom."),
          (349, 688, 1127, 160, "GLB", "Agent activity history", "Setiap run memiliki nomor, judul, status, waktu mulai dan selesai, serta durasi (7,2 sampai 10,8 detik).")],
         "Trust dan akuntabilitas: log bersifat append-only, sehingga setiap tindakan agent dan setiap keputusan manusia dapat ditelusuri kembali.")


def menus():
    make("12-simulation-center-skenario.png", "walk-sim-1.png", "MENU · SIMULATION CENTER", "Menguji enam skenario kejadian",
         "Simulation Center digunakan untuk mencoba kejadian tertentu secara sengaja, lalu melihat cara para agent menanggapinya.",
         [(355, 235, 637, 26, "HUM", "Pilihan skenario", "Enam kejadian siap uji: Normal, Low stock PP C, Demand surge PP F, Vessel delay (replan), Weather, dan Supplier disruption."),
          (355, 275, 560, 32, "HUM", "Deskripsi event", "Weather: gelombang 3,4 m di rute PP F dan 2,3 m di rute PP C."),
          (1025, 270, 434, 32, "GLB", "Run scenario dan Reset ecosystem", "Run mengirim event ke Orchestrator. Reset mengembalikan keempat enterprise ke data awal."),
          (343, 330, 1128, 42, "GLB", "Run yang ditampilkan", "Run 5 Weather selesai; 2 keputusan dispatch menunggu di Approval box."),
          (343, 384, 1128, 356, "SHP", "Box 1 sampai 7", "Fleet Tracking dan Voyage Weather menandai PP F sailing not advised; agent lain bekerja paralel seperti di Control Center."),
          (343, 772, 1128, 178, "GLB", "Box 8: Dispatch plan", "PP B mendapat Ship G (SAW 0,8761), PP F tidak mendapat kapal (none eligible), PP I mendapat Ship Q.")],
         "Pengujian berbasis skenario: event yang sama selalu menghasilkan alur agent yang sama, sehingga perilaku sistem dapat diperiksa dan dibandingkan antar-kejadian.")

    make("13-simulation-center-tujuh-tab.png", "walk-sim-2.png", "MENU · SIMULATION CENTER", "Membaca hasil run secara rinci",
         "Di bawah docket, satu run dapat ditelusuri dari kondisi awal sampai dampaknya pada KPI.",
         [(343, 433, 1128, 232, "HUM", "Box 9 dan 10", "Narrator menjelaskan kedua rekomendasi; Ship Q ke PP I diberi label Late (28 jam sesudah stok habis) beserta mitigasinya. Keduanya menunggu Approve atau Reject."),
          (343, 676, 1128, 28, "GLB", "Timeline eksekusi paralel", "Dapat dibuka untuk melihat kapan setiap agent mulai dan selesai; batangnya saling tumpang tindih."),
          (343, 776, 500, 22, "SKY", "Tujuh tab analisis", "1 Initial condition, 2 Event, 3 Agents, 4 Reasoning, 5 Decision, 6 Dashboard changes, dan 7 KPI impact."),
          (343, 812, 1128, 74, "MFG", "Kondisi awal", "Avg days of cover 7,47, 1 series berisiko stock-out, on-time 74,5%, dan 0 kapal terlambat. Angka ini dibandingkan dengan kondisi sesudah run pada tab 7.")],
         "Explainability: setiap keputusan dapat ditelusuri ke data awal, event, penalaran setiap agent, dan dampaknya, sehingga manusia dapat menilai apakah agent bekerja dengan benar.")

    make("14-kpi-dan-analytics.png", "walk-kpi.png", "MENU · KPI & ANALYTICS", "Mengukur kinerja sistem agentic",
         "Semua indikator dihitung langsung dari API enterprise setiap kali halaman dibuka. Data bersifat sintetis.",
         [(343, 176, 1128, 72, "MFG", "KPI utama", "Forecast error (WAPE) 7,4%, arrival time error 2,85 jam, 2 produk berisiko stock-out, rata-rata days of cover 7,16, on-time delivery 67%, dispatch response 0,2 menit."),
          (343, 314, 1128, 208, "SHP", "Before AI vs after AI", "Dispatch response 240 menjadi 0,2 menit, WAPE 9,4% menjadi 7,4%, produk berisiko 3 menjadi 2, days of cover 4,5 menjadi 7,2 hari. Nilai sebelum AI adalah asumsi ilustratif."),
          (343, 533, 880, 20, "SKY", "Catatan on-time", "On-time lebih rendah sesudah AI karena 78% adalah asumsi, sedangkan 67% diukur pada voyage sintetis yang memuat gangguan cuaca dan mesin."),
          (343, 617, 1128, 72, "GLB", "Agent system health", "Agent success 100%, API success 100%, sync rate 100%, 1 perubahan rencana, dan 3 keputusan yang menunggu persetujuan.")],
         "Evaluasi agent: kinerja diukur dari hasil (akurasi, ketepatan waktu, stok aman) dan dari perilaku sistem (keberhasilan agent, sinkronisasi, persetujuan manusia).")

    make("15-manufacturer-executive.png", "data-manufacturer-executive.png", "MENU · CEMENT MANUFACTURING", "Dashboard pabrik semen",
         "Enterprise 1: PostgreSQL, REST port 8001. Pengguna: Manufacturer Manager, Marketing Planner, Operations Planner.",
         [(348, 165, 592, 24, "MFG", "Sembilan tab sesuai departemen", "Executive, Marketing, Operations, Forecasting, Silo Monitoring, Packing Plants, Stock-out, Agents, dan Decision History. Tab yang terlihat bergantung pada peran (RBAC)."),
          (348, 200, 1128, 32, "RED", "Supply first", "PP C (South Kalimantan) dengan skor prioritas 4,60 dari 5; PCC PP C habis dalam 1,2 hari."),
          (348, 238, 1128, 72, "MFG", "Ringkasan pabrik", "9 packing plant, 22 silo bersensor, usable stock 41.207 t, permintaan 6.666 t, 1 silo di bawah 25%, incoming 21.352 t, load port 45.220 t."),
          (348, 322, 558, 264, "MFG", "Skor prioritas (Demand & Priority Agent)", "Batang terpanjang adalah plant yang paling mendesak untuk dikirim."),
          (918, 322, 558, 264, "MFG", "Days of cover vs stock-out (Stock Monitoring Agent)", "Setiap titik adalah satu series plant dan jenis semen. Pita merah menandai stok yang habis dalam 3 hari: PP C dan PP B.")],
         "Perceive dan reason di dalam enterprise: agent Manufacturer membaca data milik pabrik sendiri dan hanya mengirim hasilnya (skor dan risiko) ke Orchestrator, bukan data mentah.")

    make("16-manufacturer-forecasting.png", "data-manufacturer-forecasting.png", "MENU · CEMENT MANUFACTURING", "Peramalan permintaan 14 hari",
         "Tab Forecasting menampilkan kerja ML Forecasting Agent.",
         [(348, 200, 1128, 70, "MFG", "Champion dan challenger", "LightGBM (champion) WAPE 0,074 dibandingkan TFT (challenger, mode simulasi) 0,094 dan ensemble 0,079. Coverage P10 sampai P90 sebesar 69% (target sekitar 80%)."),
          (348, 315, 1128, 48, "MFG", "Pilih series", "Setiap kombinasi plant dan jenis semen memiliki forecast sendiri; di sini PP C OPC."),
          (348, 376, 1128, 272, "SKY", "Forecast dengan rentang ketidakpastian", "Garis tengah adalah P50 (median), pita biru muda adalah rentang P10 sampai P90. Penurunan tajam menandai pola akhir pekan yang dipelajari dari riwayat penjualan.")],
         "Learning agent: model belajar dari data historis, dan metrik backtest (WAPE) berperan sebagai critic yang menentukan model mana yang dipercaya.")

    make("17-manufacturer-agents.png", "data-manufacturer-agents.png", "MENU · CEMENT MANUFACTURING", "Agent yang tinggal di dalam enterprise",
         "Tab Agents memperlihatkan bahwa ketiga agent Manufacturer berjalan di dalam API Manufacturer sendiri.",
         [(348, 200, 1128, 108, "MFG", "Tiga agent Manufacturer", "Stock Monitoring, ML Forecasting, dan Demand & Priority, lengkap dengan status Completed, ringkasan hasil terakhir, waktu run, dan durasi."),
          (348, 344, 1128, 30, "HUM", "Menjalankan agent secara langsung", "Setiap agent dapat dijalankan dari halaman ini tanpa melalui Orchestrator, berguna untuk memeriksa satu agent secara terpisah."),
          (348, 408, 1128, 340, "SKY", "Agent execution log", "Pesan A2A yang melibatkan enterprise ini: request dari Orchestrator atau Ask the agents, lalu response berisi hasilnya (misalnya Top plant: PP C score 4.6).")],
         "Otonomi data dan komunikasi A2A: agent tinggal bersama data enterprise-nya, dan Orchestrator hanya berkomunikasi melalui pesan request dan response yang tercatat.")

    make("18-shipping-live-tracking.png", "data-shipping-live-vessel-tracking.png", "MENU · SHIPPING & LOGISTICS", "Melacak 19 kapal",
         "Enterprise 2: anak perusahaan pelayaran, MongoDB, REST port 8002. Hanya posisi, status, ETA, dan riwayat voyage yang dibagikan.",
         [(343, 182, 770, 24, "SHP", "Sembilan tab armada", "Fleet Overview, Live Vessel Tracking, Vessel Availability, Voyage History, ETA Prediction, Ship Ranking, Shipping Assignment, Maintenance Status, dan Agents."),
          (343, 218, 1128, 50, "SHP", "Jejak GPS", "Pilih satu kapal untuk menyorot jejak GPS 24 jam terakhir."),
          (343, 280, 1128, 448, "SHP", "Peta posisi kapal", "Ikon kapal di perairan Indonesia, load port, dan packing plant dengan sisa hari stok. Garis putus-putus menandai kapal bermuatan menuju plant."),
          (343, 795, 1128, 155, "SHP", "Vessel readings", "Status setiap kapal dari aturan geofence (proposal) dan dari klaster DBSCAN, berdampingan, ditambah kecepatan, gelombang, angin, dan flag risiko rusak di atas 30%.")],
         "Perceive dari sensor GPS: agent mengubah titik koordinat mentah menjadi status kapal yang bermakna bagi perencanaan dispatch.")

    make("19-shipping-eta-prediction.png", "data-shipping-eta-prediction.png", "MENU · SHIPPING & LOGISTICS", "Memprediksi waktu tiba kapal",
         "Tab ETA Prediction menampilkan model Random Forest milik Fleet Tracking Agent.",
         [(348, 218, 1128, 72, "SHP", "Kualitas model", "MAE 2,85 jam pada 20% data hold-out, Random Forest 200 pohon, dilatih dari 225 dari 282 voyage. Weibull shape 1,751 (lebih dari 1 berarti risiko rusak naik seiring keausan)."),
          (348, 302, 558, 264, "SKY", "ETA dengan rentang", "Setiap batang adalah perkiraan jam tiba kapal yang sedang berlayar; garis hitam adalah rentang dari sebaran antar-pohon. Rentang lebar berarti prediksi kurang pasti."),
          (918, 302, 558, 264, "SHP", "Fitur paling berpengaruh", "Plant tujuan (56%) dan jarak (40%) paling menentukan ETA, disusul kecepatan rata-rata (3%).")],
         "Agen rasional yang jujur tentang ketidakpastian: prediksi selalu disertai rentang, sehingga Dispatch Planner dan manusia mengetahui seberapa yakin agent.")

    make("20-shipping-ship-ranking.png", "data-shipping-ship-ranking.png", "MENU · SHIPPING & LOGISTICS", "Ranking kapal dengan SAW",
         "Tab Ship Ranking membuka perhitungan Dispatch Planner untuk setiap plant yang membutuhkan kiriman.",
         [(348, 240, 1128, 166, "SHP", "PP C membutuhkan PCC", "Rekomendasi Ship H (0,802). Ship F memiliki skor lebih tinggi (0,904), tetapi tidak ada kapal yang tiba sebelum stok habis, sehingga planner memilih kapal tercepat."),
          (348, 440, 1128, 166, "SHP", "PP B membutuhkan PCC", "Ship G terpilih dengan skor SAW tertinggi 0,876."),
          (348, 640, 1128, 166, "SHP", "PP F membutuhkan PCC", "Ship Q terpilih (0,773). Kolom terakhir adalah risiko rusak 14 hari dari model Weibull."),
          (348, 818, 670, 18, "GLB", "Cara membaca skor", "Bobot SAW: arrival 0,35, capacity 0,20, proven calls 0,20, data quality 0,15, wave 0,10. Skor tertinggi direkomendasikan.")],
         "Utility-based agent: pilihan kapal adalah alternatif dengan nilai utilitas tertinggi, dan seluruh perhitungannya terbuka untuk diperiksa manusia.")

    make("21-distribution.png", "data-distribution-regional-demand.png", "MENU · DISTRIBUTION", "Permintaan di tingkat wilayah",
         "Enterprise 3 (ekstensi prototipe): SQLite, REST port 8003, satuan sak 50 kg.",
         [(348, 48, 1128, 110, "DST", "Identitas enterprise", "Distribution adalah ekstensi di luar proposal awal. Teknologinya sengaja berbeda (SQLite, satuan sak, 20 sak = 1 t) untuk menunjukkan heterogenitas."),
          (348, 182, 612, 24, "DST", "Tujuh tab distribusi", "Regional Inventory, Distributor Orders, Regional Demand, Order Fulfillment, Distribution Performance, Stock Alerts, dan Agents."),
          (348, 218, 1128, 320, "DST", "Permintaan mingguan per wilayah", "Heatmap dalam ribu sak: semakin gelap, semakin tinggi permintaan. Wilayah diurutkan dari rata-rata permintaan terbesar. Orchestrator menormalkan satuannya menjadi ton.")],
         "Interoperabilitas semantik: data dengan satuan dan format berbeda tetap dapat digabung karena Orchestrator menormalkannya.")

    make("22-supplier-procurement.png", "data-supplier-procurement-risk.png", "MENU · SUPPLIER & PROCUREMENT", "Risiko pasokan bahan baku",
         "Enterprise 4 (ekstensi prototipe): PostgreSQL dari ekspor CSV ERP, REST port 8004.",
         [(348, 182, 665, 24, "SUP", "Tujuh tab pengadaan", "Supplier Overview, Raw Material Inventory, Procurement Orders, Supplier Performance, Supply Availability, Procurement Risk, dan Agents."),
          (348, 218, 1128, 32, "SUP", "Kesimpulan risiko", "Saat ini semua material berisiko rendah. Pada skenario Supplier disruption, ketersediaan clinker turun ke 30% dan Orchestrator membatasi kapasitas produksi, sehingga kuantitas dispatch ikut menyesuaikan."),
          (348, 256, 1128, 208, "SUP", "Risiko per material", "Procurement Agent menghitung coverage, days of supply, dan on-hand days untuk clinker, gypsum, limestone, fly ash, batu bara, dan kantong kertas. Clinker dan gypsum ditandai kritis bagi produksi."),
          (348, 474, 1128, 20, "SKY", "Cara membaca coverage", "Coverage adalah kapasitas pemasok dibagi kebutuhan harian (maksimal 100%); 90+ days berarti pasokan masuk sudah menutup kebutuhan sehingga stok tidak turun.")],
         "Koordinasi lintas enterprise: masalah di hulu (pemasok) memengaruhi keputusan di hilir (dispatch kapal) melalui Orchestrator.")

    make("23-architecture.png", "walk-arch.png", "MENU · ARCHITECTURE", "Arsitektur berlapis",
         "Layer view: sepuluh agent tersebar di satu orchestrator dan empat API enterprise.",
         [(343, 212, 1128, 120, "GLB", "People dan Dashboard :3000", "Semua peran menggunakan satu dashboard Streamlit."),
          (583, 336, 712, 42, "HUM", "Dua kanal", "1 Alarm (push) dari agent ke manusia, 2 Ask the agents (chat) dari manusia ke agent."),
          (355, 388, 1095, 105, "GLB", "Global Orchestrator :8000", "Orchestrator, Dispatch Planner, Narrator (Claude Haiku), dan persetujuan manusia."),
          (790, 500, 230, 30, "SKY", "A2A over HTTP + API key", "Orchestrator memanggil agent di setiap enterprise melalui HTTP dengan kunci API."),
          (353, 546, 1108, 180, "MFG", "Empat enterprise", "Manufacturer :8001 (PostgreSQL), Shipping :8002 (MongoDB, Open-Meteo), Distribution :8003 (SQLite), Supplier :8004 (PostgreSQL), masing-masing dengan agent sendiri."),
          (353, 733, 1108, 110, "SHP", "Real world", "Sensor silo, GPS kapal, dan gelombang laut adalah sumber percept para agent.")],
         "Multi-Agent System lintas organisasi: setiap enterprise E_i = (U, M, D, A, P, G) adalah lingkungan mandiri dengan data, agent, dan aturannya sendiri, dan hanya terhubung melalui protokol yang disepakati.")

    make("24-governance-rbac.png", "walk-gov-rbac.png", "MENU · GOVERNANCE & SECURITY", "Siapa boleh melakukan apa (RBAC)",
         "Tab Roles (RBAC) menampilkan tujuh peran pengguna dan hak masing-masing.",
         [(348, 165, 482, 24, "GLB", "Enam tab tata kelola", "Roles (RBAC), Data-sharing policies, Audit trail, API access logs, Authentication test, dan Guardrails."),
          (348, 240, 800, 300, "GLB", "Peran dan halaman", "Setiap peran hanya melihat halaman dan tab yang relevan. Contoh: Marketing Planner hanya melihat Cement Manufacturing dengan lima tab."),
          (1160, 240, 175, 300, "HUM", "Hak menyetujui", "Hanya Global Administrator, Manufacturer Manager, dan Shipping Manager yang dapat menyetujui dispatch dan menjalankan skenario."),
          (1335, 240, 140, 300, "SKY", "API key per peran", "Setiap peran menggunakan kunci berbeda (ditampilkan tersamar)."),
          (348, 600, 720, 125, "HUM", "Approval rules", "Agent hanya merekomendasikan; penolakan wajib disertai alasan, lalu planner menyusun ulang; audit log bersifat append-only.")],
         "Bounded autonomy dan akuntabilitas: wewenang manusia dan agent dibatasi sesuai peran, sehingga keputusan penting hanya diambil oleh pihak yang berhak.")

    make("25-governance-kebijakan-data.png", "walk-gov-policy.png", "MENU · GOVERNANCE & SECURITY", "Kebijakan berbagi data G_i",
         "Tab Data-sharing policies: setiap enterprise menentukan sendiri data apa yang boleh dibaca pihak lain.",
         [(348, 200, 700, 18, "GLB", "Prinsip", "Orchestrator tidak dapat membaca harga dan margin mentah Manufacturer atau data mesin Shipping."),
          (348, 250, 560, 212, "MFG", "Kebijakan Manufacturer", "global-orchestrator memperoleh agents, execute, read:shared, dan simulate, tetapi tidak finance. Portal Shipping dan Distribution hanya read:shared."),
          (918, 250, 560, 182, "SHP", "Kebijakan Shipping", "read:internal hanya untuk global-admin dan shipping-portal; Manufacturer hanya read:shared."),
          (348, 494, 1128, 182, "GLB", "Distribution dan Supplier", "Masing-masing memiliki daftar caller dan scope sendiri. Permintaan di luar scope ditolak dengan HTTP 403, dan kunci yang tidak valid ditolak dengan 401.")],
         "Kepercayaan antar-organisasi: kerja sama agent tidak membutuhkan berbagi seluruh data, cukup scope minimal yang ditegakkan oleh kode di setiap API.")


if __name__ == "__main__":
    main()
    menus()
