#!/usr/bin/env python3
"""Crea un short animado y narrado en español a partir de un guion JSON.

Uso:
    python crear_short.py guion.json                 # video completo
    python crear_short.py guion.json --vista-previa  # solo una hoja de cuadros (rápido)
    python crear_short.py guion.json --salida mi_carpeta --calidad rapida --sin-voz
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

import os
import subprocess

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

# Si existe el entorno creado por instalar.py, se usa automáticamente.
_VENV = RAIZ / ".venv"
_PY = _VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
if _PY.exists() and Path(sys.prefix).resolve() != _VENV.resolve() and not os.environ.get("CORTOS_SIN_VENV"):
    sys.exit(subprocess.run([str(_PY), str(Path(__file__).resolve()), *sys.argv[1:]]).returncode)

ESTILOS = ("minimal", "comic", "pixel", "neon")
MASCOTAS = ("blob", "gato", "robot", "fantasma")
FORMATOS = ("9:16", "4:5", "1:1", "16:9")
TIPOS = ("gancho", "personaje", "lista", "dato", "comparacion", "cierre")


def validar(g):
    errores = []
    if not isinstance(g, dict):
        return ["El guion debe ser un objeto JSON."]
    if g.get("estilo", "minimal") not in ESTILOS:
        errores.append(f"estilo debe ser uno de {ESTILOS}")
    if g.get("mascota", "blob") not in MASCOTAS:
        errores.append(f"mascota debe ser una de {MASCOTAS}")
    if g.get("formato", "9:16") not in FORMATOS:
        errores.append(f"formato debe ser uno de {FORMATOS}")
    c = g.get("color_mascota")
    if c and not re.fullmatch(r"#?[0-9a-fA-F]{6}", str(c)):
        errores.append("color_mascota debe ser un color hex como #FF8A65")
    v = g.get("velocidad", 1.0)
    if not isinstance(v, (int, float)) or not 0.6 <= v <= 1.6:
        errores.append("velocidad debe ser un número entre 0.6 y 1.6")
    esc = g.get("escenas")
    if not isinstance(esc, list) or not esc:
        errores.append("escenas debe ser una lista con al menos una escena")
        return errores
    for i, e in enumerate(esc, 1):
        t = e.get("tipo", "personaje")
        if t not in TIPOS:
            errores.append(f"escena {i}: tipo '{t}' no existe; usa {TIPOS}")
        if not str(e.get("narracion", "")).strip():
            errores.append(f"escena {i}: falta 'narracion'")
        if t == "lista" and not (isinstance(e.get("items"), list) and 1 <= len(e["items"]) <= 5):
            errores.append(f"escena {i}: 'items' debe ser una lista de 1 a 5 textos")
        if t == "dato" and not e.get("valor"):
            errores.append(f"escena {i}: falta 'valor' (ej. \"70%\")")
        if t == "comparacion":
            for lado in ("izquierda", "derecha"):
                if not isinstance(e.get(lado), dict) or not e[lado].get("titulo"):
                    errores.append(f"escena {i}: falta '{lado}' con 'titulo' y 'puntos'")
    return errores


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s.replace("*", "")).strip("-").lower()
    return s[:50] or "short"


def main():
    ap = argparse.ArgumentParser(description="Crea un short animado y narrado en español.")
    ap.add_argument("guion", help="ruta al guion .json")
    ap.add_argument("--salida", help="carpeta de salida (por defecto ./shorts/<titulo>)")
    ap.add_argument("--calidad", choices=("alta", "rapida"), default="alta", help="alta = 1080p, rapida = 720p")
    ap.add_argument("--vista-previa", action="store_true", help="solo genera vista_previa.png con un cuadro por escena")
    ap.add_argument("--sin-voz", action="store_true", help="no narrar (solo música y subtítulos)")
    a = ap.parse_args()

    try:
        g = json.loads(Path(a.guion).read_text(encoding="utf-8"))
    except Exception as e:
        sys.exit(f"No se pudo leer el guion: {e}")
    errores = validar(g)
    if errores:
        sys.exit("El guion tiene errores:\n- " + "\n- ".join(errores))

    try:
        from motor.render import Produccion
    except ImportError as e:
        sys.exit(f"Faltan dependencias ({e.name}). Ejecuta primero: python {RAIZ / 'scripts' / 'instalar.py'}")
    salida = Path(a.salida) if a.salida else Path("shorts") / slug(g.get("titulo", "short"))
    prod = Produccion(g, salida, calidad=a.calidad, sin_voz=a.sin_voz or a.vista_previa)
    res = prod.ejecutar(solo_vista_previa=a.vista_previa)
    print("RESULTADO " + json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
