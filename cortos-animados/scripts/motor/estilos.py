"""Los cuatro estilos visuales: paleta, tipografía, fondo, decoración, post-proceso y transiciones."""
import math

import cv2
import numpy as np

from .util import mezcla, pil_a_sprite, pegar

PICO8 = [(0, 0, 0), (29, 43, 83), (126, 37, 83), (0, 135, 81), (171, 82, 54), (95, 87, 79),
         (194, 195, 199), (255, 241, 232), (255, 0, 77), (255, 163, 0), (255, 236, 39),
         (0, 228, 54), (41, 173, 255), (131, 118, 156), (255, 119, 168), (255, 204, 170)]

ESTILOS = {
    "minimal": dict(
        fuente="Montserrat-Variable.ttf", peso=800, mayusculas=False, escala_fuente=1.0,
        texto=dict(color=(30, 30, 46)),
        acentos=[(255, 96, 64), (64, 110, 255), (0, 168, 128), (236, 160, 0)],
        fondos=[((253, 247, 239), (246, 228, 212)), ((238, 245, 253), (212, 227, 246)),
                ((241, 250, 241), (217, 239, 224)), ((251, 242, 250), (236, 222, 244))],
        mascota=[(255, 138, 101), (92, 156, 255), (60, 200, 150), (255, 196, 60)],
        subtitulos="pildora", tarjeta="suave",
        tarjeta_texto=dict(color=(30, 30, 46)),
    ),
    "comic": dict(
        fuente="Bangers-Regular.ttf", peso=None, mayusculas=True, escala_fuente=1.18,
        texto=dict(color=(255, 255, 255), trazo=0.10, color_trazo=(0, 0, 0),
                   sombra=(0.07, 0.07), color_sombra=(0, 0, 0)),
        acentos=[(255, 214, 0), (255, 70, 70), (40, 190, 255), (120, 222, 90)],
        fondos=[((255, 206, 40), (255, 226, 110)), ((70, 172, 255), (130, 205, 255)),
                ((255, 96, 96), (255, 150, 140)), ((120, 210, 100), (170, 232, 150))],
        mascota=[(255, 120, 200), (255, 150, 40), (90, 210, 255), (140, 110, 255)],
        subtitulos="trazo", tarjeta="vineta",
        tarjeta_texto=dict(color=(20, 20, 20)),
    ),
    "pixel": dict(
        fuente="PressStart2P-Regular.ttf", peso=None, mayusculas=True, escala_fuente=0.62,
        texto=dict(color=(255, 241, 232), sombra=(0.125, 0.125), color_sombra=(0, 0, 0), nitido=True),
        acentos=[(255, 236, 39), (255, 0, 77), (41, 173, 255), (0, 228, 54)],
        fondos=[((29, 43, 83), (126, 37, 83)), ((41, 173, 255), (194, 195, 199)),
                ((0, 0, 0), (29, 43, 83)), ((126, 37, 83), (255, 119, 168))],
        mascota=[(255, 0, 77), (255, 163, 0), (0, 228, 54), (41, 173, 255)],
        subtitulos="caja", tarjeta="pixel",
        tarjeta_texto=dict(color=(255, 241, 232), nitido=True),
    ),
    "neon": dict(
        fuente="Audiowide-Regular.ttf", peso=None, mayusculas=False, escala_fuente=0.95,
        texto=dict(color=(255, 240, 255), brillo=0.16, color_brillo=(255, 46, 200)),
        acentos=[(0, 240, 255), (255, 60, 210), (190, 110, 255), (255, 224, 70)],
        fondos=[((8, 2, 30), (42, 10, 74)), ((2, 8, 30), (14, 30, 80)),
                ((16, 2, 26), (70, 8, 60)), ((4, 4, 20), (30, 18, 70))],
        mascota=[(0, 240, 255), (255, 60, 210), (190, 110, 255), (120, 255, 140)],
        subtitulos="brillo", tarjeta="neon",
        tarjeta_texto=dict(color=(255, 245, 255), brillo=0.12, color_brillo=(0, 200, 255)),
    ),
}


def bloque_pixel(W):
    return max(4, round(min(W, 1920) / 180))


# ---------------------------------------------------------------- fondos
def _degradado(W, H, c1, c2, bandas=0):
    t = np.linspace(0, 1, H, dtype=np.float32)
    if bandas:
        t = np.floor(t * bandas) / (bandas - 1)
        t = np.clip(t, 0, 1)
    c1, c2 = np.array(c1, np.float32), np.array(c2, np.float32)
    col = (c1[None, :] * (1 - t[:, None]) + c2[None, :] * t[:, None]).astype(np.uint8)
    return np.repeat(col[:, None, :], W, axis=1)


def fondo(estilo, W, H, idx, rng):
    st = ESTILOS[estilo]
    c1, c2 = st["fondos"][idx % len(st["fondos"])]
    u = min(W, H) / 1080

    if estilo == "minimal":
        img = _degradado(W, H, c1, c2)
        small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        for _ in range(4):
            col = mezcla(c2, st["acentos"][rng.randrange(4)], 0.10)
            cx, cy = rng.uniform(0, W / 4), rng.uniform(0, H / 4)
            r = rng.uniform(0.18, 0.32) * W / 4
            cv2.circle(small, (int(cx), int(cy)), int(r), col, -1, cv2.LINE_AA)
        small = cv2.GaussianBlur(small, (0, 0), 18 * u)
        return cv2.resize(small, (W, H), interpolation=cv2.INTER_CUBIC)

    if estilo == "comic":
        img = np.zeros((H, W, 3), np.uint8)
        img[:] = c1
        cx, cy = W / 2, H * 0.42
        R = math.hypot(W, H)
        n = 22
        for i in range(0, n, 2):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            pts = np.array([[cx, cy], [cx + R * math.cos(a0), cy + R * math.sin(a0)],
                            [cx + R * math.cos(a1), cy + R * math.sin(a1)]], np.int32)
            cv2.fillPoly(img, [pts], c2, cv2.LINE_AA)
        # trama de puntos (halftone), más grande hacia los bordes
        dots = np.zeros((H, W), np.uint8)
        paso = int(26 * u)
        for y in range(paso // 2, H, paso):
            off = paso // 2 if (y // paso) % 2 else 0
            for x in range(off, W, paso):
                d = math.hypot((x - cx) / W, (y - cy) / H)
                r = int(paso * 0.42 * min(1.0, d * 1.6))
                if r > 0:
                    cv2.circle(dots, (x, y), r, 255, -1, cv2.LINE_AA)
        sombra = np.array(mezcla(c1, (0, 0, 0), 0.22), np.float32)
        a = (dots.astype(np.float32) / 255 * 0.55)[..., None]
        img = (img * (1 - a) + sombra * a).astype(np.uint8)
        b = max(6, int(14 * u))
        cv2.rectangle(img, (0, 0), (W - 1, H - 1), (0, 0, 0), b * 2)
        return img

    if estilo == "pixel":
        blk = bloque_pixel(W)
        w, h = W // blk + 1, H // blk + 1
        img = _degradado(w, h, c1, c2, bandas=7)
        oscuro = sum(c1) < 250
        if oscuro:
            for _ in range(int(w * h / 90)):
                x, y = rng.randrange(w), rng.randrange(int(h * 0.7))
                img[y, x] = PICO8[7] if rng.random() < 0.7 else PICO8[10]
        # suelo con pasto
        gy = int(h * 0.9)
        img[gy:] = PICO8[4]
        img[gy:gy + 2] = PICO8[11]
        img[gy + 2:gy + 3] = PICO8[3]
        for x in range(0, w, 3):
            img[gy - 1, x] = PICO8[11]
        for _ in range(w // 2):
            x, y = rng.randrange(w), rng.randrange(gy + 4, h)
            img[y, x] = PICO8[5]
        return cv2.resize(img, (w * blk, h * blk), interpolation=cv2.INTER_NEAREST)[:H, :W].copy()

    if estilo == "neon":
        img = _degradado(W, H, c1, c2).astype(np.float32)
        hz = int(H * 0.64)
        # sol con franjas
        sol = np.zeros((H, W, 3), np.float32)
        r = int(0.30 * W)
        cxs, cys = W // 2, hz - int(0.05 * H)
        top, bot = np.array([255, 230, 90], np.float32), np.array([255, 40, 170], np.float32)
        for y in range(max(0, cys - r), min(hz, cys + r)):
            dy = y - cys
            half = int(math.sqrt(max(0, r * r - dy * dy)))
            k = (y - (cys - r)) / (2 * r)
            if dy > 0 and int((dy / r) * 9 + 0.5) % 2 == 1 and dy / r > 0.12:
                continue
            sol[y, cxs - half:cxs + half] = top * (1 - k) + bot * k
        img = np.maximum(img, sol * 0.55)
        img[hz:] = np.array(mezcla(c1, (0, 0, 0), 0.3), np.float32)
        # estrellas
        for _ in range(int(140 * (W * H) / (1080 * 1920))):
            x, y = rng.randrange(W), rng.randrange(int(hz * 0.8))
            v = rng.uniform(120, 255)
            cv2.circle(img, (x, y), max(1, int(rng.uniform(1, 2.6) * u)), (v, v, v), -1, cv2.LINE_AA)
        # viñeta
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2)
        img *= np.clip(1.15 - d * 0.55, 0.35, 1)[..., None]
        return np.clip(img, 0, 255).astype(np.uint8)

    raise ValueError(estilo)


# ---------------------------------------------------------------- decoración animada
class Decoracion:
    def __init__(self, estilo, W, H, rng):
        self.estilo, self.W, self.H = estilo, W, H
        self.u = min(W, H) / 1080
        st = ESTILOS[estilo]
        self.items = []
        if estilo == "minimal":
            from PIL import Image, ImageDraw
            for i in range(7):
                col = st["acentos"][i % 4]
                s = int(rng.uniform(26, 60) * self.u) * 2
                im = Image.new("RGBA", (s + 8, s + 8), col + (0,))
                d = ImageDraw.Draw(im)
                tipo = i % 3
                if tipo == 0:
                    d.ellipse((4, 4, s + 4, s + 4), fill=col + (90,))
                elif tipo == 1:
                    d.ellipse((4, 4, s + 4, s + 4), outline=col + (120,), width=max(4, s // 8))
                else:
                    w = max(4, s // 5)
                    d.rounded_rectangle((4 + s / 2 - w / 2, 4, 4 + s / 2 + w / 2, s + 4), w // 2, fill=col + (110,))
                    d.rounded_rectangle((4, 4 + s / 2 - w / 2, s + 4, 4 + s / 2 + w / 2), w // 2, fill=col + (110,))
                im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
                self.items.append(dict(spr=pil_a_sprite(im), x=rng.uniform(0.05, 0.95) * W,
                                       y=rng.uniform(0.05, 0.95) * H, f=rng.uniform(0.2, 0.5),
                                       fase=rng.uniform(0, 6.28), amp=rng.uniform(10, 30) * self.u))
        elif estilo == "pixel":
            blk = bloque_pixel(W)
            for i in range(3):
                cw, ch = rng.randrange(14, 22), rng.randrange(4, 6)
                nube = np.zeros((ch, cw, 4), np.uint8)
                nube[1:, :] = (255, 241, 232, 255)
                nube[0, 3:cw - 4] = (255, 241, 232, 255)
                nube[-1, :] = (194, 195, 199, 255)
                nube[0, :2] = 0
                nube[0, -2:] = 0
                nube = cv2.resize(nube, (cw * blk, ch * blk), interpolation=cv2.INTER_NEAREST)
                self.items.append(dict(spr=nube, x=rng.uniform(0, W), y=(0.06 + 0.1 * i) * H,
                                       v=rng.uniform(12, 30) * self.u, blk=blk))

    def dibujar(self, frame, t):
        if self.estilo == "minimal":
            for it in self.items:
                pegar(frame, it["spr"], it["x"] + math.sin(t * it["f"] + it["fase"]) * it["amp"],
                      it["y"] + math.cos(t * it["f"] * 0.8 + it["fase"]) * it["amp"])
        elif self.estilo == "pixel":
            for it in self.items:
                w = it["spr"].shape[1]
                x = (it["x"] + t * it["v"]) % (self.W + w) - w / 2
                x = round(x / it["blk"]) * it["blk"]
                pegar(frame, it["spr"], x, it["y"])
        elif self.estilo == "neon":
            self._rejilla(frame, t)

    def _rejilla(self, frame, t):
        W, H, u = self.W, self.H, self.u
        hz = int(H * 0.64)
        col = (255, 46, 200)
        dim = (110, 20, 100)
        th = max(1, int(2 * u))
        for i in range(-14, 15):
            x2 = W / 2 + i * W * 0.16
            x1 = W / 2 + i * W * 0.012
            cv2.line(frame, (int(x1), hz), (int(x2), H), dim, th * 3, cv2.LINE_AA)
            cv2.line(frame, (int(x1), hz), (int(x2), H), col, th, cv2.LINE_AA)
        fase = (t * 0.6) % 1.0
        for k in range(12):
            z = (k + 1 - fase) / 12
            if z <= 0:
                continue
            y = hz + (H - hz) * (z ** 2.2)
            cv2.line(frame, (0, int(y)), (W, int(y)), dim, th * 3, cv2.LINE_AA)
            cv2.line(frame, (0, int(y)), (W, int(y)), col, th, cv2.LINE_AA)
        frame[hz - th:hz + th] = (255, 120, 230)


# ---------------------------------------------------------------- post-proceso pixel
_LUT = None


def _lut_pico8():
    global _LUT
    if _LUT is None:
        pal = np.array(PICO8, np.float32)
        g = (np.arange(32, dtype=np.float32) * 8 + 4)
        r, gg, b = np.meshgrid(g, g, g, indexing="ij")
        c = np.stack([r, gg, b], -1).reshape(-1, 1, 3)
        idx = np.argmin(((c - pal[None]) ** 2).sum(-1), axis=1)
        _LUT = np.array(PICO8, np.uint8)[idx]
    return _LUT


def pixelar(frame, blk, cuantizar=True):
    H, W = frame.shape[:2]
    small = cv2.resize(frame, (W // blk, H // blk), interpolation=cv2.INTER_AREA)
    if cuantizar:
        s = small >> 3
        small = _lut_pico8()[(s[..., 0].astype(np.int32) << 10) | (s[..., 1].astype(np.int32) << 5) | s[..., 2]]
    big = cv2.resize(small, ((W // blk) * blk, (H // blk) * blk), interpolation=cv2.INTER_NEAREST)
    out = frame.copy()
    out[:big.shape[0], :big.shape[1]] = big
    return out


# ---------------------------------------------------------------- transiciones
def transicion(estilo, prev, cur, p):
    """p va de 0 a 1 durante la transición."""
    if estilo == "minimal":
        a = 1 - (1 - p) ** 2
        return cv2.addWeighted(prev, 1 - a, cur, a, 0)
    if estilo == "comic":
        if p < 0.3:
            k = p / 0.3
            return cv2.addWeighted(prev, 1 - k, np.full_like(prev, 255), k, 0)
        k = (p - 0.3) / 0.7
        return cv2.addWeighted(np.full_like(cur, 255), 1 - k, cur, k, 0)
    if estilo == "pixel":
        W = cur.shape[1]
        if p < 0.5:
            blk = int(4 + (p / 0.5) * W / 14)
            return pixelar(prev, max(2, blk), cuantizar=False)
        blk = int(4 + ((1 - p) / 0.5) * W / 14)
        return pixelar(cur, max(2, blk), cuantizar=False) if blk > 5 else cur
    if estilo == "neon":
        a = p
        base = cv2.addWeighted(prev, 1 - a, cur, a, 0)
        sh = int((1 - p) * cur.shape[1] * 0.03)
        if sh > 0:
            out = base.copy()
            out[..., 0] = np.roll(base[..., 0], sh, axis=1)
            out[..., 2] = np.roll(base[..., 2], -sh, axis=1)
            return out
        return base
    return cur
