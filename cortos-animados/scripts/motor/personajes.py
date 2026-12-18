"""Mascotas dibujadas por código: blob, gato, robot y fantasma.

Cada pose (boca, parpadeo, brazo) se dibuja una vez y queda en caché.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .util import mezcla, pil_a_sprite

MASCOTAS = ("blob", "gato", "robot", "fantasma")


class Mascota:
    def __init__(self, tipo, estilo, color, tam):
        if tipo not in MASCOTAS:
            tipo = "blob"
        self.tipo, self.estilo, self.color, self.tam = tipo, estilo, tuple(color), int(tam)
        self.cache = {}

    # -------------------------------------------------------------- estilo de trazo
    def _pinceles(self, S):
        c = self.color
        e = self.estilo
        if e == "comic":
            return dict(relleno=c, borde=(0, 0, 0), bw=max(2, int(0.032 * S)), oscuro=mezcla(c, (0, 0, 0), 0.28),
                        ojo=(255, 255, 255), pupila=(0, 0, 0), boca=(90, 10, 30), lengua=(255, 110, 130),
                        mejilla=mezcla(c, (255, 80, 120), 0.5), panza=mezcla(c, (255, 255, 255), 0.35))
        if e == "neon":
            return dict(relleno=mezcla(c, (0, 0, 0), 0.82), borde=c, bw=max(2, int(0.026 * S)),
                        oscuro=mezcla(c, (0, 0, 0), 0.7), ojo=(250, 250, 255), pupila=(10, 0, 30),
                        boca=(255, 255, 255), lengua=c, mejilla=mezcla(c, (255, 60, 210), 0.6),
                        panza=mezcla(c, (0, 0, 0), 0.7))
        if e == "pixel":
            return dict(relleno=c, borde=(0, 0, 0), bw=max(2, int(0.03 * S)), oscuro=mezcla(c, (0, 0, 0), 0.4),
                        ojo=(255, 241, 232), pupila=(0, 0, 0), boca=(0, 0, 0), lengua=(255, 0, 77),
                        mejilla=(255, 119, 168), panza=mezcla(c, (255, 255, 255), 0.4))
        return dict(relleno=c, borde=None, bw=0, oscuro=mezcla(c, (0, 0, 0), 0.18),
                    ojo=(255, 255, 255), pupila=(34, 30, 48), boca=(70, 24, 40), lengua=(255, 120, 130),
                    mejilla=mezcla(c, (255, 90, 120), 0.45), panza=mezcla(c, (255, 255, 255), 0.3))

    # -------------------------------------------------------------- API
    def sprite(self, boca=0, parpadeo=0, brazo=None, animo="normal"):
        """boca 0..5, parpadeo 0 (abierto)..2 (cerrado), brazo: ángulo en grados o None."""
        key = (boca, parpadeo, None if brazo is None else int(brazo // 6 * 6), animo)
        if key not in self.cache:
            self.cache[key] = self._dibujar(boca, parpadeo, key[2], animo)
        return self.cache[key]

    def sombra(self):
        if "sombra" not in self.cache:
            S = self.tam
            im = Image.new("L", (int(S * 0.9), int(S * 0.22)), 0)
            ImageDraw.Draw(im).ellipse((S * 0.08, S * 0.04, S * 0.82, S * 0.18), fill=70)
            im = im.filter(ImageFilter.GaussianBlur(S * 0.02))
            a = np.asarray(im)
            spr = np.zeros(a.shape + (4,), np.uint8)
            spr[..., 3] = a
            self.cache["sombra"] = spr
        return self.cache["sombra"]

    # -------------------------------------------------------------- dibujo
    def _dibujar(self, boca, parpadeo, brazo, animo):
        ss = 2
        S = self.tam * ss
        im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        p = self._pinceles(S)
        cx, cy = S * 0.5, S * 0.56
        bw = p["bw"]
        borde = p["borde"]

        def elipse(box, fill, w=None):
            d.ellipse(box, fill=fill, outline=borde if borde else None, width=(bw if w is None else w) if borde else 0)

        def poligono(pts, fill):
            d.polygon(pts, fill=fill, outline=borde if borde else None, width=bw if borde else 0)

        t = self.tipo
        # pies
        if t in ("blob", "gato"):
            for sx in (-1, 1):
                elipse((cx + sx * S * 0.17 - S * 0.09, cy + S * 0.27, cx + sx * S * 0.17 + S * 0.09, cy + S * 0.37), p["oscuro"])
        if t == "robot":
            for sx in (-1, 1):
                d.rectangle((cx + sx * S * 0.15 - S * 0.04, cy + S * 0.26, cx + sx * S * 0.15 + S * 0.04, cy + S * 0.36),
                            fill=p["oscuro"], outline=borde, width=bw if borde else 0)
                d.rounded_rectangle((cx + sx * S * 0.15 - S * 0.08, cy + S * 0.33, cx + sx * S * 0.15 + S * 0.08, cy + S * 0.39),
                                    radius=int(S * 0.02), fill=p["oscuro"], outline=borde, width=bw if borde else 0)

        # orejas del gato (detrás del cuerpo)
        if t == "gato":
            for sx in (-1, 1):
                base_x = cx + sx * S * 0.2
                pts = [(base_x - S * 0.12, cy - S * 0.18), (base_x + sx * S * 0.05, cy - S * 0.46), (base_x + S * 0.12, cy - S * 0.2)]
                if sx < 0:
                    pts = [(base_x - S * 0.12, cy - S * 0.2), (base_x - S * 0.05, cy - S * 0.46), (base_x + S * 0.12, cy - S * 0.18)]
                poligono(pts, p["relleno"])
                ix = [(x * 0.6 + base_x * 0.4, y * 0.6 + (cy - S * 0.24) * 0.4) for x, y in pts]
                d.polygon(ix, fill=p["mejilla"])

        # brazos (el saludo va detrás si se levanta)
        def brazo_dib(lado, ang):
            L = S * 0.2
            ox, oy = cx + lado * S * 0.33, cy + S * 0.05
            a = math.radians(ang)
            ex, ey = ox + lado * math.cos(a) * L, oy - math.sin(a) * L
            w = int(S * 0.085)
            if borde:
                d.line((ox, oy, ex, ey), fill=borde, width=w + 2 * bw)
                d.ellipse((ex - w / 2 - bw, ey - w / 2 - bw, ex + w / 2 + bw, ey + w / 2 + bw), fill=borde)
            d.line((ox, oy, ex, ey), fill=p["relleno"] if t != "robot" else p["oscuro"], width=w)
            d.ellipse((ex - w / 2, ey - w / 2, ex + w / 2, ey + w / 2), fill=p["relleno"] if t != "robot" else p["oscuro"])

        if brazo is not None:
            brazo_dib(1, brazo)
        brazo_dib(-1, -35)
        if brazo is None:
            brazo_dib(1, -35)

        # cuerpo
        if t in ("blob", "gato"):
            a, b = S * 0.36, S * 0.33
            pts = []
            for i in range(120):
                th = 2 * math.pi * i / 120
                s = math.sin(th)
                k = 0.9 if s > 0 else 1.0
                pts.append((cx + a * math.cos(th) * (1 + 0.04 * s), cy + b * s * k))
            poligono(pts, p["relleno"])
            d.ellipse((cx - S * 0.17, cy + S * 0.06, cx + S * 0.17, cy + S * 0.27), fill=p["panza"])
        elif t == "fantasma":
            top = cy - S * 0.34
            r = S * 0.33
            pts = []
            for i in range(61):
                th = math.pi + math.pi * i / 60
                pts.append((cx + r * math.cos(th), top + r + r * math.sin(th)))
            base = cy + S * 0.3
            for i in range(61):
                x = cx + r - 2 * r * i / 60
                pts.append((x, base + math.sin(i / 60 * math.pi * 6) * S * 0.035))
            poligono(pts, p["relleno"])
        elif t == "robot":
            d.line((cx, cy - S * 0.34, cx, cy - S * 0.44), fill=borde or p["oscuro"], width=int(S * 0.025) + (bw if borde else 0))
            elipse((cx - S * 0.045, cy - S * 0.49, cx + S * 0.045, cy - S * 0.40), (255, 80, 80) if self.estilo != "neon" else p["borde"])
            d.rounded_rectangle((cx - S * 0.36, cy - S * 0.34, cx + S * 0.36, cy + S * 0.28), radius=int(S * 0.1),
                                fill=p["relleno"], outline=borde, width=bw if borde else 0)
            pantalla = (24, 28, 44) if self.estilo != "neon" else (5, 0, 15)
            d.rounded_rectangle((cx - S * 0.27, cy - S * 0.24, cx + S * 0.27, cy + S * 0.12), radius=int(S * 0.06),
                                fill=pantalla, outline=borde, width=bw if borde else 0)

        # cara
        ojo_y = cy - S * 0.07 if t != "robot" else cy - S * 0.1
        sep = S * 0.14
        sorpresa = animo == "sorpresa"
        if t == "robot":
            luz = (120, 255, 240) if self.estilo != "pixel" else (0, 228, 54)
            hy = S * 0.055 * (1, 0.45, 0.08)[parpadeo] * (1.25 if sorpresa else 1)
            for sx in (-1, 1):
                d.rounded_rectangle((cx + sx * sep - S * 0.045, ojo_y - hy, cx + sx * sep + S * 0.045, ojo_y + hy),
                                    radius=int(S * 0.02), fill=luz)
            # boca ecualizador
            alturas = [0.5, 0.8, 1.0, 0.8, 0.5]
            for i, h in enumerate(alturas):
                bx = cx + (i - 2) * S * 0.05
                hh = S * (0.008 + 0.05 * h * boca / 5)
                d.rectangle((bx - S * 0.016, cy + S * 0.04 - hh, bx + S * 0.016, cy + S * 0.04 + hh), fill=luz)
        else:
            rx, ry = S * 0.075, S * 0.09
            if sorpresa:
                rx, ry = rx * 1.2, ry * 1.2
            for sx in (-1, 1):
                ex = cx + sx * sep
                if parpadeo == 2:
                    d.arc((ex - rx, ojo_y - ry * 0.6, ex + rx, ojo_y + ry * 0.6), 200, 340,
                          fill=borde or p["pupila"], width=max(3, int(S * 0.018)))
                    continue
                k = (1, 0.5)[parpadeo]
                elipse((ex - rx, ojo_y - ry * k, ex + rx, ojo_y + ry * k), p["ojo"], w=max(1, bw * 2 // 3))
                pr = S * 0.045 * (0.85 if sorpresa else 1)
                pky = min(pr, ry * k * 0.85)
                d.ellipse((ex - pr + S * 0.008, ojo_y - pky + S * 0.01, ex + pr + S * 0.008, ojo_y + pky + S * 0.01), fill=p["pupila"])
                if parpadeo == 0:
                    hr = S * 0.016
                    d.ellipse((ex - hr + S * 0.022, ojo_y - hr - S * 0.02, ex + hr + S * 0.022, ojo_y + hr - S * 0.02), fill=(255, 255, 255))
            # mejillas
            for sx in (-1, 1):
                d.ellipse((cx + sx * S * 0.25 - S * 0.05, cy + S * 0.0, cx + sx * S * 0.25 + S * 0.05, cy + S * 0.05), fill=p["mejilla"])
            if t == "gato":
                for sx in (-1, 1):
                    for k2 in (-1, 1):
                        d.line((cx + sx * S * 0.2, cy + S * 0.05 + k2 * S * 0.015, cx + sx * S * 0.36, cy + S * 0.03 + k2 * S * 0.05),
                               fill=borde or p["oscuro"], width=max(2, int(S * 0.008)))
            # boca
            my = cy + S * 0.08
            if sorpresa and boca == 0:
                d.ellipse((cx - S * 0.035, my - S * 0.02, cx + S * 0.035, my + S * 0.05), fill=p["boca"])
            elif boca == 0:
                d.arc((cx - S * 0.06, my - S * 0.05, cx + S * 0.06, my + S * 0.03), 20, 160,
                      fill=borde or p["boca"], width=max(3, int(S * 0.016)))
            else:
                w = S * (0.05 + 0.012 * boca)
                h = S * (0.012 + 0.016 * boca)
                d.rounded_rectangle((cx - w, my - h * 0.4, cx + w, my + h), radius=int(min(w, h * 1.4) * 0.9),
                                    fill=p["boca"], outline=borde, width=max(1, bw * 2 // 3) if borde else 0)
                if boca >= 2:
                    d.ellipse((cx - w * 0.55, my + h * 0.2, cx + w * 0.55, my + h * 0.95), fill=p["lengua"])

        if self.estilo == "neon":
            glow = im.filter(ImageFilter.GaussianBlur(S * 0.03))
            a = np.asarray(glow).astype(np.float32)
            a[..., :3] = self.color
            a[..., 3] = np.clip(a[..., 3] * 1.6, 0, 255)
            g = Image.fromarray(a.astype(np.uint8), "RGBA")
            im = Image.alpha_composite(g, im)

        if self.estilo == "pixel":
            return pil_a_sprite(im.resize((self.tam, self.tam), Image.NEAREST))
        pm = im.convert("RGBa").resize((self.tam, self.tam), Image.LANCZOS)
        return np.asarray(pm).copy()
