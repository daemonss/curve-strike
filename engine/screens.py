"""Layar Menu Awal dan Layar Petunjuk & Kontrol (gaya Kepler-X + Night Stadium)."""

from __future__ import annotations

import math
import random

import pygame

import config
from engine import theme
from engine.ui import Button, draw_card


def _build_full_stadium_bg() -> pygame.Surface:
    """Bangun latar stadion malam layar penuh (1280×720) untuk Menu Awal & Petunjuk."""
    w, h = theme.WIN_W, theme.WIN_H
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    ground_y = h - 132

    # 1. Gradasi langit malam
    for y in range(ground_y):
        t = y / max(1, ground_y - 1)
        if t < 0.52:
            u = t / 0.52
            col = tuple(int(theme.SKY_TOP[i] + (theme.SKY_MID[i] - theme.SKY_TOP[i]) * u) for i in range(3))
        else:
            u = (t - 0.52) / 0.48
            col = tuple(int(theme.SKY_MID[i] + (theme.SKY_HORIZON[i] - theme.SKY_MID[i]) * u) for i in range(3))
        pygame.draw.line(surf, col, (0, y), (w, y))

    # 2. Dua menara lampu sorot & berkas cahaya volumetrik
    beams = pygame.Surface((w, h), pygame.SRCALPHA)
    towers = [(180, 92, 460), (1090, 84, 780)]
    for tx, ty, target_x in towers:
        for spread, alpha in [(290, 11), (185, 14), (95, 17)]:
            poly = [
                (tx - 18, ty + 10),
                (tx + 18, ty + 10),
                (target_x + spread, ground_y + 30),
                (target_x - spread, ground_y + 30),
            ]
            pygame.draw.polygon(beams, (*theme.LIGHT_GLOW, alpha), poly)
        for r_step in range(116, 8, -4):
            u = 1.0 - r_step / 116.0
            a = int(50 * (u ** 2.4))
            if a > 0:
                pygame.draw.circle(beams, (205, 240, 255, a), (tx, ty), r_step)
    surf.blit(beams, (0, 0))

    stand_top = ground_y - 165
    for tx, ty, _ in towers:
        pygame.draw.line(surf, (22, 38, 66), (tx - 8, stand_top + 18), (tx - 3, ty + 14), 3)
        pygame.draw.line(surf, (22, 38, 66), (tx + 8, stand_top + 18), (tx + 3, ty + 14), 3)
        panel = pygame.Rect(tx - 26, ty - 9, 52, 18)
        pygame.draw.rect(surf, (28, 46, 74), panel, border_radius=4)
        pygame.draw.rect(surf, (130, 185, 230), panel, width=1, border_radius=4)
        for r in range(2):
            for c in range(6):
                pygame.draw.circle(surf, (242, 252, 255), (panel.left + 6 + c * 8, panel.top + 5 + r * 8), 2)

    # 3. Atap & tribun stadion
    roof_pts = [(0, stand_top + 12), (w // 2, stand_top - 6), (w, stand_top + 12), (w, stand_top + 28), (0, stand_top + 28)]
    pygame.draw.polygon(surf, theme.STADIUM_ROOF, roof_pts)
    pygame.draw.line(surf, (42, 74, 116), (0, stand_top + 28), (w, stand_top + 28), 1)
    pygame.draw.rect(surf, theme.STADIUM_TIER, (0, stand_top + 28, w, ground_y - stand_top - 40))

    rng = random.Random(2027)
    bokeh = pygame.Surface((w, h), pygame.SRCALPHA)
    palette = [(82, 130, 185, 72), (56, 189, 248, 66), (248, 250, 252, 60), (245, 158, 11, 58), (34, 197, 94, 58)]
    for _ in range(420):
        px = rng.randint(10, w - 10)
        py = rng.randint(stand_top + 32, ground_y - 16)
        pygame.draw.circle(bokeh, rng.choice(palette), (px, py), rng.choice([1, 1, 2]))
    surf.blit(bokeh, (0, 0))

    # 4. Rumput stadion bergaris perspektif
    turf_h = h - ground_y
    stripes = 12
    sw = w / stripes
    for i in range(stripes):
        x0_t = int(i * sw)
        x1_t = int((i + 1) * sw) + 1
        cx = w * 0.5
        x0_b = int(cx + (x0_t - cx) * 1.18)
        x1_b = int(cx + (x1_t - cx) * 1.18)
        col = theme.TURF_LIGHT if i % 2 == 0 else theme.TURF_DARK
        pygame.draw.polygon(surf, col, [(x0_t, ground_y), (x1_t, ground_y), (x1_b, h), (x0_b, h)])

    shade = pygame.Surface((w, turf_h), pygame.SRCALPHA)
    for y in range(turf_h):
        a = int(145 * ((y / max(1, turf_h - 1)) ** 1.35))
        pygame.draw.line(shade, (4, 12, 10, a), (0, y), (w, y))
    surf.blit(shade, (0, ground_y))
    pygame.draw.line(surf, (210, 236, 226), (0, ground_y), (w, ground_y), 2)

    # 5. Siluet dekoratif lengkungan tendangan RK4 (cyan) & Euler (coral) di latar
    arc = pygame.Surface((w, h), pygame.SRCALPHA)
    rk_pts = []
    eu_pts = []
    for k in range(60):
        u = k / 59.0
        x = 90 + u * 1070
        y_rk = ground_y - 14 - math.sin(u * math.pi * 0.88) * 235 + (u ** 2.3) * 45
        y_eu = ground_y - 14 - math.sin(u * math.pi * 0.88) * 260 + (u ** 2.1) * 32
        rk_pts.append((int(x), int(y_rk)))
        eu_pts.append((int(x), int(y_eu)))
    pygame.draw.lines(arc, (*theme.ACCENT_EULER, 45), False, eu_pts, 4)
    pygame.draw.lines(arc, (*theme.ACCENT_RK4, 34), False, rk_pts, 9)
    pygame.draw.lines(arc, (*theme.ACCENT_RK4, 95), False, rk_pts, 2)
    # Siluet gawang tipis di kanan
    gx = 1158
    pygame.draw.line(arc, (255, 255, 255, 70), (gx, ground_y - 155), (gx, ground_y), 4)
    pygame.draw.line(arc, (255, 255, 255, 70), (gx, ground_y - 155), (gx + 54, ground_y - 150), 3)
    pygame.draw.line(arc, (255, 255, 255, 50), (gx + 54, ground_y - 150), (gx + 62, ground_y), 2)
    surf.blit(arc, (0, 0))

    # 6. Vignette halus supaya teks & kartu super terbaca
    vig = pygame.Surface((w, h), pygame.SRCALPHA)
    vig.fill((6, 12, 24, 118))
    surf.blit(vig, (0, 0))
    return surf


class MenuScreen:
    """Layar Menu Awal sebelum masuk ke arena tendangan."""

    def __init__(self, fonts: theme.FontPack) -> None:
        self.fonts = fonts
        self.bg = _build_full_stadium_bg()
        self.title_xl = pygame.font.SysFont("helveticaneue,avenirnext,segoeui,dejavusans,arial", 46, bold=True)
        self.subtitle_lg = pygame.font.SysFont("helveticaneue,avenirnext,segoeui,dejavusans,arial", 19, bold=False)

        self.selected_idx = 0
        self.preset_idx = 0

        cx = 744
        cw = 468
        self.card_rect = pygame.Rect(cx, 118, cw, 496)

        bx = cx + 28
        bw = cw - 56
        self.action_rects = [
            pygame.Rect(bx, 186, bw, 66),  # 0: Mode Normal
            pygame.Rect(bx, 266, bw, 66),  # 1: Mode Eksperimen
            pygame.Rect(bx, 422, bw, 56),  # 2: Petunjuk & Kontrol
            pygame.Rect(bx, 492, bw, 46),  # 3: Keluar
        ]
        # 3 chip preset awal untuk Mode Eksperimen
        pw = (bw - 12) // 3
        self.preset_btns = [
            Button("Euler vs RK4", pygame.Rect(bx, 368, pw, 32), fill=(15, 42, 34), border=(34, 130, 86), text_color=(134, 239, 172), accent_hover=(24, 72, 56), bold=False, radius=7, active=True),
            Button("Kiper AI", pygame.Rect(bx + pw + 6, 368, pw, 32), fill=(18, 36, 62), border=(56, 128, 198), text_color=(147, 197, 253), accent_hover=(30, 60, 102), bold=False, radius=7),
            Button("Kena Pagar", pygame.Rect(bx + 2 * (pw + 6), 368, pw, 32), fill=(48, 22, 32), border=(150, 48, 72), text_color=(253, 164, 175), accent_hover=(78, 34, 52), bold=False, radius=7),
        ]

    def handle_event(self, event: pygame.event.Event) -> str | None:
        """Kembalikan aksi: 'play_normal' | 'play_exp' | 'guide' | 'quit' | None."""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "quit"
            if event.key == pygame.K_1:
                return "play_normal"
            if event.key == pygame.K_2:
                return "play_exp"
            if event.key in (pygame.K_3, pygame.K_h):
                return "guide"
            if event.key == pygame.K_UP:
                self.selected_idx = (self.selected_idx - 1) % 4
            elif event.key == pygame.K_DOWN:
                self.selected_idx = (self.selected_idx + 1) % 4
            elif event.key == pygame.K_LEFT:
                self._set_preset((self.preset_idx - 1) % 3)
            elif event.key == pygame.K_RIGHT:
                self._set_preset((self.preset_idx + 1) % 3)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                return ["play_normal", "play_exp", "guide", "quit"][self.selected_idx]

        if event.type == pygame.MOUSEMOTION:
            for idx, r in enumerate(self.action_rects):
                if r.collidepoint(event.pos):
                    self.selected_idx = idx

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for idx, r in enumerate(self.action_rects):
                if r.collidepoint(event.pos):
                    return ["play_normal", "play_exp", "guide", "quit"][idx]
            for idx, pb in enumerate(self.preset_btns):
                if pb.handle_event(event):
                    self._set_preset(idx)
        return None

    def _set_preset(self, idx: int) -> None:
        self.preset_idx = idx
        for i, pb in enumerate(self.preset_btns):
            pb.active = i == idx

    def draw(self, screen: pygame.Surface, anim_t: float) -> None:
        screen.blit(self.bg, (0, 0))

        # ── Bola animasi halus meluncur di busur dekoratif latar ─────────────
        u = (anim_t * 0.22) % 1.0
        bx = 90 + u * 1070
        by = (theme.WIN_H - 132) - 14 - math.sin(u * math.pi * 0.88) * 235 + (u ** 2.3) * 45
        gl = pygame.Surface((42, 42), pygame.SRCALPHA)
        pygame.draw.circle(gl, (*theme.ACCENT_RK4, 60), (21, 21), 16)
        screen.blit(gl, (int(bx) - 21, int(by) - 21))
        pygame.draw.circle(screen, (248, 250, 252), (int(bx), int(by)), 7)
        pygame.draw.circle(screen, (30, 41, 59), (int(bx), int(by)), 7, 1)

        # ── Kolom kiri: Hero branding + 6 modul aktif ────────────────────────
        lx = 68
        pill = pygame.Rect(lx, 118, 386, 28)
        pygame.draw.rect(screen, (12, 34, 48), pill, border_radius=14)
        pygame.draw.rect(screen, (24, 118, 138), pill, width=1, border_radius=14)
        pygame.draw.circle(screen, theme.ACCENT_RK4, (pill.left + 15, pill.centery), 4)
        ps = self.fonts.micro_b.render("25TI3101  •  KOMPUTASI NUMERIK (PRAKTIKUM)  •  KELAS 3A", True, (165, 243, 252))
        screen.blit(ps, (pill.left + 26, pill.centery - ps.get_height() // 2))

        # Judul besar
        pygame.draw.rect(screen, theme.ACCENT_RK4, pygame.Rect(lx, 166, 7, 74), border_radius=4)
        screen.blit(self.title_xl.render("CURVE STRIKE", True, theme.TEXT_PRIMARY), (lx + 20, 160))
        screen.blit(self.subtitle_lg.render("Free-Kick Physics 2D  —  Numerical Simulation Game", True, theme.ACCENT_RK4), (lx + 22, 216))

        desc_lines = [
            "Atur daya tendang (v₀), sudut elevasi (θ), dan putaran bola (spin s)",
            "untuk melengkungkan bola melewati pagar betis dan menaklukkan kiper AI.",
        ]
        for i, dl in enumerate(desc_lines):
            screen.blit(self.fonts.body.render(dl, True, theme.TEXT_SECONDARY), (lx, 262 + i * 21))

        # Grid 2×3 ringkasan 6 modul numerik
        screen.blit(self.fonts.micro_b.render("ENAM MODUL NUMERIK TERINTEGRASI", True, theme.TEXT_MUTED), (lx, 326))
        modules = [
            ("Modul 3", "Persamaan Nirlanjar", "Zero-crossing pagar & gawang", theme.ACCENT_TEAL),
            ("Modul 6", "Turunan Numerik", "Laju km/jam & sudut datang", theme.ACCENT_SKY),
            ("Modul 7", "PDB Euler & RK4", "Drag kuadratik & gaya Magnus", theme.ACCENT_RK4),
            ("Modul 8", "Lagrange & Regresi", "Pratinjau & AI Kiper (M1 vs M2)", theme.ACCENT_GOAL),
            ("Modul 9", "Metode Monte Carlo", "Estimasi xG% & heatmap gawang", theme.ACCENT_AMBER),
            ("Modul 10", "Optimasi (GD/N/SA)", "AI Coach pencari (θ*, s*)", theme.ACCENT_VIOLET),
        ]
        mw, mh = 294, 64
        for idx, (m_no, m_title, m_sub, col) in enumerate(modules):
            col_i = idx % 2
            row_i = idx // 2
            r = pygame.Rect(lx + col_i * (mw + 14), 348 + row_i * (mh + 12), mw, mh)
            draw_card(screen, r, fill=(13, 22, 40), border=theme.PANEL_BORDER, radius=10)
            pygame.draw.rect(screen, col, pygame.Rect(r.left, r.top + 10, 4, r.height - 20), border_radius=2)
            screen.blit(self.fonts.micro_b.render(m_no.upper(), True, col), (r.left + 14, r.top + 8))
            screen.blit(self.fonts.h2.render(m_title, True, theme.TEXT_PRIMARY), (r.left + 14, r.top + 23))
            screen.blit(self.fonts.micro.render(m_sub, True, theme.TEXT_SECONDARY), (r.left + 14, r.top + 43))

        # Kredit anggota kelompok di kiri bawah
        cred = "Dimas Artha (M3, M7)   •   Cipta Haidar (M6, M8)   •   Muhammad Arrafi (M9, M10)"
        screen.blit(self.fonts.small.render(cred, True, theme.TEXT_SECONDARY), (lx, 606))
        screen.blit(self.fonts.micro.render("D-4 Teknik Informatika  •  Politeknik Negeri Bandung  •  Prototipe UI", True, theme.TEXT_MUTED), (lx, 626))

        # ── Kolom kanan: Kartu Menu Utama ────────────────────────────────────
        cr = self.card_rect
        draw_card(screen, cr, fill=(11, 19, 35), border=(42, 66, 102), radius=16, border_w=1)
        pygame.draw.rect(screen, theme.ACCENT_RK4, pygame.Rect(cr.left + 28, cr.top, cr.width - 56, 3), border_radius=2)

        screen.blit(self.fonts.title.render("MENU UTAMA", True, theme.TEXT_PRIMARY), (cr.left + 28, cr.top + 22))
        screen.blit(self.fonts.small.render("Pilih mode bermain atau baca petunjuk sebelum memulai.", True, theme.TEXT_SECONDARY), (cr.left + 28, cr.top + 47))

        actions = [
            ("[1]", "MULAI BERMAIN", "Mode Normal • Kuota 5 tendangan + skor & akurasi", theme.ACCENT_GOAL, True),
            ("[2]", "MODE EKSPERIMEN A vs B", "Kuota bebas • Bandingkan 6 modul & simpan log JSON", theme.ACCENT_RK4, False),
            ("[3]", "PETUNJUK & KONTROL", "Aturan skor, batas kiper, & tombol pintasan", theme.ACCENT_SKY, False),
            ("[Esc]", "KELUAR", "Tutup aplikasi", theme.ACCENT_EULER, False),
        ]
        for idx, (key_txt, title, sub, acc, is_primary) in enumerate(actions):
            r = self.action_rects[idx]
            sel = idx == self.selected_idx
            if is_primary:
                bg = (22, 163, 74) if sel else (16, 136, 62)
                bd = (134, 239, 172) if sel else theme.ACCENT_GOAL
                t_col = (5, 22, 12)
                s_col = (14, 48, 28)
                k_bg = (10, 88, 42)
                k_col = (240, 253, 244)
            else:
                bg = theme.PANEL_HOVER if sel else theme.PANEL_CARD
                bd = acc if sel else theme.PANEL_BORDER
                t_col = theme.TEXT_PRIMARY
                s_col = theme.TEXT_SECONDARY
                k_bg = (11, 20, 36)
                k_col = acc

            pygame.draw.rect(screen, bg, r, border_radius=11)
            pygame.draw.rect(screen, bd, r, width=2 if sel else 1, border_radius=11)

            # Keycap badge kiri
            kr = pygame.Rect(r.left + 14, r.centery - 14, 42, 28)
            pygame.draw.rect(screen, k_bg, kr, border_radius=6)
            pygame.draw.rect(screen, bd, kr, width=1, border_radius=6)
            ks = self.fonts.mono_sm.render(key_txt, True, k_col)
            screen.blit(ks, (kr.centerx - ks.get_width() // 2, kr.centery - ks.get_height() // 2))

            if idx < 3:
                screen.blit(self.fonts.h2.render(title, True, t_col), (kr.right + 14, r.top + 11))
                screen.blit(self.fonts.micro.render(sub, True, s_col), (kr.right + 14, r.top + 32))
            else:
                ts = self.fonts.h2.render(title, True, t_col)
                screen.blit(ts, (kr.right + 14, r.centery - ts.get_height() // 2))

            if sel:
                arr = self.fonts.title.render("›", True, t_col if is_primary else acc)
                screen.blit(arr, (r.right - 24, r.centery - arr.get_height() // 2 - 2))

        # Pemilih skenario preset awal (tepat di bawah tombol Mode Eksperimen)
        screen.blit(self.fonts.micro_b.render("SKENARIO AWAL (PANAH KIRI / KANAN):", True, theme.TEXT_MUTED), (cr.left + 28, 348))
        for pb in self.preset_btns:
            pb.draw(screen, self.fonts)

        # Bar petunjuk bawah di dalam kartu
        hint = self.fonts.micro.render("Panah Atas/Bawah pilih  •  Enter mulai  •  1 / 2 / 3 pintasan cepat", True, theme.TEXT_MUTED)
        screen.blit(hint, (cr.centerx - hint.get_width() // 2, cr.bottom - 26))


class GuideScreen:
    """Layar Petunjuk & Kontrol singkat sebelum mulai atau saat tombol [H] ditekan."""

    def __init__(self, fonts: theme.FontPack, bg: pygame.Surface) -> None:
        self.fonts = fonts
        self.bg = bg
        self.card = pygame.Rect(64, 42, theme.WIN_W - 128, theme.WIN_H - 84)
        self.btn_play = Button(
            "[Enter]  Mulai Bermain",
            pygame.Rect(self.card.right - 252, self.card.bottom - 62, 224, 42),
            fill=theme.ACCENT_GOAL,
            border=theme.ACCENT_GOAL,
            text_color=(6, 24, 14),
            accent_hover=(52, 211, 114),
            bold=True,
            radius=10,
        )
        self.btn_back = Button(
            "[Esc]  Kembali ke Menu",
            pygame.Rect(self.card.left + 28, self.card.bottom - 62, 206, 42),
            fill=theme.PANEL_CARD,
            border=theme.PANEL_BORDER,
            text_color=theme.TEXT_PRIMARY,
            accent_hover=theme.PANEL_HOVER,
            bold=False,
            radius=10,
        )

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_h, pygame.K_BACKSPACE):
                return "back"
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                return "play"
        if self.btn_play.handle_event(event):
            return "play"
        if self.btn_back.handle_event(event):
            return "back"
        return None

    def draw(self, screen: pygame.Surface, from_game: bool = False) -> None:
        screen.blit(self.bg, (0, 0))
        dim = pygame.Surface((theme.WIN_W, theme.WIN_H), pygame.SRCALPHA)
        dim.fill((5, 10, 20, 120))
        screen.blit(dim, (0, 0))

        c = self.card
        draw_card(screen, c, fill=(11, 19, 36), border=(46, 72, 112), radius=16)
        pygame.draw.rect(screen, theme.ACCENT_SKY, pygame.Rect(c.left + 28, c.top, c.width - 56, 3), border_radius=2)

        screen.blit(self.fonts.banner.render("PETUNJUK & KONTROL PERMAINAN", True, theme.TEXT_PRIMARY), (c.left + 28, c.top + 20))
        screen.blit(self.fonts.small.render("Curve Strike — Free-Kick Physics 2D  •  Panduan singkat alur main, skor, dan 6 modul numerik.", True, theme.TEXT_SECONDARY), (c.left + 28, c.top + 52))
        pygame.draw.line(screen, theme.PANEL_BORDER, (c.left + 28, c.top + 78), (c.right - 28, c.top + 78), 1)

        # 3 kolom kartu di dalam layar petunjuk
        col_gap = 18
        inner_w = c.width - 56
        col_w = (inner_w - col_gap * 2) // 3
        col_y = c.top + 94
        col_h = c.height - 178

        def col_card(i: int, accent: tuple[int, int, int], heading: str) -> pygame.Rect:
            r = pygame.Rect(c.left + 28 + i * (col_w + col_gap), col_y, col_w, col_h)
            draw_card(screen, r, fill=theme.PANEL_CARD, border=theme.PANEL_BORDER, radius=12)
            pygame.draw.rect(screen, accent, pygame.Rect(r.left + 14, r.top, r.width - 28, 3), border_radius=2)
            screen.blit(self.fonts.h2.render(heading, True, accent), (r.left + 16, r.top + 14))
            return r

        # Kolom 1: Alur & Penilaian
        r1 = col_card(0, theme.ACCENT_GOAL, "1. ALUR & PENILAIAN SKOR")
        p1_items = [
            ("Geometri Lapangan", "Titik tendang 0 m, pagar betis 9,15 m (tinggi 1,95 m), kiper 19,2 m, garis gawang 20,0 m (mistar 2,44 m)."),
            ("Parameter Tendangan", "Atur daya awal v₀ (16–32 m/s), sudut θ (10–38°), dan spin s (−30 Backspin s.d. +30 Topspin rad/s)."),
            ("Skor Mode Normal (5x)", "Gol = +100 poin, Bonus Top Bins (1,70–2,33 m) = +50 poin, Bonus Akurasi = hingga +30 poin."),
            ("Syarat Tepisan Kiper", "Kiper menepis jika jarak bola ke prediksi ŷ ≤ 0,36 m dan laju datang bola ≤ 67,5 km/jam."),
            ("Mode Eksperimen", "Kuota tidak terbatas — cocok untuk mengambil data perbandingan A vs B dan tangkapan layar laporan."),
        ]
        y = r1.top + 44
        for hdr, body in p1_items:
            screen.blit(self.fonts.small_b.render(hdr, True, theme.TEXT_PRIMARY), (r1.left + 16, y))
            y += 17
            y = self._draw_wrapped(screen, body, r1.left + 16, y, r1.width - 32, theme.TEXT_SECONDARY) + 12

        # Kolom 2: 6 Modul Numerik
        r2 = col_card(1, theme.ACCENT_RK4, "2. PERAN 6 MODUL NUMERIK")
        m_items = [
            ("M3 • Nirlanjar", theme.ACCENT_TEAL, "Bisection, Secant, & Newton mencari waktu tumbukan tepat t* di pagar/gawang."),
            ("M6 • Turunan", theme.ACCENT_SKY, "Beda maju, mundur, & pusat menghitung laju km/jam, sudut datang, dan galat vs RK4."),
            ("M7 • PDB", theme.ACCENT_RK4, "Euler vs RK4 mensimulasikan gravitasi, drag kuadratik, dan gaya Magnus 2D."),
            ("M8 • Kiper AI", theme.ACCENT_GOAL, "Lagrange membentuk pratinjau mulus; Regresi Linear vs Orde 2 memprediksi posisi kiper."),
            ("M9 • Monte Carlo", theme.ACCENT_AMBER, "Simulasi vektorisasi N tendangan menghasilkan xG%, SE, dan heatmap gawang."),
            ("M10 • Optimasi", theme.ACCENT_VIOLET, "AI Coach (GD, Newton, SA) mencari (θ*, s*) yang melewati pagar menuju Top Bins."),
        ]
        y = r2.top + 44
        for title, col, desc in m_items:
            pygame.draw.circle(screen, col, (r2.left + 21, y + 7), 4)
            screen.blit(self.fonts.small_b.render(title, True, col), (r2.left + 32, y))
            y += 17
            y = self._draw_wrapped(screen, desc, r2.left + 32, y, r2.width - 48, theme.TEXT_SECONDARY) + 9

        # Kolom 3: Pintasan Keyboard
        r3 = col_card(2, theme.ACCENT_AMBER, "3. KONTROL & PINTASAN")
        keys = [
            ("Spasi / Enter", "Tendang bola (pakai solver aktif)"),
            ("Panah Kiri/Kanan", "Ubah daya tendang v₀ (±0,5 m/s)"),
            ("Panah Atas/Bawah", "Ubah sudut elevasi θ (±0,5°)"),
            ("Q / E", "Ubah putaran spin s (±1 rad/s)"),
            ("X", "Hitung ulang xG% (Monte Carlo)"),
            ("C", "Jalankan saran AI Coach (M10)"),
            ("A", "Salin saran AI Coach ke slider"),
            ("G", "Tampil / sembunyikan ghost Euler/RK4"),
            ("S", "Ganti benih acak (Seed 1 / 7 / 42)"),
            ("M", "Ganti Mode Normal (5x) / Bebas"),
            ("L", "Simpan log metrik ke JSON"),
            ("P", "Simpan tangkapan layar PNG"),
            ("R / Esc", "Reset sesi / Kembali ke Menu Awal"),
        ]
        y = r3.top + 44
        for k_lbl, k_desc in keys:
            kr = pygame.Rect(r3.left + 14, y, 114, 22)
            pygame.draw.rect(screen, (11, 20, 36), kr, border_radius=5)
            pygame.draw.rect(screen, theme.PANEL_BORDER, kr, width=1, border_radius=5)
            ks = self.fonts.mono_sm.render(k_lbl, True, theme.ACCENT_AMBER)
            screen.blit(ks, (kr.centerx - ks.get_width() // 2, kr.centery - ks.get_height() // 2))
            ds = self.fonts.micro.render(k_desc, True, theme.TEXT_PRIMARY)
            screen.blit(ds, (kr.right + 10, kr.centery - ds.get_height() // 2))
            y += 28

        self.btn_back.text = "[Esc]  Lanjut Main" if from_game else "[Esc]  Kembali ke Menu"
        self.btn_play.text = "[Enter]  Lanjut Main" if from_game else "[Enter]  Mulai Bermain"
        self.btn_back.draw(screen, self.fonts)
        self.btn_play.draw(screen, self.fonts)

    def _draw_wrapped(
        self,
        surf: pygame.Surface,
        text: str,
        x: int,
        y: int,
        max_w: int,
        color: tuple[int, int, int],
    ) -> int:
        words = text.split()
        line = ""
        for word in words:
            cand = f"{line} {word}".strip()
            if self.fonts.micro.size(cand)[0] <= max_w:
                line = cand
            else:
                surf.blit(self.fonts.micro.render(line, True, color), (x, y))
                y += 15
                line = word
        if line:
            surf.blit(self.fonts.micro.render(line, True, color), (x, y))
            y += 15
        return y
