"""Tipos de escena: gancho, personaje, lista, dato, comparacion y cierre. También subtítulos."""
import math
import re
import unicodedata

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import texto as tx
from .estilos import ESTILOS, bloque_pixel
from .personajes import Mascota
from .util import aparecer, ease_out_back, ease_out_cubic, mezcla, pegar, pop, clamp

TIPOS = ("gancho", "personaje", "lista", "dato", "comparacion", "cierre")


# ---------------------------------------------------------------- contexto
class Contexto:
    def __init__(self, estilo, W, H, fps, mascota, color_mascota):
        self.estilo, self.W, self.H, self.fps = estilo, W, H, fps
        self.st = ESTILOS[estilo]
        self.u = min(W, H) / 1080
        r = H / W
        if r >= 1.5:
            z = dict(titulo=0.155, main=(0.25, 0.665), subs=0.755, ancho=0.86)
        elif r >= 1.0:
            z = dict(titulo=0.12, main=(0.21, 0.71), subs=0.835, ancho=0.86)
        else:
            z = dict(titulo=0.12, main=(0.22, 0.75), subs=0.88, ancho=0.72)
        self.y_titulo = z["titulo"] * H
        self.main = (z["main"][0] * H, z["main"][1] * H)
        self.mh = self.main[1] - self.main[0]
        self.y_subs = z["subs"] * H
        self.ancho = z["ancho"] * W
        self.mascota_tipo = mascota
        self.color_mascota = color_mascota or self.st["mascota"][0]
        self._mascotas = {}
        self.boca = lambda t: 0  # se reemplaza con la envolvente de la voz

    def mascota(self, tam):
        tam = int(tam)
        if tam not in self._mascotas:
            self._mascotas[tam] = Mascota(self.mascota_tipo, self.estilo, self.color_mascota, tam)
        return self._mascotas[tam]

    def fs(self, base):
        return tx.tamano_fuente(self.estilo, base * self.u)

    def caja_texto(self):
        if self.estilo == "pixel":
            return dict(color=(0, 0, 0), opacidad=0.78, pad=0.45)
        return None


# ---------------------------------------------------------------- tarjetas
def tarjeta(ctx, w, h, acento):
    e, u = ctx.estilo, ctx.u
    w, h = int(w), int(h)
    if e == "pixel":
        blk = bloque_pixel(ctx.W)
        cw, ch = max(4, w // blk), max(3, h // blk)
        a = np.zeros((ch, cw, 4), np.uint8)
        a[:, :] = (255, 241, 232, 255)
        a[1:-1, 1:-1] = (29, 43, 83, 255)
        a[0, 0] = a[0, -1] = a[-1, 0] = a[-1, -1] = 0
        a[1:-1, 1] = acento + (255,)
        from cv2 import resize, INTER_NEAREST
        return resize(a, (cw * blk, ch * blk), interpolation=INTER_NEAREST)
    ss = 2
    pad = int(30 * u * ss)
    W2, H2 = w * ss + 2 * pad, h * ss + 2 * pad
    capa = np.zeros((H2, W2, 4), np.float32)

    def mask(dibujo, blur=0):
        im = Image.new("L", (W2, H2), 0)
        dibujo(ImageDraw.Draw(im))
        if blur:
            im = im.filter(ImageFilter.GaussianBlur(blur))
        return np.asarray(im, np.float32) / 255

    def sobre(col, m, op=1.0):
        m = (m * op)[..., None]
        capa[..., :3] = np.array(col, np.float32) / 255 * m + capa[..., :3] * (1 - m)
        capa[..., 3:] = m + capa[..., 3:] * (1 - m)

    box = (pad, pad, pad + w * ss, pad + h * ss)
    if e == "minimal":
        r = int(28 * u * ss)
        sobre((40, 30, 60), mask(lambda d: d.rounded_rectangle((box[0], box[1] + 10 * u * ss, box[2], box[3] + 10 * u * ss), r, fill=255),
                                 blur=14 * u * ss), 0.14)
        sobre((255, 255, 255), mask(lambda d: d.rounded_rectangle(box, r, fill=255)))
    elif e == "comic":
        o = int(11 * u * ss)
        bw = int(6 * u * ss)
        sobre((0, 0, 0), mask(lambda d: d.rounded_rectangle((box[0] + o, box[1] + o, box[2] + o, box[3] + o), int(8 * u * ss), fill=255)))
        sobre((0, 0, 0), mask(lambda d: d.rounded_rectangle(box, int(8 * u * ss), fill=255)))
        sobre((255, 255, 255), mask(lambda d: d.rounded_rectangle((box[0] + bw, box[1] + bw, box[2] - bw, box[3] - bw), int(4 * u * ss), fill=255)))
    elif e == "neon":
        r = int(24 * u * ss)
        bw = int(4 * u * ss)
        borde = mask(lambda d: d.rounded_rectangle(box, r, outline=255, width=bw))
        sobre(acento, mask(lambda d: d.rounded_rectangle(box, r, outline=255, width=bw * 3), blur=12 * u * ss), 0.9)
        sobre((14, 4, 34), mask(lambda d: d.rounded_rectangle(box, r, fill=255)), 0.82)
        sobre(acento, borde)
    out = np.clip(capa * 255 + 0.5, 0, 255).astype(np.uint8)
    from cv2 import resize, INTER_AREA
    return resize(out, (W2 // ss, H2 // ss), interpolation=INTER_AREA)


def insignia(ctx, txt, diametro, color, color_texto=(255, 255, 255)):
    """Círculo con texto (viñetas numeradas, VS)."""
    e = ctx.estilo
    d = int(diametro)
    if e == "pixel":
        spr = tarjeta(ctx, d, d, color)
        spr = spr.copy()
        # rellena con el color
        blk = bloque_pixel(ctx.W)
        spr[blk:-blk, blk:-blk, :3] = color
        t = tx.bloque(e, txt, max(8, int(d * 0.62 / max(1, len(txt)) / 8) * 8), d * 3, fx=dict(color=color_texto, nitido=True))
        pegar(spr, t, spr.shape[1] / 2, spr.shape[0] / 2)
        return spr
    ss = 2
    S = d * ss + 8
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    if e == "comic":
        dr.ellipse((4, 4, S - 4, S - 4), fill=(0, 0, 0, 255))
        b = int(6 * ctx.u * ss)
        dr.ellipse((4 + b, 4 + b, S - 4 - b, S - 4 - b), fill=color + (255,))
    elif e == "neon":
        dr.ellipse((4, 4, S - 4, S - 4), fill=(10, 0, 30, 255), outline=color + (255,), width=int(5 * ctx.u * ss))
        color_texto = color
    else:
        dr.ellipse((4, 4, S - 4, S - 4), fill=color + (255,))
    pm = np.asarray(im.convert("RGBa").resize((S // ss, S // ss), Image.LANCZOS)).copy()
    fx = dict(ESTILOS[e]["texto"])
    fx["color"] = color_texto
    if e == "minimal":
        fx = dict(color=color_texto)
    t = tx.bloque(e, txt, ctx.fs(d / ctx.u * 0.5), d * 3, fx=fx)
    pegar(pm, t, pm.shape[1] / 2, pm.shape[0] / 2)
    return pm


# ---------------------------------------------------------------- piezas animadas
class Titulo:
    def __init__(self, ctx, texto, inicio=0.05, base=74, y=None):
        self.ctx = ctx
        self.spr = tx.bloque(ctx.estilo, texto, ctx.fs(base), ctx.ancho, caja=ctx.caja_texto())
        self.inicio = inicio
        self.y = ctx.y_titulo if y is None else y

    def dibujar(self, frame, t):
        p = aparecer(t, self.inicio, 0.35)
        if p <= 0:
            return
        s = 0.85 + 0.15 * ease_out_back(clamp((t - self.inicio) / 0.4))
        pegar(frame, self.spr, self.ctx.W / 2, self.y - (1 - p) * 40 * self.ctx.u, escala=s, alfa=p)


class MascotaAnim:
    def __init__(self, ctx, cx, cy, tam, inicio=0.0, animo="normal", saludo=False, t0_global=0.0):
        self.ctx, self.cx, self.cy, self.tam = ctx, cx, cy, int(tam)
        self.m = ctx.mascota(self.tam)
        self.inicio, self.animo, self.saludo, self.t0 = inicio, animo, saludo, t0_global

    def dibujar(self, frame, t):
        ctx, u = self.ctx, self.ctx.u
        e = pop(t, self.inicio, 0.45)
        if e <= 0:
            return
        gt = self.t0 + t
        boca = ctx.boca(gt)
        ciclo = (gt + 0.7) % 3.3
        parp = 2 if 0.05 < ciclo < 0.11 else (1 if ciclo < 0.16 else 0)
        brazo = 70 + 28 * math.sin(gt * 2 * math.pi * 1.6) if self.saludo else None
        animo = self.animo if boca == 0 else "normal"
        spr = self.m.sprite(boca, parp, brazo, animo)
        bob = math.sin(gt * 2 * math.pi * 0.8) * 9 * u + (boca * 1.6 * u)
        sq = math.sin(gt * 2 * math.pi * 1.6) * 0.022 + boca * 0.004
        sx, sy = e * (1 + sq), e * (1 - sq)
        tipo = self.m.tipo
        if ctx.estilo in ("minimal", "comic") and tipo != "fantasma":
            sh = self.m.sombra()
            pegar(frame, sh, self.cx, self.cy + self.tam * 0.47, escala=e * (1 - bob / (200 * u)), alfa=0.9 if ctx.estilo == "minimal" else 0.6)
        if tipo == "fantasma":
            bob *= 2.2
        pegar(frame, spr, self.cx, self.cy + self.tam / 2 - bob, escala=sx, escala_y=sy, ancla="abajo")


def _norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-z0-9ñ]", "", "".join(c for c in w if unicodedata.category(c) != "Mn"))


def tiempos_items(items, palabras, dur, desde=0.35, hasta=None):
    """Momento de aparición de cada ítem: cuando la narración dice su primera palabra importante."""
    hasta = hasta if hasta is not None else max(desde + 0.5, dur * 0.82)
    n = len(items)
    reparto = [desde + (hasta - desde) * i / max(1, n) for i in range(n)]
    vacias = {"el", "la", "los", "las", "un", "una", "de", "del", "y", "o", "en", "a", "que", "con", "por", "para", "tu", "su", "mi", "al", "es", "se"}
    out, j, previo = [], 0, desde - 0.3
    for i, it in enumerate(items):
        claves = [k for k in (_norm(w) for w in re.sub(r"\*", "", it).split()) if k and k not in vacias]
        t = None
        if claves:
            for k in range(j, len(palabras)):
                if _norm(palabras[k][0]) == claves[0] and palabras[k][1] > previo:
                    t, j = palabras[k][1], k + 1
                    break
        if t is None:
            t = max(reparto[i], previo + 0.35)
        out.append(t)
        previo = t
    return out


# ---------------------------------------------------------------- escenas
class Escena:
    def __init__(self, ctx, datos, palabras, dur, t0, indice):
        self.ctx, self.d, self.palabras, self.dur, self.t0, self.i = ctx, datos, palabras, dur, t0, indice
        self.acento = ctx.st["acentos"][indice % len(ctx.st["acentos"])]
        self.bajo, self.alto = [], []
        self.eventos = []  # tiempos (relativos) con sonido "pop"
        self.construir()

    def construir(self):
        pass

    def abajo_dibujar(self, frame, t):
        for p in self.bajo:
            p.dibujar(frame, t)

    def arriba_dibujar(self, frame, t):
        for p in self.alto:
            p.dibujar(frame, t)


class Gancho(Escena):
    def construir(self):
        c = self.ctx
        txt = self.d.get("texto") or self.d.get("titulo") or self.d["narracion"]
        base = 118 if len(txt) < 40 else 96
        self.ps, alto = tx.palabras(c.estilo, txt, c.fs(base), c.ancho)
        while alto > c.mh * 0.55 and base > 60:
            base *= 0.88
            self.ps, alto = tx.palabras(c.estilo, txt, c.fs(base), c.ancho)
        self.cy = c.main[0] + c.mh * 0.08 + alto / 2
        self.paso = min(0.12, 0.9 / max(1, len(self.ps)))
        tam = min(c.mh * 0.9 - alto, c.mh * 0.58)
        self.bajo.append(MascotaAnim(c, c.W / 2, c.main[1] - tam * 0.55, tam, inicio=0.25, animo="sorpresa", t0_global=self.t0))
        self.eventos.append(0.08)

    def arriba_dibujar(self, frame, t):
        c = self.ctx
        lat = 1 + 0.012 * math.sin(t * 2 * math.pi * 1.2) if t > 1.2 else 1
        for i, (spr, dx, dy) in enumerate(self.ps):
            ti = 0.08 + i * self.paso
            s = pop(t, ti, 0.3)
            if s > 0:
                pegar(frame, spr, c.W / 2 + dx * lat, self.cy + dy * lat, escala=s * lat)


class Personaje(Escena):
    def construir(self):
        c = self.ctx
        tam = c.mh * 0.86
        if self.d.get("titulo"):
            self.alto.append(Titulo(c, self.d["titulo"]))
        else:
            tam = c.mh * 0.95
        self.bajo.append(MascotaAnim(c, c.W / 2, c.main[0] + c.mh * 0.53, tam, inicio=0.0, t0_global=self.t0))
        self.eventos.append(0.05)


class Lista(Escena):
    def construir(self):
        c, u = self.ctx, self.ctx.u
        items = self.d.get("items") or []
        if self.d.get("titulo"):
            self.alto.append(Titulo(c, self.d["titulo"]))
        base = 64
        while True:
            cards = self._tarjetas(items, base)
            total = sum(s.shape[0] for s in cards) + (len(cards) - 1) * 22 * u
            if total <= c.mh * 0.98 or base < 34:
                break
            base *= 0.9
        self.cards = cards
        y = c.main[0] + (c.mh - total) / 2
        self.pos = []
        for s in cards:
            self.pos.append(y + s.shape[0] / 2)
            y += s.shape[0] + 22 * u
        self.ts = tiempos_items(items, self.palabras, self.dur)
        self.eventos += self.ts

    def _tarjetas(self, items, base):
        c, u = self.ctx, self.ctx.u
        ancho = c.ancho
        size = c.fs(base)
        bd = size * 1.25
        out = []
        tt = c.st["tarjeta_texto"]
        for i, it in enumerate(items):
            acento = c.st["acentos"][i % len(c.st["acentos"])]
            t = tx.bloque(c.estilo, it, size, ancho - bd - 90 * u, fx=tt, alinear="izquierda",
                          acento=acento if c.estilo != "minimal" else acento)
            h = max(t.shape[0] * 0.92, bd + 30 * u) + 24 * u
            card = tarjeta(c, ancho, h, acento).copy()
            cw, ch = card.shape[1], card.shape[0]
            badge = insignia(c, str(i + 1), bd, acento, (255, 255, 255) if c.estilo != "comic" else (0, 0, 0))
            x_in = (cw - ancho) / 2
            pegar(card, badge, x_in + 26 * u + bd / 2, ch / 2)
            pegar(card, t, x_in + 26 * u + bd + 18 * u + t.shape[1] / 2 - 0.12 * size, ch / 2)
            out.append(card)
        return out

    def arriba_dibujar(self, frame, t):
        super().arriba_dibujar(frame, t)
        c = self.ctx
        for spr, y, ti in zip(self.cards, self.pos, self.ts):
            p = aparecer(t, ti, 0.3)
            if p <= 0:
                continue
            s = 0.9 + 0.1 * ease_out_back(clamp((t - ti) / 0.35))
            pegar(frame, spr, c.W / 2 - (1 - p) * 90 * c.u, y, escala=s, alfa=p)


class Dato(Escena):
    def construir(self):
        c = self.ctx
        if self.d.get("titulo"):
            self.alto.append(Titulo(c, self.d["titulo"]))
        v = str(self.d.get("valor", "100%"))
        m = re.match(r"^(\D*?)(\d[\d.,]*)(.*)$", v)
        if m:
            self.pre, num, self.suf = m.group(1), m.group(2), m.group(3)
            miles = "." if re.search(r"\d\.\d{3}(\D|$)", num) else ("," if re.search(r"\d,\d{3}(\D|$)", num) else None)
            limpio = num.replace(miles, "") if miles else num
            dec = re.search(r"[.,](\d+)$", limpio)
            self.dec_sep = limpio[dec.start()] if dec else None
            self.ndec = len(dec.group(1)) if dec else 0
            self.miles = miles
            self.valor = float(limpio.replace(",", "."))
        else:
            self.pre, self.suf, self.valor = v, "", None
        self.size = c.fs(220 if len(v) <= 5 else 160)
        self.cache = {}
        self.y_num = c.main[0] + c.mh * 0.24
        self.lbl = None
        if self.d.get("etiqueta"):
            self.lbl = tx.bloque(c.estilo, self.d["etiqueta"], c.fs(56), c.ancho, caja=c.caja_texto())
        self.y_lbl = self.y_num + self.size * 0.62 + 50 * c.u
        tam = c.mh * 0.36
        self.bajo.append(MascotaAnim(c, c.W / 2, c.main[1] - tam * 0.5, tam, inicio=0.3, t0_global=self.t0))
        self.t_fin = 0.2 + 1.1
        self.eventos += [0.15, self.t_fin]

    def _fmt(self, x):
        if self.valor is None:
            return self.pre
        s = f"{x:,.{self.ndec}f}"
        s = s.replace(",", "\u0001").replace(".", "\u0002")
        s = s.replace("\u0001", self.miles or "").replace("\u0002", self.dec_sep or ".")
        return f"{self.pre}{s}{self.suf}"

    def arriba_dibujar(self, frame, t):
        super().arriba_dibujar(frame, t)
        c = self.ctx
        if t < 0.15:
            return
        k = ease_out_cubic((t - 0.2) / 1.1)
        txt = self._fmt(self.valor * k if self.valor is not None else 0)
        if txt not in self.cache:
            fx = dict(c.st["texto"])
            fx["color"] = self.acento
            if c.estilo == "neon":
                fx["color_brillo"] = self.acento
                fx["color"] = mezcla(self.acento, (255, 255, 255), 0.55)
            self.cache[txt] = tx.bloque(c.estilo, None, self.size, c.W * 0.95, fx=fx, toks=[(txt, False)])
        golpe = 1 + 0.12 * math.exp(-(t - self.t_fin) * 9) if t >= self.t_fin else pop(t, 0.15, 0.3)
        pegar(frame, self.cache[txt], c.W / 2, self.y_num, escala=golpe)
        if self.lbl is not None:
            p = aparecer(t, 0.5, 0.3)
            pegar(frame, self.lbl, c.W / 2, self.y_lbl + (1 - p) * 30 * c.u, alfa=p)


class Comparacion(Escena):
    def construir(self):
        c, u = self.ctx, self.ctx.u
        if self.d.get("titulo"):
            self.alto.append(Titulo(c, self.d["titulo"]))
        lados = [self.d.get("izquierda") or {}, self.d.get("derecha") or {}]
        horizontal = c.W / c.H > 1.2
        pw = c.ancho * (0.47 if not horizontal else 0.46)
        self.paneles, self.encab, self.puntos = [], [], []
        cols = [c.st["acentos"][1], c.st["acentos"][2]] if c.estilo != "comic" else [c.st["acentos"][1], c.st["acentos"][2]]
        size = c.fs(38 if c.estilo == "pixel" else 48)
        for i, lado in enumerate(lados):
            fx = dict(c.st["tarjeta_texto"])
            fx["color"] = cols[i]
            if c.estilo == "neon":
                fx["color"] = mezcla(cols[i], (255, 255, 255), 0.6)
                fx["color_brillo"] = cols[i]
                fx["brillo"] = 0.08
            self.encab.append(tx.bloque(c.estilo, lado.get("titulo", ""), c.fs(54), pw * 0.84, fx=fx))
            pts = []
            for ptxt in lado.get("puntos", [])[:5]:
                toks = tx.tokens(ptxt, c.st["mayusculas"]) or [("", False)]
                toks[0] = ("• " + toks[0][0], toks[0][1])  # la viñeta nunca queda sola en una línea
                pts.append(tx.bloque(c.estilo, None, size, pw * 0.8, fx=c.st["tarjeta_texto"], alinear="izquierda", toks=toks))
            self.puntos.append(pts)
        alturas = [self.encab[i].shape[0] + sum(p.shape[0] * 0.95 + 8 * u for p in self.puntos[i]) + 90 * u for i in range(2)]
        ph = min(c.mh * 0.95, max(max(alturas), c.mh * 0.45))
        self.paneles = [tarjeta(c, pw, ph, cols[i]) for i in range(2)]
        gap = (c.ancho - 2 * pw)
        self.xs = [c.W / 2 - pw / 2 - gap / 2, c.W / 2 + pw / 2 + gap / 2]
        self.cy = c.main[0] + c.mh / 2
        self.top = self.cy - ph / 2
        self.pw, self.ph = pw, ph
        self.vs = insignia(c, "VS", 120 * u, c.st["acentos"][0], (0, 0, 0) if c.estilo in ("comic",) else (255, 255, 255))
        todos = [(0, j) for j in range(len(self.puntos[0]))] + [(1, j) for j in range(len(self.puntos[1]))]
        textos = [lados[i]["puntos"][j] for i, j in todos]
        ts = tiempos_items(textos, self.palabras, self.dur, desde=0.7)
        self.t_pts = {k: ts[n] for n, k in enumerate(todos)}
        self.eventos += [0.1, 0.45] + ts

    def arriba_dibujar(self, frame, t):
        super().arriba_dibujar(frame, t)
        c, u = self.ctx, self.ctx.u
        for i in range(2):
            ti = 0.1 + i * 0.12
            p = aparecer(t, ti, 0.35)
            if p <= 0:
                continue
            dx = (-1 if i == 0 else 1) * (1 - p) * 80 * u
            pegar(frame, self.paneles[i], self.xs[i] + dx, self.cy, alfa=p)
            pegar(frame, self.encab[i], self.xs[i] + dx, self.top + 30 * u + self.encab[i].shape[0] / 2, alfa=p)
            y = self.top + 50 * u + self.encab[i].shape[0]
            for j, spr in enumerate(self.puntos[i]):
                tj = self.t_pts[(i, j)]
                q = aparecer(t, tj, 0.25)
                x = self.xs[i] - self.pw * 0.4 + spr.shape[1] / 2
                if q > 0:
                    pegar(frame, spr, x + dx, y + spr.shape[0] / 2 + (1 - q) * 20 * u, alfa=q * p)
                y += spr.shape[0] * 0.95 + 8 * u
        s = pop(t, 0.45, 0.4)
        if s > 0:
            pegar(frame, self.vs, c.W / 2, self.cy, escala=s)


class Cierre(Escena):
    def construir(self):
        c, u = self.ctx, self.ctx.u
        self.alto.append(Titulo(c, self.d.get("texto") or self.d.get("titulo") or "¡Sígueme para *más*!", base=84))
        tam = c.mh * 0.72
        self.bajo.append(MascotaAnim(c, c.W / 2, c.main[0] + c.mh * 0.4, tam, saludo=True, t0_global=self.t0))
        boton = self.d.get("boton", "Seguir +")
        fx = dict(c.st["texto"])
        if c.estilo == "minimal":
            fx = dict(color=(255, 255, 255))
        self.boton = tx.bloque(c.estilo, boton, c.fs(54), c.ancho,
                               fx=fx, caja=dict(color=self.acento if c.estilo != "neon" else (14, 4, 34), radio=0.6 if c.estilo in ("minimal", "neon") else 0.12,
                                                pad=0.55, borde=0.08 if c.estilo in ("comic", "pixel", "neon") else 0,
                                                color_borde=(0, 0, 0) if c.estilo == "comic" else (255, 241, 232) if c.estilo == "pixel" else self.acento))
        self.y_boton = c.main[1] - self.boton.shape[0] * 0.5
        self.eventos += [0.05, 0.6]

    def arriba_dibujar(self, frame, t):
        super().arriba_dibujar(frame, t)
        c = self.ctx
        s = pop(t, 0.6, 0.4)
        if s > 0:
            pulso = 1 + 0.05 * max(0, math.sin((t - 0.6) * 2 * math.pi * 1.1)) if t > 1.0 else 1
            pegar(frame, self.boton, c.W / 2, self.y_boton, escala=s * pulso)


CLASES = dict(gancho=Gancho, personaje=Personaje, lista=Lista, dato=Dato, comparacion=Comparacion, cierre=Cierre)


def crear_escena(ctx, datos, palabras, dur, t0, i):
    return CLASES[datos.get("tipo", "personaje")](ctx, datos, palabras, dur, t0, i)


# ---------------------------------------------------------------- subtítulos
def limpiar_palabra(w):
    return re.sub(r"[,.;:]+$", "", w.replace("*", ""))


def trozos_subtitulos(palabras, max_palabras=3, max_chars=18):
    trozos, act = [], []
    for k, (w, a, b) in enumerate(palabras):
        if act:
            chars = sum(len(x[0]) + 1 for x in act) + len(w)
            corte = (len(act) >= max_palabras or chars > max_chars or re.search(r"[.?!…,;:]$", act[-1][0])
                     or a - act[-1][2] > 0.32)
            if corte:
                trozos.append(act)
                act = []
        act.append((w, a, b))
    if act:
        trozos.append(act)
    return trozos


class Subtitulos:
    def __init__(self, ctx, palabras):
        self.ctx = ctx
        self.trozos = trozos_subtitulos(palabras)
        self.ini = [tr[0][1] for tr in self.trozos]
        self.fin = []
        for i, tr in enumerate(self.trozos):
            fin = tr[-1][2] + 0.35
            if i + 1 < len(self.trozos):
                fin = min(fin, self.trozos[i + 1][0][1])
            self.fin.append(fin)
        self.cache = {}

    def _sprite(self, i, hl):
        key = (i, hl)
        if key in self.cache:
            return self.cache[key]
        c = self.ctx
        st = c.st
        toks = [(limpiar_palabra(w).upper() if st["mayusculas"] else limpiar_palabra(w), False) for w, _, _ in self.trozos[i]]
        size = c.fs(66)
        modo = st["subtitulos"]
        acento = st["acentos"][0]
        if modo == "pildora":
            spr = tx.bloque(c.estilo, None, size, c.ancho, fx=dict(color=st["texto"]["color"]), toks=toks,
                            colores={hl: (255, 255, 255)}, resaltes={hl: acento})
        elif modo == "trazo":
            fx = dict(st["texto"])
            fx["trazo"] = 0.13
            spr = tx.bloque(c.estilo, None, size, c.ancho, fx=fx, toks=toks, colores={hl: acento})
        elif modo == "caja":
            spr = tx.bloque(c.estilo, None, size, c.ancho, fx=st["texto"], toks=toks, colores={hl: acento},
                            caja=dict(color=(0, 0, 0), borde=0.125, color_borde=(255, 241, 232), pad=0.6))
        else:
            fx = dict(st["texto"])
            fx["brillo"] = 0.12
            spr = tx.bloque(c.estilo, None, size, c.ancho, fx=fx, toks=toks, colores={hl: acento})
        self.cache[key] = spr
        return spr

    def dibujar(self, frame, t):
        c = self.ctx
        for i, (a, b) in enumerate(zip(self.ini, self.fin)):
            if a <= t < b:
                tr = self.trozos[i]
                hl = 0
                for k, (_, wa, _) in enumerate(tr):
                    if wa <= t:
                        hl = k
                s = 0.88 + 0.12 * ease_out_back(clamp((t - a) / 0.14))
                pegar(frame, self._sprite(i, hl), c.W / 2, c.y_subs, escala=s)
                return

    def srt(self):
        def fmt(x):
            ms = int(round(x * 1000))
            h, ms = divmod(ms, 3600000)
            m, ms = divmod(ms, 60000)
            s, ms = divmod(ms, 1000)
            return f"{h:02}:{m:02}:{s:02},{ms:03}"
        # para el .srt se agrupan trozos en líneas más largas (mejor para lectores)
        lineas, act = [], []
        for tr in self.trozos:
            act += tr
            if len(" ".join(w for w, _, _ in act)) > 32 or re.search(r"[.?!…]$", act[-1][0]):
                lineas.append(act)
                act = []
        if act:
            lineas.append(act)
        out = []
        for n, l in enumerate(lineas, 1):
            out.append(f"{n}\n{fmt(l[0][1])} --> {fmt(l[-1][2] + 0.2)}\n{' '.join(w.replace('*', '') for w, _, _ in l)}\n")
        return "\n".join(out)
