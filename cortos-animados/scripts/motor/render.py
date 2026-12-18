"""Orquesta todo: voz -> tiempos -> audio -> cuadros -> MP4, subtítulos y portadas."""
import json
import math
import random
import subprocess
import tempfile
import time
import wave
from pathlib import Path

import cv2
import numpy as np

from . import musica
from .escenas import Contexto, Subtitulos, crear_escena
from .estilos import Decoracion, bloque_pixel, fondo, pixelar, transicion
from .util import hex_rgb, pegar, ruta_ffmpeg
from .voz import SR, Voz, narrar
from . import texto as tx

FORMATOS = {"9:16": (1080, 1920), "4:5": (1080, 1350), "1:1": (1080, 1080), "16:9": (1920, 1080)}
FPS = 30
T_TRANS = 0.22


def dimensiones(formato, calidad):
    W, H = FORMATOS[formato]
    if calidad == "rapida":
        W, H = int(W * 2 / 3) // 2 * 2, int(H * 2 / 3) // 2 * 2
    return W, H


def _escribir_wav(ruta, mono):
    est = np.clip(mono, -1, 1)
    est = np.stack([est, est], 1)
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((est * 32767).astype(np.int16).tobytes())


def _suavizar(x, n):
    if n <= 1:
        return x
    k = np.ones(n, np.float32) / n
    return np.convolve(x, k, mode="same")


class Produccion:
    def __init__(self, guion, salida, calidad="alta", sin_voz=False, avisar=print):
        self.g = guion
        self.salida = Path(salida)
        self.avisar = avisar
        self.estilo = guion.get("estilo", "minimal")
        self.W, self.H = dimensiones(guion.get("formato", "9:16"), calidad)
        col = guion.get("color_mascota")
        self.ctx = Contexto(self.estilo, self.W, self.H, FPS, guion.get("mascota", "blob"), hex_rgb(col) if col else None)
        self.semilla = sum(ord(ch) for ch in guion.get("titulo", "")) or 7
        self.voz = Voz(guion.get("voz"), guion.get("velocidad", 1.0), sin_voz=sin_voz, avisar=avisar)

    # ---------------------------------------------------------------- tiempos y audio
    def preparar(self):
        g, a = self.g, self.avisar
        a(f"Voz: {self.voz.motor}" + (f" ({self.voz.nombre})" if self.voz.motor == "piper" else ""))
        self.tomas = []
        t = 0.0
        pistas = []
        for i, esc in enumerate(g["escenas"]):
            audio, pals = narrar(self.voz, esc.get("narracion", ""))
            lead = 0.18 if i == 0 else 0.28
            dur = lead + len(audio) / SR + 0.42
            n_items = len(esc.get("items") or []) + sum(len((esc.get(k) or {}).get("puntos", [])) for k in ("izquierda", "derecha"))
            dur = max(dur, {"gancho": 2.0, "cierre": 2.4}.get(esc.get("tipo"), 1.8), 1.0 + 0.45 * n_items)
            pals = [(w, s + lead, e + lead) for w, s, e in pals]
            self.tomas.append(dict(datos=esc, t0=t, dur=dur, palabras=pals))
            pistas.append((t + lead, audio))
            t += dur
        self.total = t
        N = int(math.ceil(self.total * SR)) + SR
        voz = np.zeros(N, np.float32)
        for t0, au in pistas:
            i = int(t0 * SR)
            voz[i:i + len(au)] += au[:max(0, N - i)]
        if np.abs(voz).max() > 0:
            voz *= 0.92 / np.abs(voz).max()
        self.voz_pista = voz[:int(self.total * SR)]
        # envolvente para mover la boca (por cuadro)
        nf = int(math.ceil(self.total * FPS)) + 2
        hop = SR // FPS
        env = np.zeros(nf, np.float32)
        for f in range(nf):
            seg = self.voz_pista[f * hop:(f + 1) * hop]
            env[f] = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0
        ref = np.percentile(env[env > 1e-4], 90) if np.any(env > 1e-4) else 1
        lv = np.clip(env / (ref + 1e-6), 0, 1.2)
        self.boca = np.where(lv < 0.12, 0, np.clip(np.round(lv * 5), 1, 5)).astype(int)
        self.ctx.boca = lambda gt: int(self.boca[min(len(self.boca) - 1, max(0, int(gt * FPS)))])
        self.palabras = [(w, s + tm["t0"], e + tm["t0"]) for tm in self.tomas for w, s, e in tm["palabras"]]

    def construir(self):
        self.escenas = [crear_escena(self.ctx, tm["datos"], tm["palabras"], tm["dur"], tm["t0"], i)
                        for i, tm in enumerate(self.tomas)]
        self.subs = Subtitulos(self.ctx, self.palabras)
        rng = random.Random(self.semilla)
        self.fondos = [fondo(self.estilo, self.W, self.H, i, rng) for i in range(min(4, len(self.tomas)))]
        self.deco = Decoracion(self.estilo, self.W, self.H, random.Random(self.semilla))

    def mezclar_audio(self, ruta):
        n = len(self.voz_pista)
        mix = self.voz_pista.copy()
        if self.g.get("musica", True):
            m = musica.generar(self.estilo, self.total, self.semilla)[:n]
            env = _suavizar(np.abs(self.voz_pista), int(0.12 * SR))
            duck = 1 - 0.6 * np.clip(env / 0.04, 0, 1)
            duck = _suavizar(duck, int(0.1 * SR))
            hay_voz = np.abs(self.voz_pista).max() > 0
            mix[:len(m)] += m * (0.26 if hay_voz else 0.6) * duck[:len(m)]
        pop = musica.efecto_pop(self.estilo)
        whoosh = musica.efecto_whoosh(self.estilo, self.semilla)
        for k, (tm, esc) in enumerate(zip(self.tomas, self.escenas)):
            if k > 0:
                i = max(0, int((tm["t0"] - 0.12) * SR))
                seg = whoosh[:max(0, n - i)]
                mix[i:i + len(seg)] += seg * 0.35
            for te in esc.eventos:
                i = int((tm["t0"] + te) * SR)
                if 0 <= i < n:
                    seg = pop[:n - i]
                    mix[i:i + len(seg)] += seg * 0.22
        pico = np.abs(mix).max()
        if pico > 0.98:
            mix *= 0.98 / pico
        _escribir_wav(ruta, mix)

    # ---------------------------------------------------------------- cuadros
    def cuadro(self, k, t):
        """k: índice de escena, t: tiempo local."""
        esc = self.escenas[k]
        f = self.fondos[k % len(self.fondos)].copy()
        gt = self.tomas[k]["t0"] + t
        self.deco.dibujar(f, gt)
        esc.abajo_dibujar(f, t)
        if self.estilo == "pixel":
            f = pixelar(f, bloque_pixel(self.W))
        esc.arriba_dibujar(f, t)
        self.subs.dibujar(f, gt)
        return f

    def video(self, ruta_mp4, ruta_wav):
        ff = ruta_ffmpeg()
        if not ff:
            raise RuntimeError("No se encontró ffmpeg. Ejecuta scripts/instalar.py")
        cmd = [ff, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{self.W}x{self.H}", "-r", str(FPS),
               "-i", "-", "-i", str(ruta_wav), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
               "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(ruta_mp4)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        total = int(round(self.total * FPS))
        hechos, previo, inicio, ultimo_aviso = 0, None, time.time(), 0
        try:
            for k, tm in enumerate(self.tomas):
                nf = int(round((tm["t0"] + tm["dur"]) * FPS)) - int(round(tm["t0"] * FPS))
                ntr = int(T_TRANS * FPS)
                for j in range(nf):
                    f = self.cuadro(k, j / FPS)
                    if previo is not None and j < ntr:
                        f = transicion(self.estilo, previo, f, (j + 1) / (ntr + 1))
                    proc.stdin.write(f.tobytes())
                    hechos += 1
                    if j == nf - 1:
                        previo = f
                    pct = int(hechos * 100 / max(1, total))
                    if pct >= ultimo_aviso + 10:
                        ultimo_aviso = pct - pct % 10
                        self.avisar(f"Renderizando... {ultimo_aviso}% ({time.time() - inicio:.0f}s)")
            proc.stdin.close()
            proc.wait()
        except BrokenPipeError:
            proc.wait()
        if proc.returncode != 0:
            raise RuntimeError("ffmpeg falló al codificar el video")

    # ---------------------------------------------------------------- portadas
    def portadas(self):
        c, W, H = self.ctx, self.W, self.H
        titulo = self.g.get("titulo") or self.g["escenas"][0].get("texto", "")
        rng = random.Random(self.semilla + 3)
        rutas = []
        for v in range(3):
            f = fondo(self.estilo, W, H, v + 1, rng)
            self.deco.dibujar(f, 2.0 + v)
            if v == 0:
                tam, cx, cy, ty, base = min(W, H) * 0.62, W / 2, H * 0.66, H * 0.24, 120
            elif v == 1:
                tam, cx, cy, ty, base = min(W, H) * 0.5, W * 0.5, H * 0.3, H * 0.66, 120
            else:
                tam, cx, cy, ty, base = min(W, H) * 0.38, W * 0.72, H * 0.8, H * 0.42, 140
            m = c.mascota(int(tam))
            spr = m.sprite(0 if v != 1 else 3, 0, 75 if v == 0 else None, "sorpresa" if v == 2 else "normal")
            pegar(f, spr, cx, cy)
            if self.estilo == "pixel":
                f = pixelar(f, bloque_pixel(W))
            size = c.fs(base)
            spr_t = tx.bloque(self.estilo, titulo, size, W * 0.86, caja=c.caja_texto())
            while spr_t.shape[0] > H * 0.36 and size > 40:
                size = int(size * 0.88)
                if self.estilo == "pixel":
                    size = max(8, size // 8 * 8)
                spr_t = tx.bloque(self.estilo, titulo, size, W * 0.86, caja=c.caja_texto())
            pegar(f, spr_t, W / 2, ty)
            ruta = self.salida / f"portada_{v + 1}.png"
            cv2.imwrite(str(ruta), cv2.cvtColor(f, cv2.COLOR_RGB2BGR))
            rutas.append(ruta)
        return rutas

    # ---------------------------------------------------------------- vista previa
    def vista_previa(self, ruta):
        thumbs = []
        for k, tm in enumerate(self.tomas):
            f = self.cuadro(k, min(tm["dur"] - 0.05, max(1.6, tm["dur"] * 0.85)))
            th = cv2.resize(f, (self.W // 3, self.H // 3), interpolation=cv2.INTER_AREA)
            cv2.putText(th, f"{k + 1}", (12, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 5, cv2.LINE_AA)
            cv2.putText(th, f"{k + 1}", (12, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 0), 2, cv2.LINE_AA)
            thumbs.append(th)
        cols = min(4, len(thumbs))
        filas = []
        for i in range(0, len(thumbs), cols):
            fila = thumbs[i:i + cols]
            while len(fila) < cols:
                fila.append(np.full_like(thumbs[0], 255))
            filas.append(np.hstack(fila))
        cv2.imwrite(str(ruta), cv2.cvtColor(np.vstack(filas), cv2.COLOR_RGB2BGR))

    # ---------------------------------------------------------------- todo
    def ejecutar(self, solo_vista_previa=False):
        self.salida.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        self.preparar()
        self.construir()
        if solo_vista_previa:
            ruta = self.salida / "vista_previa.png"
            self.vista_previa(ruta)
            self.avisar(f"Vista previa: {ruta}")
            return dict(vista_previa=str(ruta))
        self.avisar(f"Duración: {self.total:.1f}s · {len(self.tomas)} escenas · {self.W}x{self.H}")
        with tempfile.TemporaryDirectory() as td:
            wav = Path(td) / "audio.wav"
            self.mezclar_audio(wav)
            mp4 = self.salida / "video.mp4"
            self.video(mp4, wav)
        (self.salida / "subtitulos.srt").write_text(self.subs.srt(), encoding="utf-8")
        portadas = self.portadas()
        (self.salida / "guion.json").write_text(json.dumps(self.g, ensure_ascii=False, indent=2), encoding="utf-8")
        self.avisar(f"Listo en {time.time() - t0:.0f}s: {mp4}")
        return dict(video=str(mp4), subtitulos=str(self.salida / "subtitulos.srt"),
                    portadas=[str(p) for p in portadas], duracion=round(self.total, 1), voz=self.voz.motor)
