"""Renderer utama tema Night Stadium Broadcast untuk Curve Strike (1280×720)."""

from __future__ import annotations

import math
import random

import pygame

import config
from engine import theme
from engine.simulation import CoachSuggestion, PreviewSnapshot, classify_outcome
from engine.ui import Button, Slider, ToggleGroup, draw_card
from solvers.contracts import MonteCarloResult


def _draw_dashed_line(
    surf: pygame.Surface,
    color: tuple[int, int, int] | tuple[int, int, int, int],
    p1: tuple[float, float],
    p2: tuple[float, float],
    dash: int = 8,
    gap: int = 6,
    width: int = 1,
) -> None:
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    dist = math.hypot(dx, dy)
    if dist < 1.0:
        return
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    while pos < dist:
        end = min(dist, pos + dash)
        pygame.draw.line(
            surf,
            color,
            (int(p1[0] + ux * pos), int(p1[1] + uy * pos)),
            (int(p1[0] + ux * end), int(p1[1] + uy * end)),
            width,
        )
        pos += dash + gap


def _draw_dashed_polyline(
    surf: pygame.Surface,
    color: tuple[int, int, int] | tuple[int, int, int, int],
    pts: list[tuple[float, float]],
    dash: int = 9,
    gap: int = 7,
    width: int = 2,
) -> None:
    if len(pts) < 2:
        return
    carry = 0.0
    drawing = True
    for i in range(len(pts) - 1):
        p1, p2 = pts[i], pts[i + 1]
        seg_len = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        if seg_len < 0.5:
            continue
        ux, uy = (p2[0] - p1[0]) / seg_len, (p2[1] - p1[1]) / seg_len
        d = 0.0
        while d < seg_len:
            limit = (dash if drawing else gap) - carry
            step = min(seg_len - d, limit)
            if drawing:
                pygame.draw.line(
                    surf,
                    color,
                    (p1[0] + ux * d, p1[1] + uy * d),
                    (p1[0] + ux * (d + step), p1[1] + uy * (d + step)),
                    width,
                )
            d += step
            carry += step
            if carry >= (dash if drawing else gap) - 1e-6:
                carry = 0.0
                drawing = not drawing


def _build_stadium_backdrop(fonts: theme.FontPack) -> pygame.Surface:
    """Bangun latar stadion malam ber atmosfer: menara lampu sorot, tribun, bokeh penonton, LED adboard, & rumput."""
    w, h = theme.VIEWPORT_RECT.size
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    ground_y = theme.GROUND_PY - theme.VIEWPORT_RECT.top

    # 1. Gradasi langit malam stadion
    for y in range(ground_y):
        t = y / max(1, ground_y - 1)
        if t < 0.55:
            u = t / 0.55
            col = tuple(int(theme.SKY_TOP[i] + (theme.SKY_MID[i] - theme.SKY_TOP[i]) * u) for i in range(3))
        else:
            u = (t - 0.55) / 0.45
            col = tuple(int(theme.SKY_MID[i] + (theme.SKY_HORIZON[i] - theme.SKY_MID[i]) * u) for i in range(3))
        pygame.draw.line(surf, col, (0, y), (w, y))

    # 2. Dua menara lampu sorot & berkas cahaya volumetrik melintang ke lapangan
    beams = pygame.Surface((w, h), pygame.SRCALPHA)
    towers = [(118, 62, 340), (758, 56, 560)]
    for tx, ty, target_x in towers:
        # Kerucut cahaya lembut berlapis
        for spread, alpha in [(210, 12), (135, 16), (72, 18)]:
            poly = [
                (tx - 16, ty + 8),
                (tx + 16, ty + 8),
                (target_x + spread, ground_y + 24),
                (target_x - spread, ground_y + 24),
            ]
            pygame.draw.polygon(beams, (*theme.LIGHT_GLOW, alpha), poly)
        # Halo lampu lembut tanpa cincin bertingkat (smooth radial falloff)
        for r_step in range(96, 6, -4):
            u = 1.0 - (r_step / 96.0)
            a = int(52 * (u ** 2.4))
            if a > 0:
                pygame.draw.circle(beams, (205, 240, 255, a), (tx, ty), r_step)
    surf.blit(beams, (0, 0))

    # Tiang & panel lampu menara
    stand_top = ground_y - 118
    for tx, ty, _ in towers:
        pygame.draw.line(surf, (24, 40, 68), (tx - 6, stand_top + 16), (tx - 2, ty + 12), 3)
        pygame.draw.line(surf, (24, 40, 68), (tx + 6, stand_top + 16), (tx + 2, ty + 12), 3)
        # Rangka lampu
        panel = pygame.Rect(tx - 22, ty - 8, 44, 16)
        pygame.draw.rect(surf, (30, 48, 76), panel, border_radius=3)
        pygame.draw.rect(surf, (130, 185, 230), panel, width=1, border_radius=3)
        for row in range(2):
            for col_i in range(5):
                lx = panel.left + 6 + col_i * 8
                ly = panel.top + 4 + row * 7
                pygame.draw.circle(surf, (242, 252, 255), (lx, ly), 2)

    # 3. Arsitektur atap & dua tingkat tribun stadion
    roof_pts = [(0, stand_top + 8), (w // 2, stand_top - 4), (w, stand_top + 8), (w, stand_top + 22), (0, stand_top + 22)]
    pygame.draw.polygon(surf, theme.STADIUM_ROOF, roof_pts)
    pygame.draw.line(surf, (44, 76, 118), (0, stand_top + 22), (w, stand_top + 22), 1)
    # Rangka tiang atap halus
    for rx in range(44, w, 88):
        pygame.draw.line(surf, (22, 40, 68), (rx, stand_top + 6), (rx, ground_y - 16), 1)

    # Tribun atas & bawah
    pygame.draw.rect(surf, theme.STADIUM_TIER, (0, stand_top + 22, w, ground_y - stand_top - 36))
    mid_fascia = stand_top + 58
    pygame.draw.rect(surf, (20, 38, 68), (0, mid_fascia, w, 6))
    pygame.draw.line(surf, (56, 128, 178), (0, mid_fascia), (w, mid_fascia), 1)

    # Bokeh lampu & penonton stadion (deterministik)
    rng = random.Random(2026)
    bokeh = pygame.Surface((w, h), pygame.SRCALPHA)
    crowd_palette = [
        (82, 130, 185, 85),
        (56, 189, 248, 75),
        (248, 250, 252, 75),
        (245, 158, 11, 70),
        (34, 197, 94, 70),
        (244, 63, 94, 65),
    ]
    for _ in range(360):
        px = rng.randint(6, w - 6)
        py = rng.randint(stand_top + 25, ground_y - 18)
        if mid_fascia - 2 <= py <= mid_fascia + 7:
            continue
        col = rng.choice(crowd_palette)
        pygame.draw.circle(bokeh, col, (px, py), rng.choice([1, 1, 2]))
    surf.blit(bokeh, (0, 0))

    # 4. Papan perimeter LED tipis & tenang (tanpa teks padat agar kaki pemain tetap bersih)
    board_h = 10
    board_y = ground_y - board_h
    pygame.draw.rect(surf, (9, 18, 34), (0, board_y, w, board_h))
    pygame.draw.line(surf, (22, 92, 114), (0, board_y), (w, board_y), 1)
    for dx in range(14, w, 46):
        pygame.draw.rect(surf, (18, 50, 74), (dx, board_y + 4, 22, 2), border_radius=1)

    # 5. Rumput stadion dengan strip perspektif lembut
    turf_h = h - ground_y
    stripe_m = 2.0
    x_m = math.floor(theme.WORLD_X_MIN / stripe_m) * stripe_m
    idx = 0
    while x_m < theme.WORLD_X_MAX + stripe_m:
        x0_top = int((x_m - theme.WORLD_X_MIN) * theme.SCALE_X)
        x1_top = int((x_m + stripe_m - theme.WORLD_X_MIN) * theme.SCALE_X) + 1
        # Sedikit melebar ke bawah untuk efek kedalaman lapangan
        cx = w * 0.5
        x0_bot = int(cx + (x0_top - cx) * 1.12)
        x1_bot = int(cx + (x1_top - cx) * 1.12)
        col = theme.TURF_LIGHT if idx % 2 == 0 else theme.TURF_DARK
        pygame.draw.polygon(
            surf,
            col,
            [(x0_top, ground_y), (x1_top, ground_y), (x1_bot, h), (x0_bot, h)],
        )
        x_m += stripe_m
        idx += 1

    # Sorotan cahaya rumput di tengah & bayangan tepi bawah
    turf_fx = pygame.Surface((w, turf_h), pygame.SRCALPHA)
    for y in range(turf_h):
        t = y / max(1, turf_h - 1)
        a_dark = int(125 * (t ** 1.45))
        pygame.draw.line(turf_fx, (4, 15, 11, a_dark), (0, y), (w, y))
    surf.blit(turf_fx, (0, ground_y))

    # Garis lapangan & titik tendang
    pygame.draw.line(surf, theme.LINE_WHITE, (0, ground_y), (w, ground_y), 2)
    # Garis kotak penalti tipis (x = 3.5 m dan garis gawang x = 20 m)
    gx_line = int((config.GOAL_X - theme.WORLD_X_MIN) * theme.SCALE_X)
    pygame.draw.line(surf, (230, 248, 240), (gx_line, ground_y), (int(w * 0.5 + (gx_line - w * 0.5) * 1.12), h), 2)
    kx = int((config.KICK_X - theme.WORLD_X_MIN) * theme.SCALE_X)
    pygame.draw.ellipse(surf, theme.LINE_WHITE, (kx - 8, ground_y - 2, 16, 6))

    return surf


def _rounded_mask(size: tuple[int, int], radius: int) -> pygame.Surface:
    mask = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, size[0], size[1]), border_radius=radius)
    return mask


class Renderer:
    def __init__(self, fonts: theme.FontPack) -> None:
        self.fonts = fonts
        self.backdrop = _build_stadium_backdrop(fonts)
        self.vp_mask = _rounded_mask(theme.VIEWPORT_RECT.size, 14)

    def _to_local(self, x: float, y: float) -> tuple[float, float]:
        px, py = theme.world_to_screen(x, y)
        return px - theme.VIEWPORT_RECT.left, py - theme.VIEWPORT_RECT.top

    def render(
        self,
        screen: pygame.Surface,
        snap: PreviewSnapshot,
        mc: MonteCarloResult,
        *,
        active_pdb: str,
        active_root: str,
        active_diff: str,
        active_reg: str,
        active_opt: str,
        show_ghost: bool,
        sliders: list[Slider],
        toggles: list[ToggleGroup],
        presets: list[Button],
        btn_mode: Button,
        btn_seed: Button,
        btn_sfx: Button,
        btn_help: Button,
        btn_menu: Button,
        btn_xg: Button,
        btn_coach: Button,
        btn_apply_coach: Button,
        btn_kick: Button,
        btn_shot: Button,
        btn_reset: Button,
        btn_modal_replay: Button | None = None,
        btn_modal_free: Button | None = None,
        coach_sugg: CoachSuggestion | None = None,
        mc_stale: bool = False,
        score: int = 0,
        quota_left: int = config.KICK_QUOTA,
        exp_mode: bool = False,
        ball_pos: tuple[float, float] | None = None,
        ball_vel: tuple[float, float] | None = None,
        ball_trail: list[tuple[float, float]] | None = None,
        ball_spin_angle: float = 0.0,
        kick_anim_t: float = 0.0,
        wall_jump_m: float = 0.0,
        keeper_cur_y: float = config.GOALKEEPER_INIT_Y,
        keeper_save_flash: float = 0.0,
        net_ripple_t: float = 0.0,
        banner_text: str = "",
        banner_sub: str = "",
        banner_color: tuple[int, int, int] = theme.ACCENT_GOAL,
        banner_alpha: float = 0.0,
        particles: list[dict] | None = None,
        shake: tuple[int, int] = (0, 0),
        toast: str = "",
        session_over: bool = False,
        session_stats: dict | None = None,
    ) -> None:
        screen.fill(theme.BG_APP)
        self._draw_topbar(screen, mc, mc_stale, score, quota_left, exp_mode, btn_mode, btn_seed, btn_sfx, btn_help, btn_menu)
        self._draw_viewport(
            screen,
            snap,
            mc,
            active_pdb=active_pdb,
            active_root=active_root,
            active_reg=active_reg,
            show_ghost=show_ghost,
            coach_sugg=coach_sugg,
            ball_pos=ball_pos,
            ball_vel=ball_vel,
            ball_trail=ball_trail or [],
            ball_spin_angle=ball_spin_angle,
            kick_anim_t=kick_anim_t,
            wall_jump_m=wall_jump_m,
            keeper_cur_y=keeper_cur_y,
            keeper_save_flash=keeper_save_flash,
            net_ripple_t=net_ripple_t,
            banner_text=banner_text,
            banner_sub=banner_sub,
            banner_color=banner_color,
            banner_alpha=banner_alpha,
            particles=particles or [],
            shake=shake,
            session_over=session_over,
            session_stats=session_stats or {"goals": 0, "top_bins": 0, "saves": 0, "walls": 0, "misses": 0},
            score=score,
            btn_modal_replay=btn_modal_replay,
            btn_modal_free=btn_modal_free,
        )
        self._draw_telemetry_strip(screen, snap, mc, mc_stale, active_pdb, active_root, active_diff, active_reg)
        self._draw_sidebar(
            screen,
            snap,
            sliders,
            toggles,
            presets,
            btn_xg,
            btn_coach,
            btn_apply_coach,
            btn_kick,
            btn_shot,
            btn_reset,
            coach_sugg,
            toast,
        )

    def _draw_topbar(
        self,
        screen: pygame.Surface,
        mc: MonteCarloResult,
        mc_stale: bool,
        score: int,
        quota_left: int,
        exp_mode: bool,
        btn_mode: Button,
        btn_seed: Button,
        btn_sfx: Button,
        btn_help: Button,
        btn_menu: Button,
    ) -> None:
        draw_card(screen, theme.TOPBAR_RECT, fill=theme.PANEL_BG, border=theme.PANEL_BORDER, radius=12)
        cx = theme.TOPBAR_RECT.left + 14
        cy = theme.TOPBAR_RECT.centery

        pygame.draw.rect(screen, theme.ACCENT_RK4, pygame.Rect(cx, cy - 14, 5, 28), border_radius=3)
        screen.blit(self.fonts.title.render("CURVE STRIKE", True, theme.TEXT_PRIMARY), (cx + 13, cy - 17))
        screen.blit(self.fonts.micro.render("Free-Kick Physics 2D", True, theme.TEXT_SECONDARY), (cx + 14, cy + 5))

        # Tombol kontrol cepat di topbar (Mode, Seed, Suara, Info, Menu)
        btn_mode.draw(screen, self.fonts)
        btn_seed.draw(screen, self.fonts)
        btn_sfx.draw(screen, self.fonts)
        btn_help.draw(screen, self.fonts)
        btn_menu.draw(screen, self.fonts)

        def kpi_pill(right_x: int, width: int, label: str, val: str, accent: tuple[int, int, int]) -> int:
            r = pygame.Rect(right_x - width, cy - 15, width, 30)
            pygame.draw.rect(screen, theme.PANEL_CARD, r, border_radius=8)
            pygame.draw.rect(screen, theme.PANEL_BORDER, r, width=1, border_radius=8)
            ls = self.fonts.micro.render(label, True, theme.TEXT_MUTED)
            vs = self.fonts.mono_b.render(val, True, accent)
            screen.blit(ls, (r.left + 9, r.centery - ls.get_height() // 2))
            screen.blit(vs, (r.right - vs.get_width() - 9, r.centery - vs.get_height() // 2))
            return r.left - 7

        rx = theme.TOPBAR_RECT.right - 10
        xg_lbl = "xG*" if mc_stale else "xG"
        xg_col = theme.TEXT_MUTED if mc_stale else theme.ACCENT_AMBER
        rx = kpi_pill(rx, 98, xg_lbl, f"{mc.xg * 100:4.1f}%", xg_col)
        q_str = "∞" if exp_mode else f"{quota_left}/{config.KICK_QUOTA}"
        rx = kpi_pill(rx, 88, "KUOTA", q_str, theme.TEXT_PRIMARY)
        kpi_pill(rx, 92, "SKOR", f"{score}", theme.ACCENT_GOAL)

    def _draw_viewport(
        self,
        screen: pygame.Surface,
        snap: PreviewSnapshot,
        mc: MonteCarloResult,
        *,
        active_pdb: str,
        active_root: str,
        active_reg: str,
        show_ghost: bool,
        coach_sugg: CoachSuggestion | None,
        ball_pos: tuple[float, float] | None,
        ball_vel: tuple[float, float] | None,
        ball_trail: list[tuple[float, float]],
        ball_spin_angle: float,
        kick_anim_t: float,
        wall_jump_m: float,
        keeper_cur_y: float,
        keeper_save_flash: float,
        net_ripple_t: float,
        banner_text: str,
        banner_sub: str,
        banner_color: tuple[int, int, int],
        banner_alpha: float,
        particles: list[dict],
        shake: tuple[int, int],
        session_over: bool,
        session_stats: dict,
        score: int,
        btn_modal_replay: Button | None = None,
        btn_modal_free: Button | None = None,
    ) -> None:
        w, h = theme.VIEWPORT_RECT.size
        vp = pygame.Surface((w, h), pygame.SRCALPHA)
        vp.blit(self.backdrop, (0, 0))
        ground_y = theme.GROUND_PY - theme.VIEWPORT_RECT.top

        # ── Garis ukur jarak & tinggi tipis ───────────────────────────────────
        for xm, lbl in [(0.0, "0 m"), (5.0, "5 m"), (config.WALL_X, "9,15 m"), (15.0, "15 m"), (config.GOAL_X, "20,0 m")]:
            lx, _ = self._to_local(xm, 0.0)
            col = (*theme.ACCENT_AMBER, 72) if xm == config.WALL_X else ((*theme.LINE_WHITE, 56) if xm == config.GOAL_X else (*theme.GRID_FAINT, 22))
            _draw_dashed_line(vp, col, (lx, 54), (lx, ground_y), dash=5, gap=6, width=1)
            ls = self.fonts.micro_b.render(
                lbl,
                True,
                theme.ACCENT_AMBER if xm == config.WALL_X else theme.TEXT_PRIMARY if xm == config.GOAL_X else theme.TEXT_MUTED,
            )
            vp.blit(ls, (lx - ls.get_width() // 2, ground_y + 10))

        for ym in (1, 2, 3, 4, 5):
            _, ly = self._to_local(0.0, ym)
            if 50 < ly < ground_y - 10:
                pygame.draw.line(vp, (*theme.GRID_FAINT, 18), (34, int(ly)), (w - 18, int(ly)), 1)
                ys = self.fonts.micro.render(f"{ym}m", True, theme.TEXT_MUTED)
                vp.blit(ys, (8, int(ly) - ys.get_height() // 2))

        # ── Heatmap Monte Carlo (M9) di sepanjang mulut gawang ────────────────
        self._draw_mc_heatmap(vp, mc)

        # ── Gawang 3D-perspektif + jaring bergoyang saat gol ──────────────────
        self._draw_goal(vp, ground_y, net_ripple_t)

        # ── Penendang (#10) + indikator bidikan (sudut θ, daya v0, spin s) ───
        self._draw_kicker(vp, ground_y, kick_anim_t)
        if ball_pos is None:
            self._draw_aim_widget(vp, snap)

        # ── Pagar betis 3 pemain bergaya 2.5D (lompat saat bola mendekat) ────
        self._draw_wall(vp, ground_y, wall_jump_m)

        # ── Radar sensor (M8) + Kiper AI beranimasi ──────────────────────────
        self._draw_keeper_and_radar(vp, snap, active_reg, keeper_cur_y, keeper_save_flash, ground_y)

        # ── Kurva saran AI Coach (M10, amber putus-putus halus) ──────────────
        if coach_sugg and len(coach_sugg.curve_pts) >= 2:
            c_pts = [self._to_local(x, y) for x, y in coach_sugg.curve_pts if 0.0 <= y <= 6.2]
            if len(c_pts) >= 2:
                cl = pygame.Surface((w, h), pygame.SRCALPHA)
                _draw_dashed_polyline(cl, (*theme.ACCENT_AMBER, 195), c_pts, dash=6, gap=6, width=2)
                vp.blit(cl, (0, 0))

        # ── Kurva lintasan Euler & RK4 (solver aktif selalu paling terang!) ──
        e_is_primary = active_pdb == "Euler"
        if show_ghost or e_is_primary:
            e_local = [self._to_local(x, y) for x, y in snap.euler_pts]
            if len(e_local) >= 2:
                el = pygame.Surface((w, h), pygame.SRCALPHA)
                if e_is_primary:
                    pygame.draw.lines(el, (*theme.ACCENT_EULER, 55), False, [(int(p[0]), int(p[1])) for p in e_local], 8)
                    pygame.draw.lines(el, (*theme.ACCENT_EULER, 245), False, [(int(p[0]), int(p[1])) for p in e_local], 3)
                else:
                    _draw_dashed_polyline(el, (*theme.ACCENT_EULER, 62), e_local, dash=9, gap=7, width=5)
                    _draw_dashed_polyline(el, (*theme.ACCENT_EULER, 210), e_local, dash=9, gap=7, width=2)
                for idx in range(0, len(e_local), 3):
                    pygame.draw.circle(el, (*theme.ACCENT_EULER, 230 if e_is_primary else 185), (int(e_local[idx][0]), int(e_local[idx][1])), 3)
                vp.blit(el, (0, 0))

        if show_ghost or not e_is_primary:
            r_local = [self._to_local(x, y) for x, y in snap.lagrange_curve if 0.0 <= y <= 6.2 and x <= config.GOAL_X + 0.6]
            if len(r_local) >= 2:
                rl = pygame.Surface((w, h), pygame.SRCALPHA)
                if not e_is_primary:
                    pygame.draw.lines(rl, (*theme.ACCENT_RK4, 52), False, [(int(p[0]), int(p[1])) for p in r_local], 8)
                    pygame.draw.aalines(rl, (*theme.ACCENT_RK4, 250), False, r_local)
                    pygame.draw.lines(rl, (*theme.ACCENT_RK4, 235), False, [(int(p[0]), int(p[1])) for p in r_local], 2)
                else:
                    _draw_dashed_polyline(rl, (*theme.ACCENT_RK4, 165), r_local, dash=7, gap=6, width=2)
                for idx in range(0, len(snap.rk4_pts), 3):
                    px, py = self._to_local(*snap.rk4_pts[idx])
                    pygame.draw.circle(rl, (*theme.ACCENT_RK4, 240 if not e_is_primary else 155), (int(px), int(py)), 3)
                vp.blit(rl, (0, 0))

        # ── Penanda titik potong eksak Modul 3 (zero-crossing di langit bersih) ─
        root_map = {
            "Bis": (snap.bis_t, snap.bis_iters),
            "Sec": (snap.sec_t, snap.sec_iters),
            "Newt": (snap.newt_t, snap.newt_iters),
        }
        rt_val, rt_it = root_map.get(active_root, (snap.sec_t, snap.sec_iters))
        if snap.cross_y is not None and rt_val is not None:
            cx, cy = self._to_local(snap.cross_x, snap.cross_y)
            c_col = theme.ACCENT_EULER if snap.cross_x == config.WALL_X else theme.ACCENT_RK4
            pygame.draw.circle(vp, c_col, (int(cx), int(cy)), 7, 2)
            pygame.draw.line(vp, theme.TEXT_PRIMARY, (int(cx) - 10, int(cy)), (int(cx) + 10, int(cy)), 1)
            pygame.draw.line(vp, theme.TEXT_PRIMARY, (int(cx), int(cy) - 10), (int(cx), int(cy) + 10), 1)
            tag_s = self.fonts.mono_sm.render(f"t* = {rt_val:.3f}s ({active_root}: {rt_it} it)", True, theme.TEXT_PRIMARY)
            # Tempatkan callout di ruang langit kosong agar tidak pernah memotong badan kiper atau pagar
            if snap.cross_x == config.GOAL_X:
                anchor_x, anchor_y = self._to_local(14.5, 4.10)
                tx = int(anchor_x - tag_s.get_width() // 2)
                ty = int(anchor_y)
            else:
                anchor_x, anchor_y = self._to_local(12.2, 3.65)
                tx = int(anchor_x)
                ty = int(anchor_y)
            tr = pygame.Rect(tx, max(48, ty), tag_s.get_width() + 16, 22)
            link_x = tr.right - 12 if tr.centerx < cx else tr.left + 12
            link_y = tr.bottom
            ll = pygame.Surface((w, h), pygame.SRCALPHA)
            _draw_dashed_line(ll, (*c_col, 150), (link_x, link_y), (cx, cy), dash=4, gap=4, width=1)
            vp.blit(ll, (0, 0))
            pygame.draw.rect(vp, (10, 18, 34, 240), tr, border_radius=6)
            pygame.draw.rect(vp, c_col, tr, width=1, border_radius=6)
            vp.blit(tag_s, (tr.left + 8, tr.centery - tag_s.get_height() // 2))

        # ── Jejak komet bola saat meluncur + bola detail ─────────────────────
        if len(ball_trail) >= 2:
            tl = pygame.Surface((w, h), pygame.SRCALPHA)
            col_tr = theme.ACCENT_EULER if active_pdb == "Euler" else theme.ACCENT_RK4
            n_tr = len(ball_trail)
            for idx in range(n_tr):
                frac = (idx + 1) / n_tr
                px, py = self._to_local(*ball_trail[idx])
                pygame.draw.circle(tl, (*col_tr, int(135 * frac * frac)), (int(px), int(py)), max(2, int(8 * frac)))
            vp.blit(tl, (0, 0))

        bx_w, by_w = ball_pos if ball_pos is not None else (config.KICK_X, config.KICK_Y)
        self._draw_ball(vp, bx_w, by_w, snap.spin, ball_spin_angle, ground_y, ball_vel)

        # ── Partikel gol / benturan ───────────────────────────────────────────
        for p in particles:
            a = max(0, min(255, int(255 * p["life"])))
            pygame.draw.circle(vp, (*p["color"], a), (int(p["x"]), int(p["y"])), max(1, int(p["r"])))

        # ── Legend kiri atas & status pratinjau kanan atas ───────────────────
        self._draw_legend(vp, coach_sugg is not None)
        self._draw_outcome_badge(vp, snap, active_pdb, active_reg)

        # ── Broadcast Outcome Banner saat tendangan selesai ──────────────────
        if banner_alpha > 0.02 and banner_text and not session_over:
            self._draw_broadcast_banner(vp, banner_text, banner_sub, banner_color, banner_alpha)

        # ── Layar Hasil Akhir (saat kuota 5 habis di Mode Normal) ────────────
        if session_over:
            self._draw_session_summary(vp, score, session_stats, btn_modal_replay, btn_modal_free)

        note_s = self.fonts.micro.render("Skala Y diperbesar untuk kejelasan galat (lihat sumbu 1m–5m)", True, theme.TEXT_SECONDARY)
        vp.blit(note_s, (w - note_s.get_width() - 14, h - 18))

        vp.blit(self.vp_mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        screen.blit(vp, (theme.VIEWPORT_RECT.left + shake[0], theme.VIEWPORT_RECT.top + shake[1]))
        pygame.draw.rect(screen, theme.PANEL_BORDER, theme.VIEWPORT_RECT, width=1, border_radius=14)

    def _draw_kicker(self, vp: pygame.Surface, ground_y: float, kick_anim_t: float) -> None:
        """Siluet pemain penendang (#10) dengan animasi ayunan tendangan."""
        kx, _ = self._to_local(config.KICK_X - 0.58, 0.0)
        # Bayangan
        sh = pygame.Surface((42, 10), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 110), (0, 0, 42, 10))
        vp.blit(sh, (int(kx) - 21, int(ground_y) - 4))

        # Fase ayunan kaki: 0 = siap, 0..1 = follow-through tendang ke kanan
        swing = math.sin(min(1.0, kick_anim_t * 3.5) * math.pi) if kick_anim_t > 0 else 0.0
        hip = (int(kx), int(ground_y) - 52)
        shoulder = (int(kx) + int(6 * swing), int(ground_y) - 86)
        head = (shoulder[0] + 2, shoulder[1] - 12)

        # Kaki tumpu (kiri)
        l_knee = (hip[0] - 4, hip[1] + 22)
        l_foot = (hip[0] - 8, int(ground_y) - 2)
        pygame.draw.line(vp, (224, 190, 162), hip, l_knee, 6)
        pygame.draw.line(vp, (240, 248, 255), l_knee, l_foot, 5)
        pygame.draw.ellipse(vp, (0, 210, 240), (l_foot[0] - 4, l_foot[1] - 4, 14, 6))

        # Kaki penendang (kanan — mengayun ke depan saat kick_anim_t > 0)
        r_knee = (int(hip[0] - 12 + 30 * swing), int(hip[1] + 20 - 8 * swing))
        r_foot = (int(hip[0] - 20 + 50 * swing), int(ground_y - 6 - 16 * swing))
        pygame.draw.line(vp, (232, 198, 170), hip, r_knee, 6)
        pygame.draw.line(vp, (240, 248, 255), r_knee, r_foot, 5)
        pygame.draw.ellipse(vp, (0, 229, 255), (r_foot[0] - 4, r_foot[1] - 4, 15, 6))

        # Celana & jersey cyan-navy #10
        pygame.draw.polygon(vp, (15, 28, 52), [(hip[0] - 9, hip[1] - 6), (hip[0] + 10, hip[1] - 6), (hip[0] + 12, hip[1] + 10), (hip[0] - 10, hip[1] + 10)])
        torso_pts = [(shoulder[0] - 10, shoulder[1]), (shoulder[0] + 10, shoulder[1] + 2), (hip[0] + 9, hip[1] - 4), (hip[0] - 9, hip[1] - 4)]
        pygame.draw.polygon(vp, (14, 116, 144), torso_pts)
        pygame.draw.polygon(vp, (56, 224, 248), torso_pts, 1)
        num = self.fonts.micro_b.render("10", True, (240, 252, 255))
        vp.blit(num, (shoulder[0] - num.get_width() // 2, shoulder[1] + 8))

        # Lengan penyeimbang
        pygame.draw.line(vp, (14, 116, 144), (shoulder[0] - 7, shoulder[1] + 5), (shoulder[0] - 19, shoulder[1] + 22 - int(8 * swing)), 5)
        pygame.draw.line(vp, (14, 116, 144), (shoulder[0] + 7, shoulder[1] + 5), (shoulder[0] + 18, shoulder[1] + 18 + int(6 * swing)), 5)

        # Kepala & rambut
        pygame.draw.circle(vp, (232, 198, 170), head, 8)
        pygame.draw.circle(vp, (26, 30, 42), (head[0] - 1, head[1] - 3), 7, draw_top_left=True, draw_top_right=True)

    def _draw_aim_widget(self, vp: pygame.Surface, snap: PreviewSnapshot) -> None:
        """Indikator sudut elevasi θ, vektor daya v0, dan arah spin di sekitar bola."""
        bx, by = self._to_local(config.KICK_X, config.KICK_Y)
        th_rad = math.radians(snap.theta_deg)
        length = 34 + (snap.v0 - 16.0) / 16.0 * 44
        ex = bx + math.cos(th_rad) * length
        ey = by - math.sin(th_rad) * length

        # Sektor sudut transparan
        wedge = pygame.Surface(vp.get_size(), pygame.SRCALPHA)
        pts = [(bx, by)]
        for k in range(13):
            a = th_rad * (k / 12.0)
            pts.append((bx + math.cos(a) * 38, by - math.sin(a) * 38))
        pygame.draw.polygon(wedge, (*theme.ACCENT_RK4, 42), pts)
        pygame.draw.line(wedge, (*theme.TEXT_SECONDARY, 120), (bx, by), (bx + 42, by), 1)
        vp.blit(wedge, (0, 0))

        # Panah daya v0
        pygame.draw.line(vp, theme.ACCENT_RK4, (int(bx), int(by)), (int(ex), int(ey)), 2)
        ux, uy = math.cos(th_rad), -math.sin(th_rad)
        head_pts = [
            (ex, ey),
            (ex - ux * 8 - uy * 4, ey - uy * 8 + ux * 4),
            (ex - ux * 8 + uy * 4, ey - uy * 8 - ux * 4),
        ]
        pygame.draw.polygon(vp, theme.ACCENT_RK4, head_pts)
        th_lbl = self.fonts.mono_sm.render(f"{snap.theta_deg:.1f}°", True, theme.ACCENT_RK4)
        pill_r = pygame.Rect(int(bx) + 38, int(by) - 13, th_lbl.get_width() + 10, 18)
        pygame.draw.rect(vp, (9, 17, 32), pill_r, border_radius=5)
        pygame.draw.rect(vp, (22, 110, 130), pill_r, width=1, border_radius=5)
        vp.blit(th_lbl, (pill_r.left + 5, pill_r.centery - th_lbl.get_height() // 2))

    def _draw_mc_heatmap(self, vp: pygame.Surface, mc: MonteCarloResult) -> None:
        if not mc.goal_ys:
            return
        bins = 22
        y_lo, y_hi = 0.0, 2.8
        counts = [0] * bins
        for y in mc.goal_ys:
            bi = int((y - y_lo) / (y_hi - y_lo) * bins)
            if 0 <= bi < bins:
                counts[bi] += 1
        max_c = max(counts) or 1
        gx, _ = self._to_local(config.GOAL_X, 0.0)
        bar_h_px = ((y_hi - y_lo) / bins) * theme.SCALE_Y
        hm = pygame.Surface(vp.get_size(), pygame.SRCALPHA)
        for bi, c in enumerate(counts):
            if c == 0:
                continue
            y_bot = y_lo + bi * (y_hi - y_lo) / bins
            _, py_top = self._to_local(config.GOAL_X, y_bot + (y_hi - y_lo) / bins)
            intensity = c / max_c
            bw = int(6 + 28 * intensity)
            in_goal = config.GOAL_MIN_Y <= y_bot + 0.05 <= config.GOAL_MAX_Y
            col = (*theme.ACCENT_GOAL, int(65 + 150 * intensity)) if in_goal else (*theme.ACCENT_EULER, int(55 + 125 * intensity))
            pygame.draw.rect(hm, col, (int(gx) + 3, int(py_top), bw, max(2, int(bar_h_px) - 1)), border_radius=2)
        vp.blit(hm, (0, 0))

    def _draw_goal(self, vp: pygame.Surface, ground_y: float, net_ripple_t: float) -> None:
        gx, gy_bar = self._to_local(config.GOAL_X, config.CROSSBAR_HEIGHT)
        gx_back_top = gx + 44
        gx_back_bot = gx + 54
        ripple = math.sin(net_ripple_t * 28.0) * 6.0 * max(0.0, 1.0 - net_ripple_t * 1.4) if net_ripple_t > 0 else 0.0

        # Zona bonus top bins (1,70 – 2,33 m)
        _, tb_top = self._to_local(config.GOAL_X, config.GOAL_MAX_Y)
        _, tb_bot = self._to_local(config.GOAL_X, config.TOP_BINS_MIN_Y)
        tb_surf = pygame.Surface(vp.get_size(), pygame.SRCALPHA)
        pygame.draw.rect(tb_surf, (*theme.ACCENT_GOAL, 26), (int(gx) + 2, int(tb_top), int(gx_back_top - gx), int(tb_bot - tb_top)))
        vp.blit(tb_surf, (0, 0))

        # Jaring gawang 3D-perspektif (melengkung lembut saat ripple)
        net_surf = pygame.Surface(vp.get_size(), pygame.SRCALPHA)
        net_col = (225, 240, 248, 56)
        rows = 14
        for r in range(rows + 1):
            t = r / rows
            y = gy_bar + t * (ground_y - gy_bar)
            x_back = gx_back_top + t * (gx_back_bot - gx_back_top) + ripple * math.sin(t * math.pi)
            pygame.draw.line(net_surf, net_col, (int(gx), int(y)), (int(x_back), int(y)), 1)
        cols = 5
        for c in range(1, cols + 1):
            u = c / cols
            pts_c = []
            for r in range(rows + 1):
                t = r / rows
                y = gy_bar + t * (ground_y - gy_bar)
                xb = gx_back_top + t * (gx_back_bot - gx_back_top) + ripple * math.sin(t * math.pi)
                pts_c.append((gx + u * (xb - gx), y))
            pygame.draw.lines(net_surf, net_col, False, [(int(p[0]), int(p[1])) for p in pts_c], 1)

        # Rangka belakang gawang
        pygame.draw.line(net_surf, (190, 215, 230, 150), (int(gx), int(gy_bar)), (int(gx_back_top), int(gy_bar) + 4), 2)
        pygame.draw.line(net_surf, (190, 215, 230, 150), (int(gx_back_top), int(gy_bar) + 4), (int(gx_back_bot), int(ground_y)), 2)
        pygame.draw.line(net_surf, (190, 215, 230, 120), (int(gx), int(ground_y)), (int(gx_back_bot), int(ground_y)), 2)
        vp.blit(net_surf, (0, 0))

        # Tiang & mistar depan putih terang + shadow depth
        pygame.draw.line(vp, (148, 163, 184), (int(gx) + 2, int(gy_bar)), (int(gx) + 2, int(ground_y)), 2)
        pygame.draw.line(vp, (255, 255, 255), (int(gx), int(gy_bar)), (int(gx), int(ground_y)), 4)
        pygame.draw.circle(vp, (255, 255, 255), (int(gx), int(gy_bar)), 3)

        lbl = self.fonts.micro_b.render("Mistar 2,44 m", True, theme.TEXT_PRIMARY)
        vp.blit(lbl, (int(gx) + 8, int(gy_bar) - 24))
        t_lbl = self.fonts.micro_b.render("Top Bins", True, (110, 231, 183))
        vp.blit(t_lbl, (int(gx_back_bot) + 5, int((tb_top + tb_bot) // 2 - t_lbl.get_height() // 2)))

    def _draw_wall(self, vp: pygame.Surface, ground_y: float, wall_jump_m: float) -> None:
        """3 pemain pagar betis bergaya 2.5D dengan nomor punggung, lengan terlipat, & lompatan."""
        wx, wy_top_base = self._to_local(config.WALL_X, config.WALL_HEIGHT)
        jump_px = wall_jump_m * theme.SCALE_Y
        wy_top = wy_top_base - jump_px
        feet_y = ground_y - jump_px

        # Bayangan di rumput
        sh_a = int(115 * max(0.45, 1.0 - wall_jump_m * 1.1))
        sh = pygame.Surface((74, 13), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, sh_a), (0, 0, 74, 13))
        vp.blit(sh, (int(wx) - 37, int(ground_y) - 5))

        player_h = ground_y - wy_top_base  # ~128 px
        specs = [
            (-16, (132, 34, 58), (222, 188, 160), (24, 24, 34), "4"),
            (16, (148, 38, 64), (206, 168, 138), (36, 26, 20), "6"),
            (0, (176, 44, 74), (234, 200, 174), (20, 24, 38), "5"),  # Tengah paling depan
        ]
        for off, jersey, skin, hair, num in specs:
            px = int(wx) + off
            head_y = int(wy_top + 9)
            sh_y = head_y + 11
            hip_y = sh_y + int(player_h * 0.36)
            knee_y = hip_y + int(player_h * 0.24)

            # Kaki, kaus kaki putih, & sepatu
            for sx in (-4, 4):
                pygame.draw.line(vp, skin, (px + sx, hip_y + 8), (px + sx, knee_y + 6), 5)
                pygame.draw.line(vp, (236, 242, 248), (px + sx, knee_y + 6), (px + sx, int(feet_y) - 2), 4)
                pygame.draw.ellipse(vp, (20, 26, 38), (px + sx - 4, int(feet_y) - 4, 9, 5))

            # Celana pendek gelap
            pygame.draw.rect(vp, (22, 28, 46), (px - 8, hip_y - 2, 16, 16), border_radius=3)

            # Badan jersey (bahu agak lebih lebar dari pinggang)
            torso = [(px - 10, sh_y), (px + 10, sh_y), (px + 8, hip_y + 1), (px - 8, hip_y + 1)]
            pygame.draw.polygon(vp, jersey, torso)
            pygame.draw.polygon(vp, (251, 182, 206), torso, 1)
            # Kerah V
            pygame.draw.polygon(vp, (245, 248, 255), [(px - 3, sh_y), (px + 3, sh_y), (px, sh_y + 5)])
            # Lengan terlipat di depan dada (pose khas pagar betis!)
            pygame.draw.line(vp, jersey, (px - 9, sh_y + 4), (px - 10, sh_y + 20), 4)
            pygame.draw.line(vp, jersey, (px + 9, sh_y + 4), (px + 10, sh_y + 20), 4)
            pygame.draw.line(vp, skin, (px - 9, sh_y + 20), (px + 6, sh_y + 24), 4)
            pygame.draw.line(vp, skin, (px + 9, sh_y + 20), (px - 6, sh_y + 24), 4)
            # Nomor dada kecil
            ns = self.fonts.micro_b.render(num, True, (255, 240, 245))
            vp.blit(ns, (px - ns.get_width() // 2, sh_y + 7))

            # Kepala & rambut
            pygame.draw.circle(vp, skin, (px, head_y), 8)
            pygame.draw.circle(vp, hair, (px, head_y - 2), 7, draw_top_left=True, draw_top_right=True)

        # Garis batas tinggi pagar (1,95 m)
        _draw_dashed_line(vp, theme.ACCENT_AMBER, (wx - 28, wy_top_base), (wx + 28, wy_top_base), dash=4, gap=4, width=2)
        hl = self.fonts.micro_b.render("Pagar 1,95 m", True, theme.ACCENT_AMBER)
        vp.blit(hl, (int(wx) - hl.get_width() // 2, int(wy_top) - 18))

    def _draw_keeper_and_radar(
        self,
        vp: pygame.Surface,
        snap: PreviewSnapshot,
        active_reg: str,
        keeper_cur_y: float,
        keeper_save_flash: float,
        ground_y: float,
    ) -> None:
        # 10 titik sensor radar awal (Modul 8)
        for rx, ry in snap.radar_pts:
            px, py = self._to_local(rx, ry)
            pygame.draw.circle(vp, (251, 191, 36), (int(px), int(py)), 5, 2)
            pygame.draw.circle(vp, (15, 23, 42), (int(px), int(py)), 2)

        # Garis tren regresi Linear vs Orde 2 (berhenti rapi sebelum badan kiper)
        pred_y = snap.lin_pred_y if active_reg == "Linear" else snap.quad_pred_y
        reg_col = theme.ACCENT_EULER if active_reg == "Linear" else theme.ACCENT_GOAL
        curve_pts = []
        x_stop = config.GOALKEEPER_X - 0.55
        for k in range(30):
            xw = x_stop * (k / 29.0)
            yw = (
                snap.lin_coeffs[0] + snap.lin_coeffs[1] * xw
                if active_reg == "Linear"
                else snap.quad_coeffs[0] + snap.quad_coeffs[1] * xw + snap.quad_coeffs[2] * xw * xw
            )
            px, py = self._to_local(xw, yw)
            if 44 <= py <= ground_y + 4:
                curve_pts.append((px, py))
        if len(curve_pts) >= 2:
            rl_reg = pygame.Surface(vp.get_size(), pygame.SRCALPHA)
            _draw_dashed_polyline(rl_reg, (*reg_col, 130), curve_pts, dash=4, gap=6, width=2)
            vp.blit(rl_reg, (0, 0))

        # Kiper AI di x = 19,2 m (melompat menuju keeper_cur_y dengan proporsi manusiawi)
        gk_x, _ = self._to_local(config.GOALKEEPER_X, 0.0)
        gk_y_clamped = max(0.45, min(2.48, keeper_cur_y))
        _, hand_y = self._to_local(config.GOALKEEPER_X, gk_y_clamped)

        # Hitung posisi kepala/bahu/pinggul/kaki agar tinggi tubuh selalu konsisten (~118 px)
        reach_up = 26
        head_y = min(ground_y - 102, hand_y + reach_up)
        shoulder_y = head_y + 12
        hip_y = shoulder_y + 34
        feet_y = min(ground_y - 1, hip_y + 44)
        airborne = max(0.0, (ground_y - feet_y) / 60.0)

        # Bayangan kiper
        sh_scale = max(0.42, 1.0 - airborne * 0.48)
        sw = int(38 * sh_scale)
        sh = pygame.Surface((max(10, sw), 9), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, int(115 * sh_scale)), (0, 0, max(10, sw), 9))
        vp.blit(sh, (int(gk_x) - sw // 2, int(ground_y) - 4))

        # Bracket jangkauan tepisan (±0,36 m di sekitar tangan)
        reach_px = int(0.36 * theme.SCALE_Y)
        bx_r = int(gk_x) + 19
        pygame.draw.line(vp, (*reg_col, 155), (bx_r, int(hand_y) - reach_px), (bx_r, int(hand_y) + reach_px), 2)
        pygame.draw.line(vp, (*reg_col, 155), (bx_r - 4, int(hand_y) - reach_px), (bx_r + 4, int(hand_y) - reach_px), 2)
        pygame.draw.line(vp, (*reg_col, 155), (bx_r - 4, int(hand_y) + reach_px), (bx_r + 4, int(hand_y) + reach_px), 2)

        # Warna jersey kiper (oranye saat Linear / hijau zamrud saat Orde 2)
        jersey = (234, 88, 12) if active_reg == "Linear" else (16, 185, 129)
        trim = (254, 215, 170) if active_reg == "Linear" else (167, 243, 208)

        # Kaki, kaus kaki cerah, & sepatu (tetap kontras terhadap latar gelap saat melompat!)
        bend = 8 if airborne > 0.08 else 2
        for side in (-1, 1):
            hip_pt = (int(gk_x) + side * 5, int(hip_y) + 5)
            kn_pt = (int(gk_x) + side * (7 + bend), int(hip_y) + 23)
            ft_pt = (int(gk_x) + side * 6, int(feet_y) - 2)
            pygame.draw.line(vp, (226, 192, 166), hip_pt, kn_pt, 5)
            pygame.draw.line(vp, (232, 246, 242), kn_pt, ft_pt, 5)
            pygame.draw.ellipse(vp, jersey, (ft_pt[0] - 5, ft_pt[1] - 3, 11, 5))

        # Celana & jersey kiper (outline tipis agar siluet terbaca jelas)
        pygame.draw.rect(vp, (34, 50, 78), (int(gk_x) - 9, int(hip_y) - 5, 18, 14), border_radius=3)
        pygame.draw.rect(vp, (100, 124, 158), (int(gk_x) - 9, int(hip_y) - 5, 18, 14), width=1, border_radius=3)
        torso = [(int(gk_x) - 10, int(shoulder_y)), (int(gk_x) + 10, int(shoulder_y)), (int(gk_x) + 8, int(hip_y) - 2), (int(gk_x) - 8, int(hip_y) - 2)]
        pygame.draw.polygon(vp, jersey, torso)
        pygame.draw.polygon(vp, trim, torso, 1)
        g_num = self.fonts.micro_b.render("1", True, (255, 255, 255))
        vp.blit(g_num, (int(gk_x) - g_num.get_width() // 2, int(shoulder_y) + 8))

        # Lengan & sarung tangan kiper mengarah ke tinggi prediksi
        for side in (-1, 1):
            pygame.draw.line(vp, jersey, (int(gk_x) + side * 9, int(shoulder_y) + 4), (int(gk_x) + side * 14, int(hand_y) + 3), 5)
            pygame.draw.circle(vp, (254, 249, 195), (int(gk_x) + side * 14, int(hand_y) + 1), 5)
            pygame.draw.circle(vp, (30, 41, 59), (int(gk_x) + side * 14, int(hand_y) + 1), 5, 1)

        # Kepala & rambut
        pygame.draw.circle(vp, (232, 199, 173), (int(gk_x), int(head_y)), 8)
        pygame.draw.circle(vp, (28, 34, 48), (int(gk_x), int(head_y) - 2), 7, draw_top_left=True, draw_top_right=True)

        # Kilatan tepisan jika kiper menepis bola
        if keeper_save_flash > 0.02:
            fl = pygame.Surface(vp.get_size(), pygame.SRCALPHA)
            r_fl = int(14 + (1.0 - keeper_save_flash) * 34)
            pygame.draw.circle(fl, (*theme.ACCENT_GOAL, int(210 * keeper_save_flash)), (int(gk_x), int(hand_y)), r_fl, 3)
            vp.blit(fl, (0, 0))

        # Label peringatan bila prediksi Linear melambung keluar jangkauan mistar
        if pred_y > 3.2:
            lbl = self.fonts.micro_b.render(f"[!] ŷ {active_reg}: {pred_y:.2f} m (meleset!)", True, theme.ACCENT_EULER)
            box = pygame.Rect(int(gk_x) - lbl.get_width() - 22, 62, lbl.get_width() + 16, 22)
            pygame.draw.rect(vp, (44, 14, 24), box, border_radius=6)
            pygame.draw.rect(vp, theme.ACCENT_EULER, box, width=1, border_radius=6)
            vp.blit(lbl, (box.left + 8, box.centery - lbl.get_height() // 2))

    def _draw_ball(
        self,
        vp: pygame.Surface,
        bx_w: float,
        by_w: float,
        spin: float,
        spin_angle: float,
        ground_y: float,
        ball_vel: tuple[float, float] | None,
    ) -> None:
        bx, by = self._to_local(bx_w, by_w)
        h_frac = max(0.22, 1.0 - by_w / 5.5)
        sh_w = int(22 * h_frac)
        sh = pygame.Surface((max(4, sh_w), 7), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, int(125 * h_frac)), (0, 0, max(4, sh_w), 7))
        vp.blit(sh, (int(bx - sh_w // 2), int(ground_y) - 3))

        # Panah vektor kecepatan saat terbang (visualisasi Modul 6)
        if ball_vel is not None:
            vx, vy = ball_vel
            spd = math.hypot(vx, vy)
            if spd > 1.0:
                scale = 2.0
                ex = bx + vx * scale
                ey = by - vy * scale
                pygame.draw.line(vp, theme.ACCENT_SKY, (int(bx), int(by)), (int(ex), int(ey)), 2)

        # Halo halus
        gl = pygame.Surface((44, 44), pygame.SRCALPHA)
        pygame.draw.circle(gl, (*theme.ACCENT_RK4, 48), (22, 22), 16)
        vp.blit(gl, (int(bx) - 22, int(by) - 22))

        # Bola sepak bergaya pentagon berputar
        r_px = 10
        pygame.draw.circle(vp, (248, 250, 252), (int(bx), int(by)), r_px)
        # Bayangan bawah bola untuk efek 3D
        pygame.draw.circle(vp, (203, 213, 225), (int(bx) + 1, int(by) + 2), r_px - 2)
        pygame.draw.circle(vp, (255, 255, 255), (int(bx) - 2, int(by) - 2), r_px - 4)
        # Panel pentagon tengah & 3 tepi yang ikut berputar
        pygame.draw.circle(vp, (26, 36, 56), (int(bx), int(by)), 3)
        for k in range(4):
            ang = spin_angle + k * (math.pi / 2.0)
            px = int(bx + math.cos(ang) * 6.5)
            py = int(by + math.sin(ang) * 6.5)
            pygame.draw.circle(vp, (26, 36, 56), (px, py), 2)
        pygame.draw.circle(vp, (30, 41, 59), (int(bx), int(by)), r_px, 1)

        if abs(spin) >= 1.0:
            arc_r = pygame.Rect(int(bx) - 16, int(by) - 16, 32, 32)
            col = theme.ACCENT_AMBER if spin > 0 else theme.ACCENT_VIOLET
            pygame.draw.arc(vp, col, arc_r, -0.4 if spin > 0 else 2.2, 1.4 if spin > 0 else 4.0, 2)

    def _draw_legend(self, vp: pygame.Surface, has_coach: bool) -> None:
        items = [
            ("line", theme.ACCENT_RK4, "RK4 (M7)"),
            ("dash", theme.ACCENT_EULER, "Euler (M7)"),
            ("ring", (251, 191, 36), "Sensor (M8)"),
            ("bar", theme.ACCENT_GOAL, "xG (M9)"),
        ]
        if has_coach:
            items.append(("dash", theme.ACCENT_AMBER, "Coach (M10)"))
        rendered = [(k, c, self.fonts.micro.render(t, True, theme.TEXT_PRIMARY)) for k, c, t in items]
        total_w = 22 + sum(19 + ts.get_width() + 12 for _, _, ts in rendered) - 12
        leg = pygame.Rect(14, 10, total_w, 26)
        bg = pygame.Surface(leg.size, pygame.SRCALPHA)
        pygame.draw.rect(bg, (8, 15, 29, 215), bg.get_rect(), border_radius=8)
        pygame.draw.rect(bg, (*theme.PANEL_BORDER, 220), bg.get_rect(), width=1, border_radius=8)
        vp.blit(bg, leg.topleft)

        x = leg.left + 11
        cy = leg.centery
        for kind, col, ts in rendered:
            if kind == "line":
                pygame.draw.line(vp, col, (x, cy), (x + 14, cy), 3)
            elif kind == "dash":
                pygame.draw.line(vp, col, (x, cy), (x + 5, cy), 2)
                pygame.draw.line(vp, col, (x + 9, cy), (x + 14, cy), 2)
            elif kind == "ring":
                pygame.draw.circle(vp, col, (x + 7, cy), 4, 2)
            else:
                pygame.draw.rect(vp, col, (x + 2, cy - 4, 10, 8), border_radius=2)
            vp.blit(ts, (x + 19, cy - ts.get_height() // 2))
            x += 19 + ts.get_width() + 12

    def _draw_outcome_badge(self, vp: pygame.Surface, snap: PreviewSnapshot, active_pdb: str, active_reg: str) -> None:
        pred_gk = snap.lin_pred_y if active_reg == "Linear" else snap.quad_pred_y
        if active_pdb == "Euler":
            out = classify_outcome(snap.euler_wall_y, snap.euler_goal_y, snap.euler_gk_y, pred_gk, snap.speed_kmh_goal)
        else:
            out = classify_outcome(snap.rk4_wall_y, snap.rk4_goal_y, snap.rk4_gk_y, pred_gk, snap.speed_kmh_goal)

        is_goal = "GOL" in out
        is_save = "KIPER" in out
        col = theme.ACCENT_GOAL if is_goal else (theme.ACCENT_AMBER if is_save else theme.ACCENT_EULER)
        bg_c = (12, 42, 28) if is_goal else ((48, 34, 12) if is_save else (46, 18, 28))
        txt = f"PRATINJAU {active_pdb.upper()}: {out}"
        ts = self.fonts.micro_b.render(txt, True, col)
        r = pygame.Rect(vp.get_width() - ts.get_width() - 32, 10, ts.get_width() + 18, 26)
        pygame.draw.rect(vp, bg_c, r, border_radius=8)
        pygame.draw.rect(vp, col, r, width=1, border_radius=8)
        vp.blit(ts, (r.left + 9, r.centery - ts.get_height() // 2))

    def _draw_broadcast_banner(
        self,
        vp: pygame.Surface,
        title: str,
        sub: str,
        color: tuple[int, int, int],
        alpha: float,
    ) -> None:
        bw, bh = 360, 62
        surf = pygame.Surface((bw, bh), pygame.SRCALPHA)
        a = int(235 * alpha)
        pygame.draw.rect(surf, (10, 18, 34, a), (0, 0, bw, bh), border_radius=12)
        pygame.draw.rect(surf, (*color, int(255 * alpha)), (0, 0, bw, bh), width=2, border_radius=12)
        pygame.draw.rect(surf, (*color, int(255 * alpha)), (0, 10, 6, bh - 20), border_radius=3)
        ts = self.fonts.banner.render(title, True, color)
        ss = self.fonts.small.render(sub, True, theme.TEXT_PRIMARY)
        ts.set_alpha(int(255 * alpha))
        ss.set_alpha(int(255 * alpha))
        surf.blit(ts, (bw // 2 - ts.get_width() // 2, 8))
        surf.blit(ss, (bw // 2 - ss.get_width() // 2, 39))
        vp.blit(surf, (vp.get_width() // 2 - bw // 2, 54))

    def _draw_session_summary(
        self,
        vp: pygame.Surface,
        score: int,
        stats: dict,
        btn_modal_replay: Button | None = None,
        btn_modal_free: Button | None = None,
    ) -> None:
        overlay = pygame.Surface(vp.get_size(), pygame.SRCALPHA)
        overlay.fill((6, 11, 22, 198))
        vp.blit(overlay, (0, 0))
        cw, ch = 430, 250
        rect = pygame.Rect(vp.get_width() // 2 - cw // 2, vp.get_height() // 2 - ch // 2, cw, ch)
        draw_card(vp, rect, fill=theme.PANEL_BG, border=theme.ACCENT_RK4, radius=14, border_w=2)
        t = self.fonts.banner.render("SESI SELESAI!", True, theme.ACCENT_RK4)
        vp.blit(t, (rect.centerx - t.get_width() // 2, rect.top + 20))
        s = self.fonts.title.render(f"Total Skor: {score} poin", True, theme.ACCENT_GOAL)
        vp.blit(s, (rect.centerx - s.get_width() // 2, rect.top + 58))
        lines = [
            f"Gol: {stats['goals']}   •   Top Bins: {stats['top_bins']}",
            f"Ditepis Kiper: {stats['saves']}   •   Kena Pagar: {stats['walls']}   •   Miss: {stats['misses']}",
        ]
        for i, ln in enumerate(lines):
            ls = self.fonts.body.render(ln, True, theme.TEXT_PRIMARY)
            vp.blit(ls, (rect.centerx - ls.get_width() // 2, rect.top + 100 + i * 28))

        if btn_modal_replay and btn_modal_free:
            # Konversi rect layar tombol modal ke koordinat lokal viewport agar draw & hover sinkron
            mx, my = pygame.mouse.get_pos()
            for btn in (btn_modal_replay, btn_modal_free):
                lr = btn.rect.move(-theme.VIEWPORT_RECT.left, -theme.VIEWPORT_RECT.top)
                hovered = btn.rect.collidepoint((mx, my))
                bg = btn.accent_hover if hovered else btn.fill
                pygame.draw.rect(vp, bg, lr, border_radius=btn.radius)
                pygame.draw.rect(vp, btn.border, lr, width=1, border_radius=btn.radius)
                ts = self.fonts.small_b.render(btn.text, True, btn.text_color)
                vp.blit(ts, (lr.centerx - ts.get_width() // 2, lr.centery - ts.get_height() // 2))
        else:
            ls = self.fonts.small.render("Tekan [R] untuk bermain ulang atau [M] Mode Bebas.", True, theme.ACCENT_AMBER)
            vp.blit(ls, (rect.centerx - ls.get_width() // 2, rect.bottom - 44))

    def _draw_telemetry_strip(
        self,
        screen: pygame.Surface,
        snap: PreviewSnapshot,
        mc: MonteCarloResult,
        mc_stale: bool,
        active_pdb: str,
        active_root: str,
        active_diff: str,
        active_reg: str,
    ) -> None:
        rect = theme.TELEMETRY_RECT
        gap = 12
        card_w = (rect.width - gap * 3) // 4
        card_h = rect.height - 26

        err_eul = (
            abs(snap.euler_goal_y - snap.rk4_goal_y)
            if snap.euler_goal_y is not None and snap.rk4_goal_y is not None
            else None
        )

        def card_base(idx: int, accent: tuple[int, int, int], header: str) -> pygame.Rect:
            r = pygame.Rect(rect.left + idx * (card_w + gap), rect.top, card_w, card_h)
            draw_card(screen, r, fill=theme.PANEL_BG, border=theme.PANEL_BORDER, radius=12)
            pygame.draw.rect(screen, accent, pygame.Rect(r.left + 12, r.top, r.width - 24, 3), border_radius=2)
            screen.blit(self.fonts.micro_b.render(header, True, accent), (r.left + 14, r.top + 10))
            return r

        # Card 1: M7 + M3 (mengikuti solver & root-finder yang aktif!)
        c1_acc = theme.ACCENT_EULER if active_pdb == "Euler" else theme.ACCENT_RK4
        c1 = card_base(0, c1_acc, f"M7 {active_pdb.upper()}  •  M3 {active_root.upper()}")
        y_act = snap.euler_goal_y if active_pdb == "Euler" else snap.rk4_goal_y
        y_cmp = snap.rk4_goal_y if active_pdb == "Euler" else snap.euler_goal_y
        cmp_lbl = "RK4" if active_pdb == "Euler" else "Euler"
        y_act_s = f"{y_act:.3f} m" if y_act is not None else "—"
        y_cmp_s = f"{y_cmp:.3f} m" if y_cmp is not None else "—"
        val_surf = self.fonts.mono_lg.render(y_act_s, True, theme.TEXT_PRIMARY)
        screen.blit(val_surf, (c1.left + 13, c1.top + 28))
        screen.blit(self.fonts.micro.render(f"y_goal ({active_pdb})", True, theme.TEXT_MUTED), (c1.left + 13 + val_surf.get_width() + 6, c1.top + 35))
        cmp_col = theme.ACCENT_RK4 if active_pdb == "Euler" else theme.ACCENT_EULER
        cmp_txt = f"{cmp_lbl}: {y_cmp_s} (Δ {err_eul:.2f}m)" if err_eul is not None else f"{cmp_lbl}: {y_cmp_s}"
        screen.blit(self.fonts.mono_sm.render(cmp_txt, True, cmp_col), (c1.left + 13, c1.top + 60))
        rmap = {"Bis": (snap.bis_t, snap.bis_iters, snap.bis_res), "Sec": (snap.sec_t, snap.sec_iters, snap.sec_res), "Newt": (snap.newt_t, snap.newt_iters, snap.newt_res)}
        rt, rit, rres = rmap[active_root]
        screen.blit(self.fonts.mono_sm.render(f"t*={rt:.4f}s | {active_root}: {rit} it" if rt else "t*: —", True, theme.TEXT_SECONDARY), (c1.left + 13, c1.top + 81))
        screen.blit(self.fonts.mono_sm.render(f"|f(τ*)| = {rres:.2e} m" if rt else "Tidak melewati target", True, theme.TEXT_MUTED), (c1.left + 13, c1.top + 102))

        # Card 2: M6 (menampilkan laju + galat eksplisit terhadap kecepatan RK4!)
        c2 = card_base(1, theme.ACCENT_SKY, f"M6 TURUNAN • {active_diff.upper()}")
        spd_show = snap.speed_kmh_fwd if active_diff == "Maju" else snap.speed_kmh_ctr
        err_show = snap.err_kmh_fwd if active_diff == "Maju" else snap.err_kmh_ctr
        s_val = self.fonts.mono_lg.render(f"{spd_show:.2f}", True, theme.TEXT_PRIMARY)
        screen.blit(s_val, (c2.left + 13, c2.top + 28))
        screen.blit(self.fonts.micro.render("km/jam", True, theme.TEXT_MUTED), (c2.left + 13 + s_val.get_width() + 6, c2.top + 35))
        err_col = theme.ACCENT_EULER if active_diff == "Maju" else theme.ACCENT_GOAL
        screen.blit(self.fonts.mono_sm.render(f"Galat vs RK4: {err_show:.3f} km/j", True, err_col), (c2.left + 13, c2.top + 60))
        screen.blit(self.fonts.mono_sm.render(f"Laju gawang: {snap.speed_kmh_goal:.1f} km/j", True, theme.TEXT_SECONDARY), (c2.left + 13, c2.top + 81))
        screen.blit(self.fonts.mono_sm.render(f"Sudut datang α: {snap.angle_deg_goal:+.1f}°", True, theme.TEXT_MUTED), (c2.left + 13, c2.top + 102))

        # Card 3: M8 (AI Kiper)
        c3_col = theme.ACCENT_EULER if active_reg == "Linear" else theme.ACCENT_GOAL
        c3 = card_base(2, c3_col, f"M8 AI KIPER • {active_reg.upper()}")
        pred_show = snap.lin_pred_y if active_reg == "Linear" else snap.quad_pred_y
        r2_show = snap.lin_r2 if active_reg == "Linear" else snap.quad_r2
        rmse_show = snap.lin_rmse if active_reg == "Linear" else snap.quad_rmse
        p_val = self.fonts.mono_lg.render(f"{pred_show:.2f} m", True, c3_col)
        screen.blit(p_val, (c3.left + 13, c3.top + 28))
        screen.blit(self.fonts.micro.render("ŷ(20m)", True, theme.TEXT_MUTED), (c3.left + 13 + p_val.get_width() + 6, c3.top + 35))
        screen.blit(self.fonts.mono_sm.render(f"RMSE: {rmse_show:.3f}  R²: {r2_show:.3f}", True, theme.TEXT_SECONDARY), (c3.left + 13, c3.top + 60))
        diff_gk = abs(pred_show - snap.rk4_goal_y) if snap.rk4_goal_y is not None else None
        screen.blit(self.fonts.mono_sm.render(f"Selisih gawang: {diff_gk:.2f} m" if diff_gk is not None else "Selisih: —", True, theme.TEXT_SECONDARY), (c3.left + 13, c3.top + 81))
        screen.blit(self.fonts.mono_sm.render(f"10 sensor (σ=0,04 • s={snap.radar_seed})", True, theme.TEXT_MUTED), (c3.left + 13, c3.top + 102))

        # Card 4: M9 (Monte Carlo)
        c4_hdr = "M9 xG (TEKAN [X] UPDATE)" if mc_stale else "M9 MONTE CARLO xG"
        c4 = card_base(3, theme.ACCENT_AMBER, c4_hdr)
        x_val = self.fonts.mono_lg.render(f"{mc.xg * 100:.1f}%", True, theme.TEXT_MUTED if mc_stale else theme.ACCENT_AMBER)
        screen.blit(x_val, (c4.left + 13, c4.top + 28))
        screen.blit(self.fonts.mono_sm.render(f"± {mc.std_error * 100:.1f}% SE", True, theme.TEXT_SECONDARY), (c4.left + 13 + x_val.get_width() + 6, c4.top + 35))
        screen.blit(self.fonts.mono_sm.render(f"N={mc.n_samples} • seed={mc.seed} • {mc.elapsed_ms:.0f} ms", True, theme.TEXT_MUTED), (c4.left + 13, c4.top + 60))
        screen.blit(self.fonts.mono_sm.render(f"Gol:{mc.goals} Pagar:{mc.wall_hits} Miss:{mc.misses}", True, theme.TEXT_SECONDARY), (c4.left + 13, c4.top + 81))
        bar_r = pygame.Rect(c4.left + 13, c4.top + 106, c4.width - 26, 10)
        pygame.draw.rect(screen, (30, 44, 68), bar_r, border_radius=5)
        tot = max(1, mc.n_samples)
        gw = int(bar_r.width * (mc.goals / tot))
        ww = int(bar_r.width * (mc.wall_hits / tot))
        if gw > 0:
            pygame.draw.rect(screen, theme.ACCENT_GOAL, (bar_r.left, bar_r.top, gw, bar_r.height), border_radius=4)
        if ww > 0:
            pygame.draw.rect(screen, theme.ACCENT_AMBER, (bar_r.left + gw, bar_r.top, ww, bar_r.height))
        mw = bar_r.width - gw - ww
        if mw > 0:
            pygame.draw.rect(screen, theme.ACCENT_EULER, (bar_r.left + gw + ww, bar_r.top, mw, bar_r.height), border_radius=4)

        hint = "[Panah] Daya/Sudut  [Q/E] Spin  •  [Spasi] Tendang  [X] xG%  [C] Coach  [A] Salin  [G] Ghost  [V] Suara  [L] Log"
        hs = self.fonts.micro.render(hint, True, theme.TEXT_MUTED)
        screen.blit(hs, (rect.centerx - hs.get_width() // 2, rect.bottom - 18))

    def _draw_sidebar(
        self,
        screen: pygame.Surface,
        snap: PreviewSnapshot,
        sliders: list[Slider],
        toggles: list[ToggleGroup],
        presets: list[Button],
        btn_xg: Button,
        btn_coach: Button,
        btn_apply_coach: Button,
        btn_kick: Button,
        btn_shot: Button,
        btn_reset: Button,
        coach_sugg: CoachSuggestion | None,
        toast: str,
    ) -> None:
        sb = theme.SIDEBAR_RECT
        draw_card(screen, sb, fill=theme.PANEL_BG, border=theme.PANEL_BORDER, radius=14)

        screen.blit(self.fonts.h2.render("KONTROL TENDANGAN", True, theme.TEXT_PRIMARY), (sb.left + 18, sb.top + 16))
        for pb in presets:
            pb.draw(screen, self.fonts)

        spin_tag = "Top" if snap.spin > 0.2 else ("Back" if snap.spin < -0.2 else "Flat")
        sliders[0].draw(screen, self.fonts)
        sliders[1].draw(screen, self.fonts)
        sliders[2].draw(screen, self.fonts, extra_tag=f"({spin_tag})")

        div1_y = sb.top + 224
        pygame.draw.line(screen, theme.PANEL_BORDER, (sb.left + 18, div1_y), (sb.right - 18, div1_y), 1)
        screen.blit(self.fonts.micro_b.render("KONFIGURASI METODE (A vs B)", True, theme.TEXT_MUTED), (sb.left + 18, div1_y + 10))

        for tg in toggles:
            tg.draw(screen, self.fonts)

        div2_y = sb.top + 462
        pygame.draw.line(screen, theme.PANEL_BORDER, (sb.left + 18, div2_y), (sb.right - 18, div2_y), 1)

        # Panel status AI Coach + tombol Salin ke Tendangan (sesuai proposal 3.1.6)
        note_box = pygame.Rect(sb.left + 18, div2_y + 10, sb.width - 36, 50)
        pygame.draw.rect(screen, theme.PANEL_CARD, note_box, border_radius=8)
        pygame.draw.rect(screen, theme.ACCENT_AMBER if coach_sugg else theme.PANEL_BORDER, note_box, width=1, border_radius=8)
        if coach_sugg:
            l1 = self.fonts.micro_b.render(
                f"AI Coach ({coach_sugg.method}): θ*={coach_sugg.theta_deg:.1f}°  s*={coach_sugg.spin:+.1f}",
                True,
                (252, 211, 77),
            )
            l2 = self.fonts.micro.render(
                f"J={coach_sugg.cost:.2f} • eval={coach_sugg.evals} • y_goal={coach_sugg.goal_y:.2f}m",
                True,
                theme.TEXT_SECONDARY,
            )
            screen.blit(l1, (note_box.left + 10, note_box.top + 8))
            screen.blit(l2, (note_box.left + 10, note_box.top + 28))
            btn_apply_coach.draw(screen, self.fonts)
        else:
            l1 = self.fonts.small.render("Klik [C] AI Coach untuk saran (θ*, s*)", True, theme.TEXT_SECONDARY)
            l2 = self.fonts.micro.render("Bandingkan GD / Newton / Simulated Annealing", True, theme.TEXT_MUTED)
            screen.blit(l1, (note_box.centerx - l1.get_width() // 2, note_box.top + 8))
            screen.blit(l2, (note_box.centerx - l2.get_width() // 2, note_box.top + 28))

        btn_xg.draw(screen, self.fonts)
        btn_coach.draw(screen, self.fonts)
        btn_kick.draw(screen, self.fonts)
        btn_shot.draw(screen, self.fonts)
        btn_reset.draw(screen, self.fonts)

        ft_box = pygame.Rect(sb.left + 18, sb.top + 668, sb.width - 36, 20)
        ft_txt = toast if toast else "6 Solver Numerik Aktif  •  Curve Strike 2D"
        ft = self.fonts.micro.render(ft_txt, True, theme.ACCENT_GOAL if toast else theme.TEXT_MUTED)
        screen.blit(ft, (ft_box.centerx - ft.get_width() // 2, ft_box.centery - ft.get_height() // 2))
