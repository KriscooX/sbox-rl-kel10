import io, os
import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image
from core import AES128, aes_sbox, uji, enkripsi_citra, entropi, npcr_uaci, chi_square

UKURAN = (256, 256)
st.set_page_config(page_title="S-box RL + AES", layout="wide")
st.title("S-box Reinforcement Learning + AES-128 CBC")
st.caption("Untuk penelitian. Bukan AES standar, jangan dipakai mengamankan data asli.")


def baca_sbox(sumber):
    s = np.loadtxt(sumber, delimiter=",", dtype=int).ravel()
    if sorted(s.tolist()) != list(range(256)):
        raise ValueError("S-box harus permutasi 0-255")
    return s


unggah = st.sidebar.file_uploader("Ganti S-box (CSV, opsional)", type="csv")
try:
    sbox = baca_sbox(unggah or os.path.join(os.path.dirname(__file__), "sbox_rl.csv"))
except ValueError as e:
    st.error(f"S-box tidak valid: {e}")
    st.stop()


@st.cache_data
def metrik(s):
    return uji(s), uji(aes_sbox())


def png(a):
    buf = io.BytesIO()
    Image.fromarray(a).save(buf, format="PNG")
    return buf.getvalue()


def histogram(a):
    return pd.DataFrame({k: np.bincount(a[..., i].ravel(), minlength=256) for i, k in enumerate("RGB")})


tab1, tab2, tab3 = st.tabs(["S-box & Pengujian", "Enkripsi & Analisis", "Dekripsi"])

with tab1:
    inv = np.argsort(sbox)
    for judul, s in [("S-box", sbox), ("Inverse S-box", inv)]:
        st.subheader(judul)
        st.dataframe(pd.DataFrame([[f"{v:02X}" for v in s[r:r+16]] for r in range(0, 256, 16)],
                                  index=[f"{r:X}0" for r in range(16)],
                                  columns=[f"0{c:X}" for c in range(16)]))
    st.subheader("Perbandingan dengan AES")
    a, b = metrik(sbox)
    st.table(pd.DataFrame({"S-box RL": [f"{a[k]:.6g}" for k in a],
                           "AES": [f"{b[k]:.6g}" for k in a]}, index=list(a)))

with tab2:
    file = st.file_uploader("Unggah citra (diubah ke 256x256)", type=["png", "jpg", "jpeg"])
    if file and st.button("Enkripsi & analisis"):
        with st.spinner("Memproses..."):
            asli = np.array(Image.open(file).convert("RGB").resize(UKURAN))
            key = os.urandom(16)
            cipher = AES128(key, sbox)
            ct = cipher.encrypt_cbc(asli.tobytes())
            enk = np.frombuffer(ct[16:16 + asli.size], np.uint8).reshape(asli.shape)
            dek = np.frombuffer(cipher.decrypt_cbc(ct), np.uint8).reshape(asli.shape)
            statistik = [{"Kanal": k,
                          "Entropi asli": entropi(asli[..., i]), "Entropi enkripsi": entropi(enk[..., i]),
                          "Chi2 asli": chi_square(asli[..., i]), "Chi2 enkripsi": chi_square(enk[..., i])}
                         for i, k in enumerate("RGB")]
            difusi = []
            t, l = asli.shape[:2]
            for nama, (y, x) in {"Pertama": (0, 0), "Tengah": (t//2, l//2), "Terakhir": (t-1, l-1)}.items():
                ubah = asli.copy()
                ubah[y, x, 0] ^= 1
                n, u = npcr_uaci(enk, enkripsi_citra(cipher, ubah, ct[:16]))
                difusi.append({"Piksel diubah": nama, "NPCR (%)": n, "UACI (%)": u})
            st.session_state.hasil = dict(asli=asli, enk=enk, dek=dek, ct=ct, key=key.hex(),
                                          statistik=statistik, difusi=difusi)

    h = st.session_state.get("hasil")
    if h:
        kolom = st.columns(3)
        for col, (judul, k) in zip(kolom, [("Asli", "asli"), ("Terenkripsi", "enk"), ("Dekripsi", "dek")]):
            col.image(h[k], caption=judul)
            col.bar_chart(histogram(h[k]), color=["#ff0000", "#00aa00", "#0000ff"], stack=False)
        st.write("Dekripsi sama persis:", bool(np.array_equal(h["asli"], h["dek"])))
        st.subheader("Entropi (target mendekati 8) dan chi-square (seragam jika < 293,25)")
        st.dataframe(pd.DataFrame(h["statistik"]), hide_index=True)
        st.subheader("NPCR (ideal 99,6%) dan UACI (ideal 33,46%)")
        st.dataframe(pd.DataFrame(h["difusi"]), hide_index=True)
        st.info("Pada mode CBC, perubahan hanya merambat ke blok yang diubah dan sesudahnya.")
        st.write("Simpan kunci ini untuk dekripsi:")
        st.code(h["key"])
        st.download_button("Unduh ciphertext (.bin)", h["ct"], "citra_terenkripsi.bin")
        st.download_button("Unduh citra terenkripsi (.png)", png(h["enk"]), "citra_terenkripsi.png")

with tab3:
    st.write("Gunakan S-box yang sama dengan saat enkripsi.")
    fbin = st.file_uploader("File ciphertext (.bin)", type="bin")
    kunci = st.text_input("Kunci (32 karakter heksadesimal)")
    if fbin and kunci and st.button("Dekripsi"):
        try:
            data = AES128(bytes.fromhex(kunci.strip()), sbox).decrypt_cbc(fbin.getvalue())
            hasil = np.frombuffer(data, np.uint8).reshape(UKURAN[1], UKURAN[0], 3)
            st.image(hasil, caption="Hasil dekripsi")
            st.download_button("Unduh hasil (.png)", png(hasil), "citra_dekripsi.png")
        except (ValueError, AssertionError) as e:
            st.error(f"Dekripsi gagal: {e}")
