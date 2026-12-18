# 🎬 Cortos animados — skill gratis para crear shorts en español

Dale un tema a tu agente (Claude Code, Codex o cualquiera que lea skills) y te devuelve un **short animado y narrado en español**: guion, voz, una mascota que mueve la boca al hablar, música original, subtítulos y portadas. Todo corre en tu computador, sin suscripciones ni servidores.

![Los cuatro estilos](cortos-animados/assets/demo.gif)

## Qué incluye

- **4 estilos visuales:** `minimal`, `comic`, `pixel` y `neon`, cada uno con su tipografía, fondo animado, transiciones y música.
- **4 mascotas:** `blob`, `gato`, `robot` y `fantasma`, con parpadeo, rebote y boca sincronizada con la voz.
- **6 tipos de escena:** gancho, personaje, lista, dato (con contador), comparación y cierre.
- **Voz neuronal en español** con [Piper](https://github.com/OHF-Voice/piper1-gpl): México, Argentina o España. Si no hay voz disponible, usa la del sistema o sale con música y subtítulos.
- **Música y efectos generados por código** (lo-fi, ukelele, chiptune y synthwave): no hay derechos de autor de terceros.
- **Subtítulos tipo karaoke** dentro del video, más un archivo `.srt`.
- **Formatos** 9:16, 4:5, 1:1 y 16:9.
- **Salida:** `video.mp4` (H.264 + AAC), 3 portadas PNG, `subtitulos.srt` y el guion usado.
- **Rápido:** en nuestras pruebas, un short de 30 s en 1080p se renderizó en unos 20 s usando 2 núcleos de CPU, sin tarjeta gráfica.

![Cuadros de ejemplo](cortos-animados/assets/estilos.png)

## Instalación

Necesitas **Python 3.10 o superior** (recomendado 3.12) y **git**. No hace falta instalar ffmpeg aparte.

### Claude Code

macOS / Linux:

```bash
git clone https://github.com/colombiahack/skill-shorts
mkdir -p ~/.claude/skills
cp -r skill-shorts/cortos-animados ~/.claude/skills/
python3 ~/.claude/skills/cortos-animados/scripts/instalar.py --probar
```

Windows (PowerShell):

```powershell
git clone https://github.com/colombiahack/skill-shorts
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse skill-shorts\cortos-animados "$HOME\.claude\skills\"
python "$HOME\.claude\skills\cortos-animados\scripts\instalar.py" --probar
```

`instalar.py` crea un entorno virtual dentro de la skill, instala las librerías, descarga la voz (unos 110 MB, una sola vez) y, con `--probar`, crea un video de prueba en `./shorts/prueba/`.

### Otros agentes (Codex, etc.)

Copia la carpeta `cortos-animados/` a donde tu agente busque skills y ejecuta `scripts/instalar.py`.

### App de Claude

Comprime la carpeta `cortos-animados/` en un `.zip` y súbela como skill, si tu plan lo permite. Ten en cuenta que ahí la descarga de la voz puede estar bloqueada por la configuración de red; en ese caso el video sale con música y subtítulos.

## Uso

Pídele a tu agente algo como:

> Hazme un short sobre por qué los gatos ronronean, estilo cómic, con la mascota gato.

El agente escribe el guion, revisa una vista previa y renderiza el video. También puedes usarlo a mano:

```bash
python scripts/crear_short.py ejemplos/gatos.json                 # video completo
python scripts/crear_short.py ejemplos/gatos.json --vista-previa  # un cuadro por escena
python scripts/crear_short.py ejemplos/gatos.json --calidad rapida --sin-voz
```

El formato del guion está en [`cortos-animados/referencias/guion.md`](cortos-animados/referencias/guion.md) y hay ejemplos en [`cortos-animados/ejemplos/`](cortos-animados/ejemplos/).

## Estructura

```
cortos-animados/
├── SKILL.md              instrucciones para el agente
├── referencias/guion.md  formato del guion, tipos de escena, voces
├── scripts/
│   ├── instalar.py       instalación y verificación
│   ├── crear_short.py    guion.json → video
│   └── motor/            render, voz, música, mascotas, estilos
├── ejemplos/             un guion por estilo
├── fuentes/              tipografías con licencia OFL
└── assets/               imágenes del README
```

## Licencias

- Código: MIT. Puedes usarlo, modificarlo y compartirlo.
- Fuentes (Montserrat, Bangers, Press Start 2P y Audiowide): SIL Open Font License 1.1.
- Piper (GPL-3.0) y las voces no van dentro del repo; se descargan al instalar. Revisa la licencia de cada voz en su ficha de [Hugging Face](https://huggingface.co/rhasspy/piper-voices) antes de usarla con fines comerciales.
- Los videos que crees son tuyos.
