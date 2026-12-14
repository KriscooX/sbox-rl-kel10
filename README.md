# S-Box 8x8 Baru dengan Reinforcement Learning

Tugas kelompok 10: membangkitkan S-box 8x8 dengan Deep Q-Network (DQN), mengujinya, lalu mencobanya pada AES-128 dalam aplikasi Streamlit.

## Alur

1. DQN dilatih di Google Colab.
2. Bobot diekspor ke `models/dqn.npz`.
3. Aplikasi membangkitkan S-box dengan NumPy.

## Fitur

| Halaman | Isi |
|---|---|
| Generator | Membangkitkan S-box dari seed, lalu mengunduh S-box dan inversnya (CSV) |
| Pengujian S-box | NL, SAC, BIC-NL, BIC-SAC, LAP, DAP dibandingkan dengan S-box AES, serta heatmap DDT dan LAT |
| Uji AES | Enkripsi dan dekripsi teks serta gambar, dengan entropi, korelasi, dan histogram |
| Eksperimen | Perbandingan metode dan riwayat training DQN |

## Cara Kerja RL

Setiap aksi menukar dua output S-box yang dipilih dari sejumlah kandidat, sehingga S-box selalu bijektif. Reward berasal dari penurunan fungsi biaya berbasis spektrum Walsh, dengan tambahan bila nonlinearity (NL) terbaik naik. Kode environment, pencarian acak, dan simulated annealing ada di `src/rl_core.py`.

## Menjalankan

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Batasan

Proyek ini untuk tugas kuliah. Tidak ada klaim bahwa S-box ini lebih aman daripada AES, dan AES dengan S-box baru bukan AES standar. Jangan dipakai untuk data nyata.
