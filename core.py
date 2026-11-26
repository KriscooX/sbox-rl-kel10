# AES-128 mode CBC dengan S-box hasil RL
import os
import numpy as np

def inverse_sbox(sbox):
    inv = [0] * 256
    for x, y in enumerate(sbox):
        inv[y] = x
    return inv

def gmul(a, b):                              # perkalian di GF(2^8)
    r = 0
    while b:
        if b & 1: r ^= a
        a = (a << 1) ^ (0x11B if a & 128 else 0); b >>= 1
    return r

class AES128:
    def __init__(self, key, sbox):
        assert len(key) == 16, "kunci harus 16 byte"
        self.sbox = [int(v) for v in sbox]
        assert sorted(self.sbox) == list(range(256)), "S-box tidak bijektif"
        self.inv = inverse_sbox(self.sbox)
        self.rk = self._expand(key)

    def _expand(self, key):                  # 11 round key, SubWord pakai S-box yang sama
        w = [list(key[i:i+4]) for i in range(0, 16, 4)]
        rcon = 1
        for i in range(4, 44):
            t = w[i-1][:]
            if i % 4 == 0:
                t = [self.sbox[b] for b in t[1:] + t[:1]]
                t[0] ^= rcon
                rcon = gmul(rcon, 2)
            w.append([a ^ b for a, b in zip(w[i-4], t)])
        return [sum(w[i:i+4], []) for i in range(0, 44, 4)]

    # state: 16 byte, urutan per kolom
    @staticmethod
    def _xor(a, b): return [x ^ y for x, y in zip(a, b)]

    @staticmethod
    def _shift(s, d):                        # d = 1 enkripsi, d = -1 dekripsi
        return [s[r + 4 * ((c + d * r) % 4)] for c in range(4) for r in range(4)]

    @staticmethod
    def _mix(s, m):
        out = []
        for c in range(0, 16, 4):
            col = s[c:c+4]
            for r in range(4):
                v = 0
                for k in range(4):
                    v ^= gmul(col[k], m[(k - r) % 4])
                out.append(v)
        return out

    def encrypt_block(self, block):
        s = self._xor(block, self.rk[0])
        for r in range(1, 11):
            s = [self.sbox[b] for b in s]                 # SubBytes
            s = self._shift(s, 1)                         # ShiftRows
            if r < 10: s = self._mix(s, [2, 3, 1, 1])     # MixColumns
            s = self._xor(s, self.rk[r])                  # AddRoundKey
        return bytes(s)

    def decrypt_block(self, block):
        s = self._xor(block, self.rk[10])
        for r in range(9, -1, -1):
            s = self._shift(s, -1)                        # InvShiftRows
            s = [self.inv[b] for b in s]                  # InvSubBytes
            s = self._xor(s, self.rk[r])
            if r > 0: s = self._mix(s, [14, 11, 13, 9])   # InvMixColumns
        return bytes(s)

    def encrypt_cbc(self, plaintext):
        n = 16 - len(plaintext) % 16
        data = plaintext + bytes([n]) * n                 # padding PKCS#7
        prev = os.urandom(16)                             # IV acak tiap enkripsi
        out = prev
        for i in range(0, len(data), 16):
            prev = self.encrypt_block(self._xor(data[i:i+16], prev))
            out += prev
        return out                                        # IV || ciphertext

    def decrypt_cbc(self, data):
        if len(data) < 32 or len(data) % 16:
            raise ValueError("panjang ciphertext tidak valid")
        out = b""
        for i in range(16, len(data), 16):
            out += bytes(self._xor(self.decrypt_block(data[i:i+16]), data[i-16:i]))
        n = out[-1]
        if not 1 <= n <= 16 or out[-n:] != bytes([n]) * n:
            raise ValueError("padding tidak valid (kunci/data salah)")
        return out[:-n]

def aes_sbox():
    def mul(a, b):                       # perkalian di GF(2^8), polinomial 0x11B
        r = 0
        while b:
            if b & 1: r ^= a
            a = (a << 1) ^ (0x11B if a & 128 else 0); b >>= 1
        return r
    rot = lambda v, k: ((v << k) | (v >> (8 - k))) & 255
    inv = [0] + [next(y for y in range(1, 256) if mul(x, y) == 1) for x in range(1, 256)]
    return np.array([v ^ rot(v,1) ^ rot(v,2) ^ rot(v,3) ^ rot(v,4) ^ 0x63 for v in inv])

def uji(S):
    S = np.asarray(S); x = np.arange(256)
    par = np.array([bin(i).count("1") & 1 for i in range(256)])
    H = 1 - 2 * par[x[:, None] & x[None, :]]
    W = H @ H[S, :]                                   # spektrum Walsh W[a,b]
    nl = 128 - np.abs(W[:, 1:]).max(axis=0) // 2      # NL tiap komponen b = 1..255
    bits = (S[:, None] >> np.arange(8)) & 1
    D = [bits ^ bits[x ^ (1 << i)] for i in range(8)]  # perubahan output saat bit input i dibalik
    sac = np.array([d.mean(axis=0) for d in D])        # matriks 8x8
    pairs = [(j, k) for j in range(8) for k in range(j + 1, 8)]
    bic_nl = [nl[((1 << j) | (1 << k)) - 1] for j, k in pairs]
    bic_sac = [np.mean([(d[:, j] ^ d[:, k]).mean() for d in D]) for j, k in pairs]
    lap = np.abs(W[:, 1:]).max() / 512                 # bias linear maksimum
    ddt = max(np.bincount(S ^ S[x ^ a], minlength=256).max() for a in range(1, 256))
    coord = [nl[(1 << j) - 1] for j in range(8)]
    return {"NL min (8 fungsi koordinat)": int(min(coord)),
            "NL rata-rata (8 koordinat)": float(np.mean(coord)),
            "NL min (255 komponen)": int(nl.min()),
            "SAC rata-rata": float(sac.mean()),
            "SAC minimum": float(sac.min()),
            "SAC maksimum": float(sac.max()),
            "BIC-NL minimum": int(min(bic_nl)),
            "BIC-NL rata-rata": float(np.mean(bic_nl)),
            "BIC-SAC rata-rata": float(np.mean(bic_sac)),
            "LAP": float(lap),
            "DAP": float(ddt / 256)}

def enkripsi_citra(cipher, a, iv):
    """CBC dengan IV tertentu (khusus pengujian NPCR/UACI)."""
    data = a.tobytes()
    n = 16 - len(data) % 16
    data += bytes([n]) * n
    prev, out = iv, bytearray()
    for i in range(0, len(data), 16):
        prev = cipher.encrypt_block(cipher._xor(data[i:i+16], prev))
        out += prev
    return np.frombuffer(bytes(out[:a.size]), np.uint8).reshape(a.shape)

def entropi(x):
    p = np.bincount(x.ravel(), minlength=256) / x.size
    p = p[p > 0]
    return float(-(p * np.log2(p)).sum())

def npcr_uaci(c1, c2):
    npcr = (c1 != c2).mean() * 100
    uaci = (np.abs(c1.astype(int) - c2.astype(int)) / 255).mean() * 100
    return npcr, uaci

def chi_square(x):
    h = np.bincount(x.ravel(), minlength=256)
    e = x.size / 256
    return float(((h - e) ** 2 / e).sum())

