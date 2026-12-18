"""Texto con efectos (trazo, sombra, brillo) renderizado a sprites premultiplicados.

En cualquier texto, las palabras entre *asteriscos* salen en el color de acento.
"""
import re
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .estilos import ESTILOS

FUENTES = Path(__file__).resolve().parents[2] / "fuentes"


@lru_cache(maxsize=64)
def fuente(estilo, size):
    st = ESTILOS[estilo]
    f = ImageFont.truetype(str(FUENTES / st["fuente"]), int(size))
    if st.get("peso"):
        try:
            f.set_variation_by_axes([st["peso"]])
        except Exception:
            pass
    return f


def tamano_fuente(estilo, base):
    st = ESTILOS[estilo]
    s = base * st["escala_fuente"]
    if estilo == "pixel":
        s = max(8, int(round(s / 8)) * 8)
    return int(round(s))


def tokens(texto, mayusculas=False):
    """'Hola *mundo* feliz' -> [('Hola', False), ('mundo', True), ('feliz', False)]"""
    texto = re.sub(r"([¿¡]+)\*(?=\S)", r"*\1", texto)
    out = []
    for i, parte in enumerate(re.split(r"\*", texto)):
        pegado = bool(parte) and not parte[0].isspace() and i > 0
        for k, w in enumerate(parte.split()):
            w = w.upper() if mayusculas else w
            # signos sueltos tras *palabra* se pegan a la palabra anterior: "*dormir*?" -> "dormir?"
            if k == 0 and pegado and out and not re.search(r"\w", w):
                out[-1] = (out[-1][0] + w, out[-1][1])
                continue
            out.append((w, i % 2 == 1))
    return out


def maquetar(toks, font, max_w, interlineado=1.12, espaciado=1.0):
    """Reparte palabras en líneas. Devuelve (ancho, alto, [(x, y, palabra, acento)])."""
    esp = font.getlength(" ") * espaciado
    asc, desc = font.getmetrics()
    lh = (asc + desc) * interlineado
    lineas, actual, ancho_act = [], [], 0.0
    for w, ac in toks:
        lw = font.getlength(w)
        nuevo = lw if not actual else ancho_act + esp + lw
        if actual and nuevo > max_w:
            lineas.append((actual, ancho_act))
            actual, ancho_act = [(w, ac, lw)], lw
        else:
            actual.append((w, ac, lw))
            ancho_act = nuevo
    if actual:
        lineas.append((actual, ancho_act))
    ancho = max((a for _, a in lineas), default=0)
    pos = []
    for li, (ws, a) in enumerate(lineas):
        x = (ancho - a) / 2
        for w, ac, lw in ws:
            pos.append((x, li * lh, w, ac, lw))
            x += lw + esp
    alto = len(lineas) * lh - (lh - (asc + desc))
    return ancho, alto, pos


def _sobre(dst, color, mask):
    """Compone una capa de color con máscara (float 0..1) sobre dst premultiplicado float."""
    m = mask[..., None]
    dst[..., :3] = np.array(color, np.float32) / 255.0 * m + dst[..., :3] * (1 - m)
    dst[..., 3:] = m + dst[..., 3:] * (1 - m)


def bloque(estilo, texto, size, max_w, fx=None, acento=None, colores=None, resaltes=None,
           caja=None, alinear="centro", toks=None, espaciado=None):
    """Renderiza un bloque de texto.

    fx: dict(color, trazo, color_trazo, sombra=(dx,dy), color_sombra, brillo, color_brillo, nitido)
        (trazo, sombra y brillo son proporciones del tamaño de letra)
    colores: {indice_palabra: color} para colorear palabras sueltas.
    resaltes: {indice_palabra: color} dibuja una píldora de ese color detrás de la palabra.
    caja: dict(color, borde, color_borde, pad) caja detrás de todo el bloque.
    """
    st = ESTILOS[estilo]
    fx = dict(st["texto"] if fx is None else fx)
    acento = acento or st["acentos"][0]
    nitido = fx.get("nitido", False)
    ss = 1 if nitido else 2
    if toks is None:
        toks = tokens(texto, st["mayusculas"])
    font = fuente(estilo, size * ss)
    if espaciado is None:
        espaciado = 1.7 if resaltes else 1.0
    inter = 1.6 if estilo == "pixel" else 1.12
    ancho, alto, pos = maquetar(toks, font, max_w * ss, interlineado=inter, espaciado=espaciado)
    if alinear == "izquierda":
        # recalcula x para alinear a la izquierda
        lineas = {}
        for p in pos:
            lineas.setdefault(p[1], []).append(p)
        nuevo = []
        esp = font.getlength(" ") * espaciado
        for y, ps in lineas.items():
            x = 0
            for _, _, w, ac, lw in ps:
                nuevo.append((x, y, w, ac, lw))
                x += lw + esp
        pos = nuevo

    S = size * ss
    trazo = int(round(fx.get("trazo", 0) * S))
    sdx, sdy = fx.get("sombra", (0, 0))
    sdx, sdy = int(round(sdx * S)), int(round(sdy * S))
    brillo = fx.get("brillo", 0) * S
    pad_caja = int((caja or {}).get("pad", 0) * S)
    pad = int(trazo + max(abs(sdx), abs(sdy)) + brillo * 2.2 + pad_caja + 0.12 * S) + 2
    if nitido:
        pad = int(np.ceil(pad / 8) * 8)
    W, H = int(ancho + 2 * pad), int(alto + 2 * pad)
    asc, _ = font.getmetrics()

    def mascara(indices=None, stroke=0, dx=0, dy=0):
        im = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(im)
        if nitido:
            d.fontmode = "1"
        for i, (x, y, w, ac, lw) in enumerate(pos):
            if indices is not None and i not in indices:
                continue
            d.text((pad + x + dx, pad + y + dy), w, font=font, fill=255,
                   stroke_width=stroke, stroke_fill=255)
        return np.asarray(im, np.float32) / 255.0

    capa = np.zeros((H, W, 4), np.float32)

    if caja:
        im = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(im)
        rect = (pad - pad_caja, pad - pad_caja * 0.75, pad + ancho + pad_caja, pad + alto + pad_caja * 0.75)
        if caja.get("borde"):
            bw = int(caja["borde"] * S)
            d.rectangle(rect, fill=255)
            _sobre(capa, caja["color_borde"], np.asarray(im, np.float32) / 255)
            im = Image.new("L", (W, H), 0)
            d = ImageDraw.Draw(im)
            rect = (rect[0] + bw, rect[1] + bw, rect[2] - bw, rect[3] - bw)
        if caja.get("radio"):
            d.rounded_rectangle(rect, int(caja["radio"] * S), fill=255)
        else:
            d.rectangle(rect, fill=255)
        _sobre(capa, caja["color"], np.asarray(im, np.float32) / 255 * caja.get("opacidad", 1.0))

    if resaltes:
        for i, col in resaltes.items():
            if i >= len(pos):
                continue
            x, y, w, ac, lw = pos[i]
            im = Image.new("L", (W, H), 0)
            d = ImageDraw.Draw(im)
            px, py = 0.13 * S, 0.06 * S
            bb = font.getbbox(w)
            d.rounded_rectangle((pad + x - px, pad + y + bb[1] - py * 2.2, pad + x + lw + px,
                                 pad + y + bb[3] + py * 2.2), int(0.22 * S), fill=255)
            _sobre(capa, col, np.asarray(im, np.float32) / 255)

    if brillo > 0:
        m = mascara(stroke=max(1, int(0.03 * S)))
        g = cv2.GaussianBlur(m, (0, 0), brillo)
        g = np.clip(g * 1.9, 0, 1)
        _sobre(capa, fx.get("color_brillo", acento), g)
        g2 = cv2.GaussianBlur(m, (0, 0), brillo * 0.35)
        _sobre(capa, fx.get("color_brillo", acento), np.clip(g2 * 1.2, 0, 1) * 0.8)

    if sdx or sdy:
        _sobre(capa, fx.get("color_sombra", (0, 0, 0)), mascara(stroke=trazo, dx=sdx, dy=sdy))
    if trazo:
        _sobre(capa, fx.get("color_trazo", (0, 0, 0)), mascara(stroke=trazo))

    # relleno: agrupa palabras por color
    grupos = {}
    for i, (x, y, w, ac, lw) in enumerate(pos):
        col = (colores or {}).get(i) or (acento if ac else fx.get("color", (255, 255, 255)))
        grupos.setdefault(tuple(col), set()).add(i)
    for col, idx in grupos.items():
        _sobre(capa, col, mascara(indices=idx))

    out = np.clip(capa * 255 + 0.5, 0, 255).astype(np.uint8)
    if ss > 1:
        out = cv2.resize(out, (W // ss, H // ss), interpolation=cv2.INTER_AREA)
    return out


def palabras(estilo, texto, size, max_w, fx=None, acento=None):
    """Para animar palabra por palabra: [(sprite, dx, dy)] con offsets desde el centro del bloque."""
    st = ESTILOS[estilo]
    toks = tokens(texto, st["mayusculas"])
    font = fuente(estilo, size)
    ancho, alto, pos = maquetar(toks, font, max_w, interlineado=1.6 if estilo == "pixel" else 1.12)
    out = []
    asc, desc = font.getmetrics()
    for (x, y, w, ac, lw) in pos:
        spr = bloque(estilo, None, size, max_w * 4, fx=fx, acento=acento, toks=[(w, ac)])
        cx = x + lw / 2 - ancho / 2
        cy = y + (asc + desc) / 2 - alto / 2
        out.append((spr, cx, cy))
    return out, alto
