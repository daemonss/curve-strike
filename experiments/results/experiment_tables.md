# Ringkasan Hasil Eksperimen A vs B — Curve Strike (6 Modul)

Dihasilkan otomatis oleh `python3 experiments/run_experiments.py`.

## Modul 3 — Persamaan Nirlanjar (`Bisection` vs `Secant` vs `Newton–Raphson`)
- Parameter tetap: `v0 = 26 m/s`, `θ = 20°`, `s = +15 rad/s`, `Δt = 0,05 s`, `ε_t = 1e-6 s`, `ε_f = 1e-4 m`, acuan `RK4 (Δt = 0,001 s) -> t_ref = 0.931688 s`.

| Konfigurasi | Metode | `t*` (s) | Iterasi | Residual \|f(τ*)\| (m) | Galat vs Acuan (s) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| A | Bisection | `0.931689` | 16 | `1.29e-05` | `6.89e-07` |
| B | Secant | `0.931688` | 3 | `5.17e-11` | `1.42e-09` |
| C | Newton–Raphson | `0.931688` | 3 | `0.00e+00` | `1.42e-09` |

## Modul 6 — Turunan Numerik (`Beda Maju` vs `Beda Pusat`)
- Parameter tetap: lintasan RK4 `v0 = 26 m/s`, `θ = 20°`, `s = +15 rad/s`, `Δt = 0,05 s`, evaluasi `t = 0,50 s` (acuan kecepatan RK4 = `76.4986 km/jam`).
- Beda mundur di garis gawang: laju datang = `69.10 km/jam`, sudut datang `α = -11.54°` (melampaui ambang tepisan `67,5 km/jam`).

| Konfigurasi | Skema | Laju (km/jam) | Galat Mutlak vs RK4 (km/jam) |
| :--- | :--- | :---: | :---: |
| A | Beda Maju `O(h)` | `75.8995` | `0.5991` |
| B | Beda Pusat `O(h^2)` | `76.5015` | `0.0029` |

## Modul 7 — Solusi PDB (`Euler` vs `RK4`)
- Parameter tetap: `v0 = 26 m/s`, `θ = 20°`, `s = +15 rad/s`, `Δt = 0,05 s`, acuan `RK4 (Δt = 0,001 s) -> y_goal = 2.0744 m`.

| Konfigurasi | Metode PDB | `y_wall` (m) | `y_goal` (m) | Galat Mutlak `y_goal` (m) | Dampak di Game |
| :--- | :--- | :---: | :---: | :---: | :--- |
| A | Euler Eksplisit | `2.5364` | `2.3577` | `0.2833` | KENA MISTAR |
| B | RK4 Klasik | `2.4070` | `2.0744` | `0.000000` | GOL • TOP BINS |

## Modul 8 — Interpolasi Lagrange & Regresi AI Kiper (`Linear` vs `Orde 2`)
- Parameter tetap: `v0 = 25 m/s`, `θ = 20°`, `s = +20 rad/s`, 10 titik sensor berderau `σ = 0,04 m`, `seed = 42`, acuan `y_RK4(20 m) = 1.2498 m` (`y(19,2 m) = 1.4703 m`, laju = `67.46 km/jam`).
- Galat maksimum interpolasi Lagrange 5 titik jangkar eksak: `0.000562 m`.

| Konfigurasi | Model Regresi | `RMSE` (m) | `R^2` | Prediksi `ŷ(20m)` (m) | Galat Mutlak (m) | Dampak di Game |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| A | Linear (`m = 1`) | `0.1301` | `0.9667` | `4.7310` | `3.4812` | GOL |
| B | Kuadrat Terkecil (`m = 2`) | `0.0207` | `0.9992` | `1.6346` | `0.3848` | DITEPIS KIPER |

## Modul 9 — Metode Monte Carlo (`N = 100` vs `N = 1.000` pada 10 Seed)
- Parameter tetap: `v0 = 26 m/s`, `θ = 20°`, `s = +15 rad/s`, `σ = (0,8; 1,2; 2,0)`, `Δt = 0,05 s`, 10 seed (`1..10`), acuan `N = 10.000 (seed=1) -> xG = 0.6516`.
- Verifikasi manual `N = 5 (seed = 1)`: `2/5` gol → `p̂ = 0.4000`, `SE = 0.2191`.

| Konfigurasi | Jumlah Sampel `N` | Rata-rata `xG` (10 seed) | SD Antar-Seed | Rata-rata `SE` | Waktu Rata-rata (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| A | 100 | `0.6500` | `0.0429` | `0.0475` | `1.97` |
| B | 1.000 | `0.6434` | `0.0126` | `0.0151` | `4.46` |

- Rasio penyusutan simpangan baku antar-seed: **`3.40×`** (teori `√10 ≈ 3,16×`).

## Modul 10 — Optimasi AI Coach (`GD` vs `Newton` vs `Simulated Annealing`)
- Parameter tetap: `v0 = 25 m/s`, awal `(θ0 = 17,5°, s0 = +22,0 rad/s)` (`J0 = 5.0151`, `y_wall = 1.794 m`), target `y_target = 2,05 m`, `y_gk = 1,20 m`, `45 iterasi`, `seed = 42`.

| Konfigurasi | Metode | `θ*` (°) | `s*` (rad/s) | Biaya `J*` | Evaluasi | `y_wall` (m) | `y_goal` (m) | Zona Top Bins |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| A | Gradient Descent | `20.86` | `+16.09` | `0.8058` | 226 | `2.456` | `1.883` | Ya |
| B | Newton (Sylvester) | `20.59` | `+29.39` | `3.6867` | 406 | `2.158` | `0.581` | Tidak |
| C | Simulated Annealing | `25.86` | `+30.00` | `0.2786` | 46 | `3.024` | `2.237` | Ya |
