# Manufacturing Agentic System: aturan kerja

## Desain UI: wajib lewat impeccable, tanpa AI slop
- Setiap perubahan tampilan (halaman Streamlit di `frontend/`, `office3d.html`, `supplymap.html`, CSS di `frontend/ui.py`) dikerjakan dengan skill **impeccable**. Baca `reference/craft-floor.md` sebelum menyunting, lalu jalankan detektor atau `impeccable critique` setelahnya. Jangan menyerahkan hasil sebelum langkah ini selesai.
- Termasuk elemen kecil: menu, sidebar, bilah atas, tombol, popover, legenda peta. Elemen kecil justru paling sering terlihat seperti template AI.
- Tanda AI slop yang dilarang: teks gradien, glassmorphism, emoji sebagai hiasan, palet pelangi, label huruf kapital berspasi, kartu seragam berulang tanpa hierarki, ikon di setiap baris tanpa fungsi, kalimat pengisi, em dash dan en dash.
- Setelah perubahan selesai, periksa sendiri seluruh halaman yang terdampak (tangkapan layar 1500 px, EN dan ID) dan perbaiki semua temuan tanpa menunggu ditunjuk owner.

## Bahasa
- Teks Indonesia mengikuti register profesional (KBBI). "Packing plant" tetap "packing plant". Istilah teknis Inggris (dispatch, slack, ETA, agent) dibiarkan.

## Stack
- Jalankan dengan `.venv/Scripts/python run_all.py` (Streamlit :3000, API :8000 sampai :8004). Backend tidak auto-reload: restart setelah mengubah `backend/`.
- Data bersifat sintetis dan diberi label sintetis. `.env` tidak di-commit, API key tidak dicetak.
