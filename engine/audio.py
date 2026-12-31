"""Sistem audio & generator aset efek suara (SFX) prosedural untuk Curve Strike.

Seluruh efek suara disimpan sebagai berkas PCM 16-bit WAV ringan di `assets/sounds/`
agar mudah diinspeksi, diputar lintas platform lewat `pygame.mixer`, atau diganti
dengan rekaman kustom tanpa mengubah kode game. Aman dijalankan pada mode headless
(`--screenshot`) atau lingkungan tanpa perangkat audio.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
import wave

import numpy as np

SAMPLE_RATE = 44100
SOUNDS_DIR = Path(__file__).resolve().parent.parent / "assets" / "sounds"

# Volume seimbang tiap efek suara agar nyaman didengar dan tidak memekakkan telinga
DEFAULT_VOLUMES: dict[str, float] = {
    "kick": 0.72,
    "whistle": 0.42,
    "goal": 0.68,
    "top_bins": 0.76,
    "wall_hit": 0.66,
    "crossbar": 0.72,
    "keeper_save": 0.64,
    "miss": 0.48,
    "ui_click": 0.30,
    "compute_done": 0.42,
    "session_end": 0.50,
}


def _smooth_env(n: int, attack_s: float, release_s: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    env = np.ones(n, dtype=np.float64)
    a = min(n, max(1, int(attack_s * sr)))
    r = min(n, max(1, int(release_s * sr)))
    env[:a] = np.linspace(0.0, 1.0, a)
    env[-r:] *= np.linspace(1.0, 0.0, r)
    return env


def _lowpass_smooth(x: np.ndarray, kernel_size: int) -> np.ndarray:
    if kernel_size <= 1:
        return x
    k = np.ones(kernel_size, dtype=np.float64) / kernel_size
    return np.convolve(x, k, mode="same")


def _bandpass_noise(rng: np.random.Generator, n: int, lo_win: int, hi_win: int) -> np.ndarray:
    white = rng.standard_normal(n)
    smooth_hi = _lowpass_smooth(white, max(1, hi_win))
    smooth_lo = _lowpass_smooth(white, max(2, lo_win))
    sig = smooth_hi - smooth_lo
    peak = float(np.max(np.abs(sig))) or 1.0
    return sig / peak


def _normalize(sig: np.ndarray, peak_target: float = 0.88) -> np.ndarray:
    peak = float(np.max(np.abs(sig)))
    if peak < 1e-9:
        return np.zeros_like(sig)
    return (sig / peak) * peak_target


def _write_wav(path: Path, samples: np.ndarray, sr: int = SAMPLE_RATE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(samples, -1.0, 1.0)
    pcm = (clipped * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def _synth_kick(rng: np.random.Generator) -> np.ndarray:
    """Tendangan bola sepak: thump bass cepat + sentakan kulit bola + desis udara."""
    dur = 0.20
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    # Sapuan frekuensi cepat 185 Hz -> 46 Hz
    freq = 46.0 + 139.0 * np.exp(-t * 36.0)
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    thump = np.sin(phase) * np.exp(-t * 21.0)
    # Sentakan kulit bola tajam 18 ms
    slap = _bandpass_noise(rng, n, lo_win=48, hi_win=5) * np.exp(-t * 95.0) * 0.55
    # Desis udara lembut
    whoosh = _bandpass_noise(rng, n, lo_win=30, hi_win=10) * np.exp(-((t - 0.045) ** 2) / 0.0018) * 0.16
    return _normalize((thump + slap + whoosh) * _smooth_env(n, 0.002, 0.04))


def _synth_whistle(rng: np.random.Generator) -> np.ndarray:
    """Peluit wasit dengan efek getar pea-whistle 28 Hz."""
    dur = 0.34
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    trill = 0.72 + 0.28 * np.sin(2.0 * np.pi * 29.0 * t)
    vib = 1.0 + 0.008 * np.sin(2.0 * np.pi * 29.0 * t)
    tone = (
        0.65 * np.sin(2.0 * np.pi * 2820.0 * vib * t)
        + 0.35 * np.sin(2.0 * np.pi * 3010.0 * vib * t)
        + 0.12 * np.sin(2.0 * np.pi * 5640.0 * t)
    )
    breath = _bandpass_noise(rng, n, lo_win=18, hi_win=4) * 0.14
    return _normalize((tone * trill + breath) * _smooth_env(n, 0.018, 0.065), 0.72)


def _synth_goal(rng: np.random.Generator, *, top_bins: bool = False) -> np.ndarray:
    """Dentuman jaring + sorak stadion + akor kemenangan broadcast."""
    dur = 1.15 if top_bins else 0.90
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)

    # 1. Desis jaring (0..0.18 s)
    net = _bandpass_noise(rng, n, lo_win=26, hi_win=6) * np.exp(-t * 16.0) * 0.45

    # 2. Sorak penonton hangat (band-pass multi-lapis)
    crowd_env = np.clip(t / 0.12, 0.0, 1.0) * np.exp(-np.maximum(0.0, t - 0.30) * (1.8 if top_bins else 2.4))
    crowd = (
        0.65 * _bandpass_noise(rng, n, lo_win=95, hi_win=18)
        + 0.35 * _bandpass_noise(rng, n, lo_win=42, hi_win=10)
    ) * crowd_env * 0.52

    # 3. Akor selebrasi broadcast yang hangat (arpeggio sangat cepat)
    notes = [523.25, 659.25, 783.99, 1046.50, 1318.51] if top_bins else [523.25, 659.25, 783.99, 1046.50]
    chime = np.zeros(n, dtype=np.float64)
    for idx, freq in enumerate(notes):
        t0 = idx * 0.055
        dt_n = np.maximum(0.0, t - t0)
        mask = t >= t0
        env_n = np.where(mask, (1.0 - np.exp(-dt_n * 120.0)) * np.exp(-dt_n * 3.4), 0.0)
        chime += (0.75 * np.sin(2.0 * np.pi * freq * dt_n) + 0.25 * np.sin(2.0 * np.pi * 2.0 * freq * dt_n)) * env_n * 0.22

    return _normalize((net + crowd + chime) * _smooth_env(n, 0.004, 0.14))


def _synth_wall_hit(rng: np.random.Generator) -> np.ndarray:
    """Benturan tumpul ke pagar betis + sedikit gumaman kecewa."""
    dur = 0.24
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    freq = 54.0 + 76.0 * np.exp(-t * 28.0)
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    thud = np.sin(phase) * np.exp(-t * 17.0)
    muffle = _lowpass_smooth(rng.standard_normal(n), 32) * np.exp(-t * 26.0) * 0.55
    return _normalize((thud + muffle) * _smooth_env(n, 0.002, 0.05))


def _synth_crossbar(rng: np.random.Generator) -> np.ndarray:
    """Denting logam tiang/mistar gawang yang ikonik."""
    dur = 0.62
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    partials = [(342.0, 0.60, 5.2), (718.0, 0.45, 7.0), (1192.0, 0.30, 9.5), (1910.0, 0.18, 13.0)]
    ring = np.zeros(n, dtype=np.float64)
    for freq, amp, decay in partials:
        ring += amp * np.sin(2.0 * np.pi * freq * t) * np.exp(-t * decay)
    hit = _bandpass_noise(rng, n, lo_win=24, hi_win=3) * np.exp(-t * 110.0) * 0.65
    return _normalize((ring + hit) * _smooth_env(n, 0.001, 0.08))


def _synth_keeper_save(rng: np.random.Generator) -> np.ndarray:
    """Tepisan sarung tangan kiper: tamparan tajam + pantulan."""
    dur = 0.22
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    slap = _bandpass_noise(rng, n, lo_win=28, hi_win=4) * np.exp(-t * 48.0) * 0.85
    body = np.sin(2.0 * np.pi * 135.0 * t) * np.exp(-t * 28.0) * 0.55
    return _normalize((slap + body) * _smooth_env(n, 0.002, 0.04))


def _synth_miss(rng: np.random.Generator) -> np.ndarray:
    """Keluhan lembut penonton saat bola melambung/pendek."""
    dur = 0.40
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    freq = 320.0 - 115.0 * (t / dur)
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    sigh_tone = (0.45 * np.sin(phase) + 0.20 * np.sin(1.5 * phase)) * np.exp(-t * 4.5)
    sigh_air = _bandpass_noise(rng, n, lo_win=85, hi_win=22) * np.exp(-t * 3.8) * 0.55
    return _normalize((sigh_tone + sigh_air) * _smooth_env(n, 0.03, 0.12), 0.72)


def _synth_ui_click(_rng: np.random.Generator) -> np.ndarray:
    """Klik UI lembut dan taktil (tidak melengking)."""
    dur = 0.032
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    sig = (0.75 * np.sin(2.0 * np.pi * 920.0 * t) + 0.25 * np.sin(2.0 * np.pi * 1840.0 * t)) * np.exp(-t * 115.0)
    return _normalize(sig * _smooth_env(n, 0.001, 0.008), 0.65)


def _synth_compute_done(_rng: np.random.Generator) -> np.ndarray:
    """Chime telemetri ganda halus saat Monte Carlo xG / AI Coach selesai."""
    dur = 0.22
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    n1 = np.sin(2.0 * np.pi * 783.99 * t) * np.exp(-t * 24.0) * 0.65
    dt2 = np.maximum(0.0, t - 0.065)
    n2 = np.where(t >= 0.065, np.sin(2.0 * np.pi * 1174.66 * dt2) * np.exp(-dt2 * 18.0), 0.0) * 0.85
    return _normalize((n1 + n2) * _smooth_env(n, 0.003, 0.04), 0.72)


def _synth_session_end(rng: np.random.Generator) -> np.ndarray:
    """Peluit akhir 2 tiupan (pendek + panjang) saat kuota 5 tendangan habis."""
    dur = 0.74
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    trill = 0.74 + 0.26 * np.sin(2.0 * np.pi * 28.0 * t)
    tone = 0.65 * np.sin(2.0 * np.pi * 2760.0 * t) + 0.35 * np.sin(2.0 * np.pi * 2950.0 * t)
    breath = _bandpass_noise(rng, n, lo_win=18, hi_win=4) * 0.12

    env1 = np.where((t >= 0.0) & (t < 0.17), np.sin(np.pi * np.clip(t / 0.17, 0.0, 1.0)) ** 0.45, 0.0)
    env2 = np.where((t >= 0.25) & (t < 0.72), np.sin(np.pi * np.clip((t - 0.25) / 0.47, 0.0, 1.0)) ** 0.38, 0.0)
    return _normalize((tone * trill + breath) * (env1 + env2), 0.74)


_SYNTH_REGISTRY = {
    "kick": _synth_kick,
    "whistle": _synth_whistle,
    "goal": lambda r: _synth_goal(r, top_bins=False),
    "top_bins": lambda r: _synth_goal(r, top_bins=True),
    "wall_hit": _synth_wall_hit,
    "crossbar": _synth_crossbar,
    "keeper_save": _synth_keeper_save,
    "miss": _synth_miss,
    "ui_click": _synth_ui_click,
    "compute_done": _synth_compute_done,
    "session_end": _synth_session_end,
}


def ensure_sound_assets(sounds_dir: Path = SOUNDS_DIR, *, overwrite: bool = False) -> list[Path]:
    """Pastikan seluruh berkas WAV di `assets/sounds/` tersedia (bangkitkan bila belum ada)."""
    sounds_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20261231)
    created: list[Path] = []
    for name, builder in _SYNTH_REGISTRY.items():
        path = sounds_dir / f"{name}.wav"
        if overwrite or not path.exists():
            _write_wav(path, builder(rng))
        created.append(path)
    return created


class SoundManager:
    """Pengelola pemutaran SFX dengan tombol mute aman (no-op bila headless/tanpa speaker)."""

    def __init__(self, *, enabled: bool = True, sounds_dir: Path = SOUNDS_DIR) -> None:
        self.enabled = enabled
        self.available = False
        self._sounds: dict[str, Any] = {}
        self.sounds_dir = sounds_dir

        if enabled:
            self._init_mixer()

    def _init_mixer(self) -> None:
        import pygame

        ensure_sound_assets(self.sounds_dir)
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1, buffer=512)
            for name in _SYNTH_REGISTRY:
                wav_path = self.sounds_dir / f"{name}.wav"
                if wav_path.exists():
                    snd = pygame.mixer.Sound(str(wav_path))
                    snd.set_volume(DEFAULT_VOLUMES.get(name, 0.55))
                    self._sounds[name] = snd
            self.available = bool(self._sounds)
        except pygame.error:
            self.available = False

    def toggle(self) -> bool:
        """Balikkan status suara ON/OFF dan kembalikan status terbaru."""
        self.enabled = not self.enabled
        if self.enabled and not self.available:
            self._init_mixer()
        if not self.enabled and self.available:
            import pygame

            pygame.mixer.stop()
        return self.enabled

    def play(self, name: str) -> None:
        """Putar satu SFX secara non-blocking bila suara aktif dan tersedia."""
        if not self.enabled or not self.available:
            return
        snd = self._sounds.get(name)
        if snd is not None:
            snd.play()
