# Curve Strike — Free-Kick Physics 2D

Tugas Besar Komputasi Numerik (Praktikum) — `25TI3101`  
D-4 Teknik Informatika, Jurusan Teknik Komputer & Informatika, Politeknik Negeri Bandung (Kelas `3A`)

Game simulasi tendangan bebas sepak bola 2D (`x–y`) dengan gravitasi, hambatan udara kuadratik, dan gaya Magnus (*topspin/backspin*). Seluruh modul numerik dipisahkan di `solvers/` (tanpa ketergantungan Pygame) agar dapat diuji unit secara langsung dengan `pytest`.

## Anggota & Pembagian Kerja

| Anggota | NIM | Modul & Peran | Branch Disarankan |
| :--- | :---: | :--- | :--- |
| Dimas Artha Harfianto | 241524009 | **Modul 3 & 7** — Physics Core (`solvers/modul3_nirlanjar.py`, `solvers/modul7_pdb.py`) | `feat/physics-core` |
| Cipta Haidar | 241524005 | **Modul 6 & 8** — Telemetry, Preview & Keeper AI (`solvers/modul6_turunan.py`, `solvers/modul8_regresi.py`) | `feat/keeper-telemetry` |
| Muhammad Arrafi Reva Razqana Arassy | 241524017 | **Modul 9 & 10** — Pre-Kick Analytics & AI Coach (`solvers/modul9_montecarlo.py`, `solvers/modul10_optimasi.py`) | `feat/xg-coach` |

## Enam Modul Numerik yang Digunakan

1. **Modul 3 — Solusi Persamaan Nirlanjar:** Bisection, Secant, dan Newton–Raphson untuk deteksi tumbukan tepat (*zero-crossing*) pagar betis, garis gawang, dan tanah.
2. **Modul 6 — Turunan Numerik:** Beda maju, beda mundur, dan beda pusat untuk laju bola (km/jam), sudut datang, dan syarat tepisan kiper.
3. **Modul 7 — Solusi PDB:** Euler eksplisit dan Runge–Kutta orde 4 (RK4) untuk lintasan bola 2D dengan *drag* kuadratik dan gaya Magnus.
4. **Modul 8 — Interpolasi & Regresi:** Interpolasi Lagrange (titik jangkar eksak pratinjau) serta regresi linear dan kuadrat terkecil orde 2 (AI kiper pada data sensor berderau).
5. **Modul 9 — Metode Monte Carlo:** Simulasi stokastik ter-vektorisasi NumPy `(N, 4)` untuk estimasi peluang gol (`xG%`), galat baku (`SE`), dan *heatmap* gawang.
6. **Modul 10 — Optimasi:** Gradient Descent, Newton (dengan cek definit positif Sylvester & *fallback* GD), dan Simulated Annealing untuk fitur **AI Coach**.

## Struktur Folder

```text
curve-strike/
├── config.py             # Konstanta fisika, geometri lapangan, dan parameter eksperimen
├── main.py               # Entry point aplikasi Pygame
├── requirements.txt      # Dependensi Python
├── solvers/              # Fungsi numerik murni (tanpa Pygame)
│   ├── contracts.py      # Dataclass kontrak bersama (State, KickResult, dll.)
│   ├── modul3_nirlanjar.py
│   ├── modul6_turunan.py
│   ├── modul7_pdb.py
│   ├── modul8_regresi.py
│   ├── modul9_montecarlo.py
│   └── modul10_optimasi.py
├── engine/               # Logika game, simulasi 6 modul, renderer prosedural, UI, & audio
├── assets/               # Aset font (.ttf open-source) dan efek suara (.wav)
│   ├── fonts/            # Roboto & DejaVu Sans Mono (konsisten lintas OS)
│   └── sounds/           # 11 efek suara stadion & UI (kick, whistle, goal, crossbar, dll.)
├── experiments/          # Skrip reproduksi percobaan A vs B, hasil tabel, & bukti screenshot
│   └── run_experiments.py
└── tests/                # Unit test & uji integrasi pytest per modul
```

## Menyiapkan Lingkungan & Menjalankan

Gunakan Python `3.10` atau `3.11+`:

```bash
# 1. Buat & aktifkan virtual environment
python3 -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\Activate.ps1     # Windows PowerShell

# 2. Pasang dependensi
python -m pip install -r requirements.txt

# 3. Jalankan uji unit
python -m pytest -q

# 4. Jalankan game
python3 main.py

# 5. Reproduksi seluruh eksperimen A vs B (6 modul) + simpan tabel & 10 screenshot bukti
python3 experiments/run_experiments.py --screenshots
```

## Kontrol Singkat di Dalam Game

- **Panah Kiri/Kanan:** ubah daya awal `v0` (`±0,5 m/s`) · **Panah Atas/Bawah:** ubah sudut `θ` (`±0,5°`) · **`Q` / `E`:** ubah putaran `spin` (`±1 rad/s`)
- **`Spasi` / `Enter`:** tendang bola memakai solver aktif · **`X`:** hitung ulang `xG%` (Modul 9) · **`C` / `A`:** jalankan AI Coach (Modul 10) / salin saran ke slider
- **`G`:** tampil/sembunyikan *ghost* Euler & RK4 · **`V`:** nyalakan/matikan efek suara (SFX) · **`M`:** pindah Mode Normal (5x) / Mode Bebas (`∞`) · **`S`:** ganti seed (`1 / 7 / 42`)
- **`P`:** simpan tangkapan layar PNG · **`L`:** simpan log metrik ke `logs/experiment_log.json` · **`H`:** layar petunjuk · **`R` / `Esc`:** reset / kembali ke menu

## Cara Mengulang Percobaan A vs B

1. **Otomatis (rekomendasi untuk verifikasi tabel laporan):** jalankan `python3 experiments/run_experiments.py --screenshots`. Hasil tabel tersimpan di `experiments/results/experiment_tables.md` & `experiment_summary.json`, sedangkan 10 tangkapan layar `1280×720` tersimpan di `experiments/screenshots/`.
2. **Interaktif di dalam game:** pilih **`[2] Mode Eksperimen A vs B`** di Menu Awal, gunakan 3 tombol Preset (`Euler vs RK4`, `Kiper AI`, `Kena Pagar`), lalu ubah satu toggle metode pada satu waktu di sidebar kanan (mis. `Euler` vs `RK4`, `Linear` vs `Orde 2`, `N = 100` vs `1000`, `GD` vs `SA`).

## Alur Kerja Git Kelompok

1. Kerjakan fitur di *branch* masing-masing (`feat/physics-core`, `feat/keeper-telemetry`, `feat/xg-coach`).
2. Sebelum membuat Pull Request ke `main`, pastikan `python -m pytest -q` lulus.
3. Simpan pesan commit yang jelas (mencantumkan modul/fitur) agar riwayat kontribusi tiap anggota rapi untuk lampiran laporan akhir (**9 Januari 2027**).
