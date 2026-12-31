"""Loop interaktif Pygame untuk Curve Strike (terintegrasi penuh dengan 6 solver numerik)."""

from __future__ import annotations

import json
import math
import os
import random
from pathlib import Path

import pygame

import config
from engine import theme
from engine.audio import SoundManager
from engine.simulation import (
    CoachSuggestion,
    KEEPER_MAX_SAVE_KMH,
    KEEPER_REACH_M,
    classify_outcome,
    compute_mc_xg,
    compute_preview,
    suggest_ai_coach,
)
from engine.renderer import Renderer
from engine.screens import GuideScreen, MenuScreen
from engine.ui import Button, Slider, ToggleGroup

SEEDS = (1, 7, 42)
PRESET_CONFIGS = [
    ("Euler vs RK4", 26.0, 20.0, 15.0, "RK4 Gol Top Bins (2,07 m) vs Euler Di Atas Mistar (2,36 m)"),
    ("Kiper AI", 25.0, 20.0, 20.0, "Linear meleset (4,73 m) vs Orde 2 menepis (1,63 m)"),
    ("Kena Pagar", 24.0, 15.0, 10.0, "Bola menghantam pagar — coba [C] AI Coach (GD vs SA)!"),
]


def _build_widgets() -> dict:
    sb = theme.SIDEBAR_RECT
    tb = theme.TOPBAR_RECT
    x0 = sb.left + 18
    w = sb.width - 36

    # Topbar interactive pills (jarak lega sebelum panel KPI di kanan)
    btn_mode = Button(
        "Mode: Normal",
        pygame.Rect(tb.left + 182, tb.centery - 13, 102, 26),
        fill=theme.PANEL_CARD,
        border=theme.ACCENT_SKY,
        text_color=theme.ACCENT_SKY,
        accent_hover=theme.PANEL_HOVER,
        bold=False,
        radius=8,
    )
    btn_seed = Button(
        "Seed: 1",
        pygame.Rect(tb.left + 290, tb.centery - 13, 66, 26),
        fill=theme.PANEL_CARD,
        border=theme.ACCENT_AMBER,
        text_color=theme.ACCENT_AMBER,
        accent_hover=theme.PANEL_HOVER,
        bold=False,
        radius=8,
    )
    btn_sfx = Button(
        "SFX: ON",
        pygame.Rect(tb.left + 362, tb.centery - 13, 68, 26),
        fill=(14, 42, 32),
        border=theme.ACCENT_GOAL,
        text_color=(134, 239, 172),
        accent_hover=(22, 62, 46),
        bold=False,
        radius=8,
    )
    btn_help = Button(
        "[H] Info",
        pygame.Rect(tb.left + 436, tb.centery - 13, 64, 26),
        fill=theme.PANEL_CARD,
        border=theme.PANEL_BORDER,
        text_color=theme.TEXT_SECONDARY,
        accent_hover=theme.PANEL_HOVER,
        bold=False,
        radius=8,
    )
    btn_menu = Button(
        "Menu",
        pygame.Rect(tb.left + 506, tb.centery - 13, 52, 26),
        fill=theme.PANEL_CARD,
        border=theme.PANEL_BORDER,
        text_color=theme.TEXT_SECONDARY,
        accent_hover=theme.PANEL_HOVER,
        bold=False,
        radius=8,
    )

    # Preset chips
    pw = (w - 12) // 3
    presets = [
        Button("Euler vs RK4", pygame.Rect(x0, sb.top + 38, pw, 26), fill=(15, 42, 34), border=(34, 130, 86), text_color=(134, 239, 172), accent_hover=(22, 68, 52), bold=False, radius=6, active=True),
        Button("Kiper AI", pygame.Rect(x0 + pw + 6, sb.top + 38, pw, 26), fill=(18, 36, 62), border=(56, 128, 198), text_color=(147, 197, 253), accent_hover=(28, 56, 94), bold=False, radius=6),
        Button("Kena Pagar", pygame.Rect(x0 + 2 * (pw + 6), sb.top + 38, pw, 26), fill=(48, 22, 32), border=(150, 48, 72), text_color=(253, 164, 175), accent_hover=(74, 32, 48), bold=False, radius=6),
    ]

    sliders = [
        Slider("Daya / v0", "m/s", 16.0, 32.0, config.DEFAULT_V0, 0.5, pygame.Rect(x0, sb.top + 76, w, 40), theme.ACCENT_RK4),
        Slider("Sudut θ", "°", 10.0, 38.0, config.DEFAULT_THETA_DEG, 0.5, pygame.Rect(x0, sb.top + 124, w, 40), theme.ACCENT_SKY),
        Slider("Putaran s", "rad/s", -30.0, 30.0, config.DEFAULT_SPIN, 1.0, pygame.Rect(x0, sb.top + 172, w, 40), theme.ACCENT_AMBER, fmt="+.0f"),
    ]

    ty = sb.top + 256
    row_h = 33
    toggles = [
        ToggleGroup("M7 • PDB", ["Euler", "RK4"], 1, pygame.Rect(x0, ty + 0 * row_h, w, 29), theme.ACCENT_RK4),
        ToggleGroup("M3 • Akar", ["Bis", "Sec", "Newt"], 1, pygame.Rect(x0, ty + 1 * row_h, w, 29), theme.ACCENT_TEAL),
        ToggleGroup("M6 • Turunan", ["Maju", "Pusat"], 1, pygame.Rect(x0, ty + 2 * row_h, w, 29), theme.ACCENT_SKY),
        ToggleGroup("M8 • Kiper AI", ["Linear", "Orde 2"], 1, pygame.Rect(x0, ty + 3 * row_h, w, 29), theme.ACCENT_GOAL),
        ToggleGroup("M9 • Sampel N", ["100", "500", "1000"], 2, pygame.Rect(x0, ty + 4 * row_h, w, 29), theme.ACCENT_AMBER),
        ToggleGroup("M10 • Optimasi", ["GD", "Newt", "SA"], 2, pygame.Rect(x0, ty + 5 * row_h, w, 29), theme.ACCENT_VIOLET),
    ]

    # Tombol "Salin" kecil di sisi kanan kotak AI Coach
    btn_apply_coach = Button(
        "Salin",
        pygame.Rect(sb.right - 18 - 64, sb.top + 483, 56, 28),
        fill=(56, 38, 12),
        border=theme.ACCENT_AMBER,
        text_color=(254, 240, 138),
        accent_hover=(84, 56, 16),
        bold=False,
        radius=6,
    )

    by = sb.top + 532
    hw = (w - 8) // 2
    btn_xg = Button("[X] Hitung xG%", pygame.Rect(x0, by, hw, 36), fill=(18, 44, 50), border=theme.ACCENT_TEAL, text_color=theme.ACCENT_RK4, accent_hover=(26, 66, 74), bold=False)
    btn_coach = Button("[C] AI Coach", pygame.Rect(x0 + hw + 8, by, hw, 36), fill=(48, 34, 14), border=theme.ACCENT_AMBER, text_color=(252, 211, 77), accent_hover=(72, 50, 18), bold=False)
    btn_kick = Button("TENDANG!  (Spasi)", pygame.Rect(x0, by + 44, w, 46), fill=theme.ACCENT_GOAL, border=theme.ACCENT_GOAL, text_color=(6, 24, 14), accent_hover=(52, 211, 114), bold=True, radius=10)
    btn_shot = Button("[P] Simpan PNG", pygame.Rect(x0, by + 98, hw, 32), fill=theme.PANEL_CARD, border=theme.PANEL_BORDER, text_color=theme.TEXT_SECONDARY, accent_hover=theme.PANEL_HOVER, bold=False)
    btn_reset = Button("[R] Reset", pygame.Rect(x0 + hw + 8, by + 98, hw, 32), fill=theme.PANEL_CARD, border=theme.PANEL_BORDER, text_color=theme.TEXT_SECONDARY, accent_hover=theme.PANEL_HOVER, bold=False)

    # Tombol aksi pada overlay "SESI SELESAI!" di tengah viewport
    vp = theme.VIEWPORT_RECT
    modal_y = vp.centery + 58
    btn_modal_replay = Button(
        "[R] Main Lagi",
        pygame.Rect(vp.centerx - 178, modal_y, 168, 38),
        fill=theme.ACCENT_GOAL,
        border=theme.ACCENT_GOAL,
        text_color=(6, 24, 14),
        accent_hover=(52, 211, 114),
        bold=False,
        radius=9,
    )
    btn_modal_free = Button(
        "[M] Mode Bebas",
        pygame.Rect(vp.centerx + 10, modal_y, 168, 38),
        fill=(14, 38, 56),
        border=theme.ACCENT_RK4,
        text_color=theme.ACCENT_RK4,
        accent_hover=(20, 56, 82),
        bold=False,
        radius=9,
    )

    return {
        "btn_mode": btn_mode,
        "btn_seed": btn_seed,
        "btn_sfx": btn_sfx,
        "btn_help": btn_help,
        "btn_menu": btn_menu,
        "presets": presets,
        "sliders": sliders,
        "toggles": toggles,
        "btn_apply_coach": btn_apply_coach,
        "btn_xg": btn_xg,
        "btn_coach": btn_coach,
        "btn_kick": btn_kick,
        "btn_shot": btn_shot,
        "btn_reset": btn_reset,
        "btn_modal_replay": btn_modal_replay,
        "btn_modal_free": btn_modal_free,
    }


def run(*, screenshot_path: str | None = None, initial_screen: str = "menu", mute: bool = False) -> int:
    if screenshot_path:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

    pygame.init()
    screen = pygame.display.set_mode((theme.WIN_W, theme.WIN_H))
    pygame.display.set_caption(config.WINDOW_TITLE)
    clock = pygame.time.Clock()
    fonts = theme.FontPack()
    renderer = Renderer(fonts)
    menu_screen = MenuScreen(fonts)
    guide_screen = GuideScreen(fonts, menu_screen.bg)
    sfx = SoundManager(enabled=(not mute and not screenshot_path))

    w = _build_widgets()
    sliders: list[Slider] = w["sliders"]
    toggles: list[ToggleGroup] = w["toggles"]
    presets: list[Button] = w["presets"]
    btn_mode: Button = w["btn_mode"]
    btn_seed: Button = w["btn_seed"]
    btn_sfx: Button = w["btn_sfx"]
    btn_help: Button = w["btn_help"]
    btn_menu: Button = w["btn_menu"]
    btn_apply_coach: Button = w["btn_apply_coach"]
    btn_xg: Button = w["btn_xg"]
    btn_coach: Button = w["btn_coach"]
    btn_kick: Button = w["btn_kick"]
    btn_shot: Button = w["btn_shot"]
    btn_reset: Button = w["btn_reset"]
    btn_modal_replay: Button = w["btn_modal_replay"]
    btn_modal_free: Button = w["btn_modal_free"]

    def sync_sfx_button() -> None:
        if sfx.enabled and (sfx.available or screenshot_path is not None):
            btn_sfx.text = "SFX: ON"
            btn_sfx.fill = (14, 42, 32)
            btn_sfx.border = theme.ACCENT_GOAL
            btn_sfx.text_color = (134, 239, 172)
            btn_sfx.accent_hover = (22, 62, 46)
        else:
            btn_sfx.text = "SFX: OFF"
            btn_sfx.fill = theme.PANEL_CARD
            btn_sfx.border = theme.PANEL_BORDER
            btn_sfx.text_color = theme.TEXT_MUTED
            btn_sfx.accent_hover = theme.PANEL_HOVER

    if mute:
        sync_sfx_button()

    screen_state = initial_screen  # "menu" | "guide" | "play"
    guide_return_to = "menu"
    menu_anim_t = 0.0

    show_ghost = True
    exp_mode = False
    seed_idx = 0
    score = 150 if screenshot_path else 0
    quota_left = 4 if screenshot_path else config.KICK_QUOTA
    session_stats = {"goals": 0, "top_bins": 0, "saves": 0, "walls": 0, "misses": 0}
    session_over = False

    snap = compute_preview(sliders[0].value, sliders[1].value, sliders[2].value, radar_seed=config.M8_SENSOR_SEED)
    mc = compute_mc_xg(sliders[0].value, sliders[1].value, sliders[2].value, n_samples=int(toggles[4].active), seed=SEEDS[seed_idx])
    mc_stale = False
    coach_sugg: CoachSuggestion | None = None
    last_v0 = sliders[0].value
    if screenshot_path:
        coach_sugg = suggest_ai_coach(sliders[0].value, sliders[1].value, sliders[2].value, method=toggles[5].active)

    # Flight & animation states
    flight_phase = "idle"  # "idle" | "flying" | "rebound"
    flight_t = 0.0
    flight_states: list[tuple[float, float, float, float]] = []
    flight_times: list[float] = []
    flight_stop_t = 0.0
    flight_outcome = ""
    ball_pos: tuple[float, float] | None = None
    ball_vel: tuple[float, float] | None = None
    ball_trail: list[tuple[float, float]] = []
    ball_spin_angle = 0.0
    rebound_vel = (0.0, 0.0)
    rebound_t = 0.0

    kick_anim_t = 0.0
    wall_jump_m = 0.0
    keeper_cur_y = snap.quad_pred_y if screenshot_path else config.GOALKEEPER_INIT_Y
    keeper_target_y = keeper_cur_y
    keeper_save_flash = 0.0
    net_ripple_t = 0.0
    shake_timer = 0.0

    banner_text = ""
    banner_sub = ""
    banner_color = theme.ACCENT_GOAL
    banner_timer = 0.0

    particles: list[dict] = []
    toast = ""
    toast_timer = 0.0
    session_whistle_delay = 0.0

    def toggle_sfx() -> None:
        is_on = sfx.toggle()
        sync_sfx_button()
        if is_on:
            sfx.play("ui_click")
        set_toast("Efek suara (SFX): ON" if is_on else "Efek suara (SFX): OFF (Mute)", 1.8)

    def set_toast(msg: str, dur: float = 2.4) -> None:
        nonlocal toast, toast_timer
        toast = msg
        toast_timer = dur

    def set_banner(title: str, sub: str, color: tuple[int, int, int], dur: float = 2.4) -> None:
        nonlocal banner_text, banner_sub, banner_color, banner_timer
        banner_text, banner_sub, banner_color, banner_timer = title, sub, color, dur

    def active_keeper_pred() -> float:
        return snap.lin_pred_y if toggles[3].active == "Linear" else snap.quad_pred_y

    def clear_flight() -> None:
        nonlocal flight_phase, ball_pos, ball_vel, ball_trail, wall_jump_m, keeper_target_y
        flight_phase = "idle"
        ball_pos = None
        ball_vel = None
        ball_trail = []
        wall_jump_m = 0.0
        keeper_target_y = active_keeper_pred()

    def refresh_preview(*, mark_stale: bool = False) -> None:
        nonlocal snap, keeper_target_y, mc_stale, coach_sugg, last_v0
        r_seed = config.M8_SENSOR_SEED if SEEDS[seed_idx] == 1 else SEEDS[seed_idx]
        snap = compute_preview(sliders[0].value, sliders[1].value, sliders[2].value, radar_seed=r_seed)
        if mark_stale:
            mc_stale = True
            if abs(sliders[0].value - last_v0) > 1e-9:
                coach_sugg = None
                last_v0 = sliders[0].value
        if flight_phase == "idle":
            keeper_target_y = active_keeper_pred()

    def run_xg(*, play_sound: bool = True) -> None:
        nonlocal mc, mc_stale
        n_val = int(toggles[4].active)
        mc = compute_mc_xg(sliders[0].value, sliders[1].value, sliders[2].value, n_samples=n_val, seed=SEEDS[seed_idx])
        mc_stale = False
        if play_sound:
            sfx.play("compute_done")
        set_toast(f"xG: {mc.xg * 100:.1f}% ± {mc.std_error * 100:.1f}% ({n_val}, {mc.elapsed_ms:.0f} ms)")

    def run_coach() -> None:
        nonlocal coach_sugg
        m = toggles[5].active
        coach_sugg = suggest_ai_coach(sliders[0].value, sliders[1].value, sliders[2].value, method=m, seed=42)
        sfx.play("compute_done")
        set_toast(f"AI Coach ({m}): θ*={coach_sugg.theta_deg:.1f}° s*={coach_sugg.spin:+.1f} — klik Salin!")

    def apply_coach() -> None:
        if not coach_sugg:
            return
        for pb in presets:
            pb.active = False
        sliders[1].value = coach_sugg.theta_deg
        sliders[2].value = coach_sugg.spin
        clear_flight()
        refresh_preview()
        run_xg(play_sound=False)
        sfx.play("ui_click")
        set_toast(f"Setelan {coach_sugg.method} disalin ke tendangan!")

    def export_log() -> None:
        out = Path("logs/experiment_log.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "params": {"v0": sliders[0].value, "theta_deg": sliders[1].value, "spin": sliders[2].value, "dt": snap.dt},
            "config": {
                "m7_pdb": toggles[0].active,
                "m3_root": toggles[1].active,
                "m6_diff": toggles[2].active,
                "m8_reg": toggles[3].active,
                "m9_n": int(toggles[4].active),
                "m9_seed": SEEDS[seed_idx],
                "m10_opt": toggles[5].active,
            },
            "results": {
                "rk4_goal_y": snap.rk4_goal_y,
                "euler_goal_y": snap.euler_goal_y,
                "t_star_sec": snap.sec_t,
                "bis_iters": snap.bis_iters,
                "sec_iters": snap.sec_iters,
                "newt_iters": snap.newt_iters,
                "speed_kmh_fwd": snap.speed_kmh_fwd,
                "speed_kmh_ctr": snap.speed_kmh_ctr,
                "lin_pred_y": snap.lin_pred_y,
                "quad_pred_y": snap.quad_pred_y,
                "xg": mc.xg,
                "xg_se": mc.std_error,
                "coach": (
                    {
                        "method": coach_sugg.method,
                        "theta_deg": coach_sugg.theta_deg,
                        "spin": coach_sugg.spin,
                        "cost": coach_sugg.cost,
                        "evals": coach_sugg.evals,
                        "wall_y": coach_sugg.wall_y,
                        "goal_y": coach_sugg.goal_y,
                    }
                    if coach_sugg
                    else None
                ),
            },
        }
        out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        set_toast(f"Log tersimpan: {out}")

    def spawn_particles(wx: float, wy: float, colors: list[tuple[int, int, int]], count: int = 28) -> None:
        px, py = theme.world_to_screen(wx, wy)
        lx, ly = px - theme.VIEWPORT_RECT.left, py - theme.VIEWPORT_RECT.top
        rng = random.Random()
        for _ in range(count):
            ang = rng.uniform(0, 2 * math.pi)
            spd = rng.uniform(45, 200)
            particles.append({
                "x": lx, "y": ly,
                "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd - 45,
                "r": rng.uniform(2, 4.8), "life": 1.0,
                "color": rng.choice(colors),
            })

    def launch_kick() -> None:
        nonlocal flight_phase, flight_t, flight_states, flight_times, flight_stop_t, flight_outcome
        nonlocal ball_pos, ball_vel, ball_trail, kick_anim_t, keeper_cur_y, keeper_target_y, session_over
        if session_over:
            reset_session()
            return
        if flight_phase == "flying":
            return
        refresh_preview()
        use_euler = toggles[0].active == "Euler"
        flight_states = snap.euler_states if use_euler else snap.rk4_states
        flight_times = snap.euler_times if use_euler else snap.rk4_times

        wall_y = snap.euler_wall_y if use_euler else snap.rk4_wall_y
        wall_t = snap.euler_wall_t if use_euler else snap.rk4_wall_t
        goal_y = snap.euler_goal_y if use_euler else snap.rk4_goal_y
        goal_t = snap.euler_goal_t if use_euler else snap.rk4_goal_t
        gk_y = snap.euler_gk_y if use_euler else snap.rk4_gk_y

        # Tentukan kecepatan evaluasi sesuai M6 aktif
        shot_spd = snap.speed_kmh_goal
        pred_y = active_keeper_pred()
        flight_outcome = classify_outcome(wall_y, goal_y, gk_y, pred_y, shot_spd)

        if flight_outcome == "KENA PAGAR" and wall_t is not None:
            flight_stop_t = wall_t
        elif flight_outcome == "DITEPIS KIPER":
            # Stop tepat di posisi kiper x = 19.2 m
            t_gk = next((flight_times[i] for i, s in enumerate(flight_states) if s[0] >= config.GOALKEEPER_X), goal_t or flight_times[-1])
            flight_stop_t = t_gk
        elif goal_t is not None:
            flight_stop_t = goal_t
        else:
            flight_stop_t = flight_times[-1]

        flight_phase = "flying"
        flight_t = 0.0
        kick_anim_t = 0.001
        sfx.play("kick")
        ball_pos = (config.KICK_X, config.KICK_Y)
        ball_vel = (flight_states[0][2], flight_states[0][3])
        ball_trail = [ball_pos]
        # Kiper mulai di tengah, baru bereaksi begitu bola melewati x = 10 m (10 sampel radar!)
        keeper_cur_y = config.GOALKEEPER_INIT_Y
        keeper_target_y = config.GOALKEEPER_INIT_Y

    def finalize_kick(pos: tuple[float, float], vel: tuple[float, float]) -> None:
        nonlocal flight_phase, rebound_vel, rebound_t, score, quota_left, session_over
        nonlocal shake_timer, net_ripple_t, keeper_save_flash, session_whistle_delay
        if not exp_mode and quota_left > 0:
            quota_left -= 1

        if "GOL" in flight_outcome:
            is_tb = "TOP" in flight_outcome
            acc_bonus = max(0, int(round(30 * (1.0 - abs(pos[1] - config.M10_TARGET_Y) / 1.5))))
            pts = config.SCORE_GOAL + (config.SCORE_TOP_BINS_BONUS if is_tb else 0) + acc_bonus
            score += pts
            session_stats["goals"] += 1
            if is_tb:
                session_stats["top_bins"] += 1
            net_ripple_t = 0.001
            sfx.play("top_bins" if is_tb else "goal")
            spawn_particles(config.GOAL_X, pos[1], [theme.ACCENT_GOAL, theme.ACCENT_RK4, theme.ACCENT_AMBER], 36)
            set_banner(f"{flight_outcome}!", f"+{pts} poin  (termasuk +{acc_bonus} akurasi) • {toggles[0].active}", theme.ACCENT_GOAL, 2.8)
            flight_phase = "rebound"
            rebound_vel = (2.6, vel[1] * 0.15)
            rebound_t = 0.0
        elif flight_outcome == "KENA PAGAR":
            session_stats["walls"] += 1
            shake_timer = 0.28
            sfx.play("wall_hit")
            spawn_particles(config.WALL_X, pos[1], [theme.ACCENT_EULER, theme.ACCENT_AMBER], 20)
            set_banner("KENA PAGAR!", f"Bola terblok di y = {pos[1]:.2f} m (batas 2,06 m)", theme.ACCENT_EULER, 2.5)
            flight_phase = "rebound"
            rebound_vel = (-vel[0] * 0.32, abs(vel[1]) * 0.35 + 2.0)
            rebound_t = 0.0
        elif flight_outcome == "DITEPIS KIPER":
            session_stats["saves"] += 1
            shake_timer = 0.22
            keeper_save_flash = 1.0
            sfx.play("keeper_save")
            spawn_particles(config.GOALKEEPER_X, pos[1], [theme.ACCENT_GOAL, (254, 249, 195)], 24)
            set_banner("DITEPIS KIPER!", f"Prediksi {toggles[3].active} tepat (ŷ={active_keeper_pred():.2f} m)", theme.ACCENT_AMBER, 2.6)
            flight_phase = "rebound"
            rebound_vel = (-vel[0] * 0.38, 3.8)
            rebound_t = 0.0
        elif flight_outcome == "KENA MISTAR":
            session_stats["misses"] += 1
            shake_timer = 0.30
            sfx.play("crossbar")
            spawn_particles(config.GOAL_X, config.CROSSBAR_HEIGHT, [(255, 255, 255), theme.ACCENT_AMBER], 24)
            set_banner("KENA MISTAR!", f"y_goal = {pos[1]:.2f} m ({toggles[0].active})", theme.ACCENT_EULER, 2.5)
            flight_phase = "rebound"
            rebound_vel = (-vel[0] * 0.28, 4.5)
            rebound_t = 0.0
        else:
            session_stats["misses"] += 1
            sfx.play("miss")
            set_banner(flight_outcome, f"y_goal = {pos[1]:.2f} m ({toggles[0].active})", theme.ACCENT_EULER, 2.3)
            flight_phase = "idle"

        if not exp_mode and quota_left == 0:
            session_over = True
            session_whistle_delay = 0.65

    def reset_session() -> None:
        nonlocal score, quota_left, session_over, coach_sugg, banner_timer, session_whistle_delay
        sliders[0].value, sliders[1].value, sliders[2].value = config.DEFAULT_V0, config.DEFAULT_THETA_DEG, config.DEFAULT_SPIN
        for i, pb in enumerate(presets):
            pb.active = i == 0
        score = 0
        quota_left = config.KICK_QUOTA
        session_over = False
        session_whistle_delay = 0.0
        for k in session_stats:
            session_stats[k] = 0
        coach_sugg = None
        banner_timer = 0.0
        clear_flight()
        refresh_preview()
        run_xg(play_sound=False)
        sfx.play("whistle")
        set_toast("Sesi direset ke setelan awal")

    def apply_preset(idx: int, *, announce: bool = True) -> None:
        _, v0_p, th_p, s_p, desc = PRESET_CONFIGS[idx]
        sliders[0].value, sliders[1].value, sliders[2].value = v0_p, th_p, s_p
        for j, p2 in enumerate(presets):
            p2.active = j == idx
        clear_flight()
        refresh_preview()
        run_xg(play_sound=False)
        if announce:
            sfx.play("ui_click")
            set_toast(desc, 3.0)

    def start_from_menu(as_experiment: bool) -> None:
        nonlocal exp_mode, screen_state, score, quota_left, session_over, coach_sugg, banner_timer, session_whistle_delay
        exp_mode = as_experiment
        btn_mode.text = "Mode: Bebas" if exp_mode else "Mode: Normal"
        score = 0
        quota_left = config.KICK_QUOTA
        session_over = False
        session_whistle_delay = 0.0
        for k in session_stats:
            session_stats[k] = 0
        coach_sugg = None
        banner_timer = 0.0
        apply_preset(menu_screen.preset_idx, announce=False)
        screen_state = "play"
        sfx.play("whistle")
        set_toast(f"{btn_mode.text} • Skenario: {PRESET_CONFIGS[menu_screen.preset_idx][0]}", 2.8)

    def draw_frame() -> None:
        if screen_state == "menu":
            menu_screen.draw(screen, menu_anim_t)
            pygame.display.flip()
            return
        if screen_state == "guide":
            guide_screen.draw(screen, from_game=(guide_return_to == "play"))
            pygame.display.flip()
            return
        shake = (0, 0)
        if shake_timer > 0.0:
            mag = max(1, int(5 * (shake_timer / 0.30)))
            shake = (random.randint(-mag, mag), random.randint(-mag, mag))
        btn_kick.text = "MAIN LAGI!  (R / Spasi)" if session_over else "TENDANG!  (Spasi)"
        renderer.render(
            screen,
            snap,
            mc,
            active_pdb=toggles[0].active,
            active_root=toggles[1].active,
            active_diff=toggles[2].active,
            active_reg=toggles[3].active,
            active_opt=toggles[5].active,
            show_ghost=show_ghost,
            sliders=sliders,
            toggles=toggles,
            presets=presets,
            btn_mode=btn_mode,
            btn_seed=btn_seed,
            btn_sfx=btn_sfx,
            btn_help=btn_help,
            btn_menu=btn_menu,
            btn_xg=btn_xg,
            btn_coach=btn_coach,
            btn_apply_coach=btn_apply_coach,
            btn_kick=btn_kick,
            btn_shot=btn_shot,
            btn_reset=btn_reset,
            btn_modal_replay=btn_modal_replay,
            btn_modal_free=btn_modal_free,
            coach_sugg=coach_sugg,
            mc_stale=mc_stale,
            score=score,
            quota_left=quota_left,
            exp_mode=exp_mode,
            ball_pos=ball_pos,
            ball_vel=ball_vel,
            ball_trail=ball_trail,
            ball_spin_angle=ball_spin_angle,
            kick_anim_t=kick_anim_t,
            wall_jump_m=wall_jump_m,
            keeper_cur_y=keeper_cur_y,
            keeper_save_flash=keeper_save_flash,
            net_ripple_t=net_ripple_t,
            banner_text=banner_text,
            banner_sub=banner_sub,
            banner_color=banner_color,
            banner_alpha=min(1.0, banner_timer / 0.4) if banner_timer > 0 else 0.0,
            particles=particles,
            shake=shake,
            toast=toast,
            session_over=session_over,
            session_stats=session_stats,
        )
        pygame.display.flip()

    if screenshot_path:
        menu_anim_t = 1.65
        draw_frame()
        out = Path(screenshot_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(screen, str(out))
        pygame.quit()
        print(f"Screenshot disimpan -> {out}")
        return 0

    running = True
    while running:
        dt_frame = clock.tick(config.FPS) / 1000.0
        menu_anim_t += dt_frame
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                continue

            if screen_state == "menu":
                action = menu_screen.handle_event(event)
                if action == "quit":
                    running = False
                elif action == "play_normal":
                    start_from_menu(as_experiment=False)
                elif action == "play_exp":
                    start_from_menu(as_experiment=True)
                elif action == "guide":
                    sfx.play("ui_click")
                    guide_return_to = "menu"
                    screen_state = "guide"
                continue

            if screen_state == "guide":
                action = guide_screen.handle_event(event)
                if action == "back":
                    sfx.play("ui_click")
                    screen_state = guide_return_to
                elif action == "play":
                    if guide_return_to == "play":
                        sfx.play("ui_click")
                        screen_state = "play"
                    else:
                        start_from_menu(as_experiment=False)
                continue

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    clear_flight()
                    screen_state = "menu"
                    continue
                elif event.key == pygame.K_h:
                    guide_return_to = "play"
                    screen_state = "guide"
                    continue
                elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    launch_kick()
                elif event.key == pygame.K_LEFT and sliders[0].nudge(-0.5):
                    clear_flight(); refresh_preview(mark_stale=True)
                elif event.key == pygame.K_RIGHT and sliders[0].nudge(0.5):
                    clear_flight(); refresh_preview(mark_stale=True)
                elif event.key == pygame.K_DOWN and sliders[1].nudge(-0.5):
                    clear_flight(); refresh_preview(mark_stale=True)
                elif event.key == pygame.K_UP and sliders[1].nudge(0.5):
                    clear_flight(); refresh_preview(mark_stale=True)
                elif event.key == pygame.K_q and sliders[2].nudge(-1.0):
                    clear_flight(); refresh_preview(mark_stale=True)
                elif event.key == pygame.K_e and sliders[2].nudge(1.0):
                    clear_flight(); refresh_preview(mark_stale=True)
                elif event.key == pygame.K_x:
                    run_xg()
                elif event.key == pygame.K_c:
                    run_coach()
                elif event.key == pygame.K_a and coach_sugg:
                    apply_coach()
                elif event.key == pygame.K_g:
                    show_ghost = not show_ghost
                    sfx.play("ui_click")
                    set_toast(f"Ghost Euler/RK4: {'ON' if show_ghost else 'OFF'}", 1.8)
                elif event.key == pygame.K_v:
                    toggle_sfx()
                elif event.key == pygame.K_s:
                    seed_idx = (seed_idx + 1) % len(SEEDS)
                    btn_seed.text = f"Seed: {SEEDS[seed_idx]}"
                    refresh_preview(); run_xg()
                elif event.key == pygame.K_m:
                    exp_mode = not exp_mode
                    session_over = False
                    btn_mode.text = "Mode: Bebas" if exp_mode else "Mode: Normal"
                    sfx.play("ui_click")
                    set_toast(f"Beralih ke {btn_mode.text}")
                elif event.key == pygame.K_l:
                    export_log()
                elif event.key == pygame.K_p:
                    out = Path("assets/gambar1_prototipe_ui.png")
                    out.parent.mkdir(parents=True, exist_ok=True)
                    pygame.image.save(screen, str(out))
                    set_toast(f"Tersimpan: {out}")
                elif event.key == pygame.K_r:
                    reset_session()

            for sl in sliders:
                if sl.handle_event(event):
                    for pb in presets:
                        pb.active = False
                    clear_flight()
                    refresh_preview(mark_stale=True)

            for ti, tg in enumerate(toggles):
                if tg.handle_event(event):
                    if ti == 0:
                        sfx.play("ui_click")
                        set_toast(f"Solver aktif: {tg.active} (tekan Spasi untuk lihat beda!)")
                    elif ti == 1:
                        sfx.play("ui_click")
                        set_toast(f"Metode akar M3: {tg.active}")
                    elif ti == 2:
                        sfx.play("ui_click")
                        set_toast(f"Skema turunan M6: Beda {tg.active}")
                    elif ti == 3:
                        sfx.play("ui_click")
                        keeper_target_y = active_keeper_pred()
                        set_toast(f"AI Kiper M8: Regresi {tg.active} (ŷ={keeper_target_y:.2f} m)")
                    elif ti == 4:
                        run_xg()
                    elif ti == 5:
                        run_coach()

            for idx, pb in enumerate(presets):
                if pb.handle_event(event):
                    apply_preset(idx)

            if btn_help.handle_event(event):
                sfx.play("ui_click")
                guide_return_to = "play"
                screen_state = "guide"
            if btn_menu.handle_event(event):
                sfx.play("ui_click")
                clear_flight()
                screen_state = "menu"
            if btn_sfx.handle_event(event):
                toggle_sfx()
            if btn_mode.handle_event(event):
                exp_mode = not exp_mode
                session_over = False
                btn_mode.text = "Mode: Bebas" if exp_mode else "Mode: Normal"
                sfx.play("ui_click")
                set_toast(f"Beralih ke {btn_mode.text}")
            if btn_seed.handle_event(event):
                seed_idx = (seed_idx + 1) % len(SEEDS)
                btn_seed.text = f"Seed: {SEEDS[seed_idx]}"
                refresh_preview()
                run_xg()
            if btn_xg.handle_event(event):
                run_xg()
            if btn_coach.handle_event(event):
                run_coach()
            if coach_sugg and btn_apply_coach.handle_event(event):
                apply_coach()
            if btn_kick.handle_event(event):
                launch_kick()
            if btn_shot.handle_event(event):
                out = Path("assets/gambar1_prototipe_ui.png")
                out.parent.mkdir(parents=True, exist_ok=True)
                pygame.image.save(screen, str(out))
                set_toast(f"Tersimpan: {out}")
            if session_over:
                if btn_modal_replay.handle_event(event):
                    reset_session()
                    continue
                if btn_modal_free.handle_event(event):
                    exp_mode = True
                    session_over = False
                    btn_mode.text = "Mode: Bebas"
                    sfx.play("ui_click")
                    set_toast("Beralih ke Mode: Bebas (kuota tak terbatas)")
                    continue

            if btn_reset.handle_event(event):
                reset_session()

        # Perbarui kursor tangan saat melayang di atas elemen interaktif
        mpos = pygame.mouse.get_pos()
        over_ui = False
        if screen_state == "menu":
            over_ui = any(r.collidepoint(mpos) for r in menu_screen.action_rects) or any(
                pb.rect.collidepoint(mpos) for pb in menu_screen.preset_btns
            )
        elif screen_state == "guide":
            over_ui = guide_screen.btn_play.rect.collidepoint(mpos) or guide_screen.btn_back.rect.collidepoint(mpos)
        else:
            clickables = [
                btn_mode, btn_seed, btn_sfx, btn_help, btn_menu,
                btn_xg, btn_coach, btn_kick, btn_shot, btn_reset, *presets,
            ]
            if coach_sugg:
                clickables.append(btn_apply_coach)
            if session_over:
                clickables.extend([btn_modal_replay, btn_modal_free])
            over_ui = (
                any(b.rect.collidepoint(mpos) for b in clickables)
                or any(sl.track_rect.inflate(14, 22).collidepoint(mpos) for sl in sliders)
                or any(r.collidepoint(mpos) for tg in toggles for r in tg._option_rects())
            )
        try:
            pygame.mouse.set_cursor(
                pygame.SYSTEM_CURSOR_HAND if over_ui else pygame.SYSTEM_CURSOR_ARROW
            )
        except pygame.error:
            pass

        if screen_state != "play":
            draw_frame()
            continue

        # ── Update fisika animasi bola, pagar, kiper, dan jaring ─────────────
        if kick_anim_t > 0.0:
            kick_anim_t += dt_frame
            if kick_anim_t > 0.45:
                kick_anim_t = 0.0

        if flight_phase == "flying":
            flight_t += dt_frame
            ball_spin_angle += sliders[2].value * dt_frame * 0.70

            # Interpolasi posisi & kecepatan dari solver aktif (Euler / RK4)
            cur_p = (flight_states[-1][0], flight_states[-1][1])
            cur_v = (flight_states[-1][2], flight_states[-1][3])
            t_eval = min(flight_t, flight_stop_t)
            for i in range(len(flight_times) - 1):
                if flight_times[i] <= t_eval <= flight_times[i + 1]:
                    u = (t_eval - flight_times[i]) / max(1e-6, flight_times[i + 1] - flight_times[i])
                    s0, s1 = flight_states[i], flight_states[i + 1]
                    cur_p = (s0[0] + u * (s1[0] - s0[0]), s0[1] + u * (s1[1] - s0[1]))
                    cur_v = (s0[2] + u * (s1[2] - s0[2]), s0[3] + u * (s1[3] - s0[3]))
                    break

            ball_pos = cur_p
            ball_vel = cur_v
            ball_trail.append(cur_p)
            if len(ball_trail) > 22:
                ball_trail.pop(0)

            # Pagar betis melompat saat bola mendekati x = 9,15 m
            if 5.0 <= cur_p[0] <= 12.5:
                wall_jump_m = 0.28 * math.sin(((cur_p[0] - 5.0) / 7.5) * math.pi)
            else:
                wall_jump_m = max(0.0, wall_jump_m - dt_frame * 1.4)

            # Kiper bereaksi begitu bola melewati x = 9,5 m (10 sampel radar selesai dibaca)
            if cur_p[0] >= 9.2:
                keeper_target_y = active_keeper_pred()

            if flight_t >= flight_stop_t:
                finalize_kick(cur_p, cur_v)

        elif flight_phase == "rebound" and ball_pos is not None:
            rebound_t += dt_frame
            wall_jump_m = max(0.0, wall_jump_m - dt_frame * 1.5)
            vx_r, vy_r = rebound_vel
            vy_r -= config.GRAVITY * dt_frame
            nx = max(-1.0, min(config.GOAL_X + 1.1, ball_pos[0] + vx_r * dt_frame))
            ny = ball_pos[1] + vy_r * dt_frame
            if ny <= config.BALL_RADIUS:
                ny = config.BALL_RADIUS
                vy_r = -vy_r * 0.42
                vx_r *= 0.72
            ball_pos = (nx, ny)
            ball_vel = None
            rebound_vel = (vx_r, vy_r)
            ball_spin_angle += vx_r * dt_frame * 1.2
            if rebound_t > 1.35:
                flight_phase = "idle"
                ball_trail = []
        else:
            ball_spin_angle += sliders[2].value * dt_frame * 0.14
            wall_jump_m = max(0.0, wall_jump_m - dt_frame * 1.6)

        # Interpolasi mulus gerak kiper menuju keeper_target_y
        k_goal = max(0.45, min(2.48, keeper_target_y))
        keeper_cur_y += (k_goal - keeper_cur_y) * min(1.0, dt_frame * 9.5)

        if net_ripple_t > 0.0:
            net_ripple_t += dt_frame
            if net_ripple_t > 0.75:
                net_ripple_t = 0.0
        if keeper_save_flash > 0.0:
            keeper_save_flash = max(0.0, keeper_save_flash - dt_frame * 2.4)
        if banner_timer > 0.0:
            banner_timer = max(0.0, banner_timer - dt_frame)

        for p in particles[:]:
            p["x"] += p["vx"] * dt_frame
            p["y"] += p["vy"] * dt_frame
            p["vy"] += 260 * dt_frame
            p["life"] -= dt_frame * 1.15
            if p["life"] <= 0:
                particles.remove(p)

        if session_whistle_delay > 0.0:
            session_whistle_delay -= dt_frame
            if session_whistle_delay <= 0.0:
                session_whistle_delay = 0.0
                sfx.play("session_end")

        if shake_timer > 0.0:
            shake_timer = max(0.0, shake_timer - dt_frame)
        if toast_timer > 0.0:
            toast_timer = max(0.0, toast_timer - dt_frame)
            if toast_timer <= 0.0:
                toast = ""

        draw_frame()

    pygame.quit()
    return 0
