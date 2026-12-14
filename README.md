# S-Box RL + AES-128 CBC

Prototipe tugas kelompok 10: menguji S-box 8x8 hasil Reinforcement Learning dan memakainya pada AES-128 mode CBC untuk enkripsi citra. Dibuat dengan Streamlit.

Repositori ini memuat S-box jadi (`sbox_rl.csv`). Kode pelatihan RL tidak disertakan.

## Fitur

- **S-box & Pengujian:** menampilkan S-box dan inversnya, lalu membandingkan NL, SAC, BIC-NL, BIC-SAC, LAP, dan DAP dengan S-box AES. S-box lain bisa diunggah sebagai CSV.
- **Enkripsi & Analisis:** enkripsi citra (diubah ke 256x256 RGB), histogram, entropi, chi-square, NPCR, dan UACI.
- **Dekripsi:** memulihkan citra dari file `.bin` dan kunci heksadesimal.

## Struktur

| File | Isi |
|---|---|
| `app.py` | Antarmuka Streamlit |
| `core.py` | AES-128 CBC dan fungsi pengujian |
| `sbox_rl.csv` | S-box yang diuji |

## Menjalankan

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Batasan

Untuk tugas kuliah. Ini bukan AES standar, jangan dipakai mengamankan data asli.
