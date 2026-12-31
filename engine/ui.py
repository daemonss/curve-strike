"""Komponen UI Pygame ringan (Slider, ToggleGroup, Button, Card)."""

from __future__ import annotations

import pygame

from engine import theme


def draw_card(
    surf: pygame.Surface,
    rect: pygame.Rect,
    *,
    fill: tuple[int, int, int] = theme.PANEL_BG,
    border: tuple[int, int, int] = theme.PANEL_BORDER,
    radius: int = 12,
    border_w: int = 1,
) -> None:
    pygame.draw.rect(surf, fill, rect, border_radius=radius)
    if border_w > 0:
        pygame.draw.rect(surf, border, rect, width=border_w, border_radius=radius)


class Slider:
    """Slider presisi dengan rentang nilai sejajar label agar vertikal tetap lega."""

    def __init__(
        self,
        label: str,
        unit: str,
        min_val: float,
        max_val: float,
        value: float,
        step: float,
        rect: pygame.Rect,
        accent: tuple[int, int, int],
        fmt: str = ".1f",
    ) -> None:
        self.label = label
        self.unit = unit
        self.min_val = min_val
        self.max_val = max_val
        self.value = value
        self.step = step
        self.rect = rect
        self.accent = accent
        self.fmt = fmt
        self.dragging = False

    @property
    def track_rect(self) -> pygame.Rect:
        return pygame.Rect(self.rect.left, self.rect.top + 26, self.rect.width, 6)

    def nudge(self, delta: float) -> bool:
        nv = round((self.value + delta) / self.step) * self.step
        nv = max(self.min_val, min(self.max_val, nv))
        if abs(nv - self.value) > 1e-9:
            self.value = nv
            return True
        return False

    def _set_from_x(self, mx: int) -> bool:
        tr = self.track_rect
        frac = max(0.0, min(1.0, (mx - tr.left) / max(1, tr.width)))
        raw = self.min_val + frac * (self.max_val - self.min_val)
        snapped = round(raw / self.step) * self.step
        snapped = max(self.min_val, min(self.max_val, snapped))
        if abs(snapped - self.value) > 1e-9:
            self.value = snapped
            return True
        return False

    def handle_event(self, event: pygame.event.Event) -> bool:
        hit = self.track_rect.inflate(14, 22)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and hit.collidepoint(event.pos):
            self.dragging = True
            return self._set_from_x(event.pos[0])
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
        if event.type == pygame.MOUSEMOTION and self.dragging:
            return self._set_from_x(event.pos[0])
        return False

    def draw(self, surf: pygame.Surface, fonts: theme.FontPack, extra_tag: str = "") -> None:
        lbl = fonts.small_b.render(self.label, True, theme.TEXT_PRIMARY)
        surf.blit(lbl, (self.rect.left, self.rect.top))

        # Rentang min–max diletakkan rapi di samping label agar tidak menumpuk ke slider bawah
        lo_txt = f"{self.min_val:.0f}"
        hi_txt = f"{self.max_val:+.0f}" if self.fmt.startswith("+") else f"{self.max_val:.0f}"
        rng_s = fonts.micro.render(f"({lo_txt}–{hi_txt})", True, theme.TEXT_MUTED)
        surf.blit(rng_s, (self.rect.left + lbl.get_width() + 6, self.rect.top + 1))

        val_str = f"{self.value:{self.fmt}}{self.unit}" if self.unit == "°" else f"{self.value:{self.fmt}} {self.unit}"
        if extra_tag:
            val_str = f"{val_str} {extra_tag}"
        val_s = fonts.mono_b.render(val_str, True, self.accent)
        surf.blit(val_s, (self.rect.right - val_s.get_width(), self.rect.top - 1))

        tr = self.track_rect
        pygame.draw.rect(surf, (30, 46, 72), tr, border_radius=3)

        frac = (self.value - self.min_val) / (self.max_val - self.min_val)
        fill_w = max(6, int(tr.width * frac))
        pygame.draw.rect(surf, self.accent, pygame.Rect(tr.left, tr.top, fill_w, tr.height), border_radius=3)

        kx = int(tr.left + tr.width * frac)
        ky = tr.centery
        r_knob = 9 if self.dragging else 8
        pygame.draw.circle(surf, (255, 255, 255), (kx, ky), r_knob)
        pygame.draw.circle(surf, self.accent, (kx, ky), r_knob - 2)
        pygame.draw.circle(surf, (13, 21, 38), (kx, ky), 2)


class ToggleGroup:
    def __init__(
        self,
        label: str,
        options: list[str],
        active_idx: int,
        rect: pygame.Rect,
        accent: tuple[int, int, int],
        label_w: int = 112,
    ) -> None:
        self.label = label
        self.options = options
        self.active_idx = active_idx
        self.rect = rect
        self.accent = accent
        self.label_w = label_w

    @property
    def active(self) -> str:
        return self.options[self.active_idx]

    def _option_rects(self) -> list[pygame.Rect]:
        area_x = self.rect.left + self.label_w
        area_w = self.rect.width - self.label_w
        gap = 5
        btn_w = (area_w - gap * (len(self.options) - 1)) // len(self.options)
        return [
            pygame.Rect(area_x + i * (btn_w + gap), self.rect.top + 2, btn_w, self.rect.height - 4)
            for i in range(len(self.options))
        ]

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, r in enumerate(self._option_rects()):
                if r.collidepoint(event.pos):
                    changed = i != self.active_idx
                    self.active_idx = i
                    return changed
        return False

    def draw(self, surf: pygame.Surface, fonts: theme.FontPack) -> None:
        lbl = fonts.small.render(self.label, True, theme.TEXT_SECONDARY)
        surf.blit(lbl, (self.rect.left, self.rect.centery - lbl.get_height() // 2))
        mx, my = pygame.mouse.get_pos()
        for i, r in enumerate(self._option_rects()):
            is_act = i == self.active_idx
            hovered = r.collidepoint((mx, my))
            if is_act:
                bg = (
                    min(255, self.accent[0] // 3 + 14),
                    min(255, self.accent[1] // 3 + 20),
                    min(255, self.accent[2] // 3 + 28),
                )
                bd = self.accent
                tc = (255, 255, 255)
                fnt = fonts.small_b
            else:
                bg = theme.PANEL_HOVER if hovered else theme.PANEL_CARD
                bd = (58, 82, 120) if hovered else theme.PANEL_BORDER
                tc = theme.TEXT_PRIMARY if hovered else theme.TEXT_SECONDARY
                fnt = fonts.small
            pygame.draw.rect(surf, bg, r, border_radius=6)
            pygame.draw.rect(surf, bd, r, width=1, border_radius=6)
            ts = fnt.render(self.options[i], True, tc)
            surf.blit(ts, (r.centerx - ts.get_width() // 2, r.centery - ts.get_height() // 2))


class Button:
    def __init__(
        self,
        text: str,
        rect: pygame.Rect,
        *,
        fill: tuple[int, int, int] = theme.PANEL_CARD,
        border: tuple[int, int, int] = theme.PANEL_BORDER,
        text_color: tuple[int, int, int] = theme.TEXT_PRIMARY,
        accent_hover: tuple[int, int, int] = theme.PANEL_HOVER,
        bold: bool = True,
        radius: int = 8,
        active: bool = False,
    ) -> None:
        self.text = text
        self.rect = rect
        self.fill = fill
        self.border = border
        self.text_color = text_color
        self.accent_hover = accent_hover
        self.bold = bold
        self.radius = radius
        self.active = active

    def handle_event(self, event: pygame.event.Event) -> bool:
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )

    def draw(self, surf: pygame.Surface, fonts: theme.FontPack) -> None:
        hovered = self.rect.collidepoint(pygame.mouse.get_pos())
        bg = self.accent_hover if (hovered or self.active) else self.fill
        pygame.draw.rect(surf, bg, self.rect, border_radius=self.radius)
        bw = 2 if self.active else 1
        if self.border != self.fill or self.active:
            pygame.draw.rect(surf, self.border, self.rect, width=bw, border_radius=self.radius)
        fnt = fonts.h2 if self.bold else fonts.small_b
        ts = fnt.render(self.text, True, self.text_color)
        surf.blit(ts, (self.rect.centerx - ts.get_width() // 2, self.rect.centery - ts.get_height() // 2))
