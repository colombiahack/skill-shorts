---
name: cortos-animados
description: Crea shorts y reels animados y narrados en español (MP4 vertical con voz, mascota animada, música original, subtítulos y portadas) a partir de un tema. Úsala cuando pidan un short, reel, TikTok o video corto animado o explicativo en español.
---

# Cortos animados

Convierte un tema en un video corto animado: guion → voz en español → mascota que habla → música → subtítulos → MP4.
Todo corre en local y gratis. Las rutas de abajo son relativas a la carpeta de esta skill.

## 1. Preparar (solo la primera vez)

```bash
python scripts/instalar.py --verificar
```

Si dice `INCOMPLETO`, o la voz aparece "sin descargar", ejecuta `python scripts/instalar.py` (crea `.venv` dentro de la skill, instala dependencias y descarga la voz). Si la voz no se puede descargar, el video sale igual con música y subtítulos; avísale al usuario.

## 2. Definir el video

Necesitas el **tema**. Si el usuario no dice nada más, usa estos valores y menciónalos en una línea:

| Opción | Valores | Por defecto |
|---|---|---|
| `estilo` | `minimal`, `comic`, `pixel`, `neon` | `minimal` |
| `mascota` | `blob`, `gato`, `robot`, `fantasma` | `blob` |
| `formato` | `9:16`, `4:5`, `1:1`, `16:9` | `9:16` |
| Duración | 20–60 s (≈ 2,5 palabras por segundo) | 30–40 s |

## 3. Escribir el guion

Lee `referencias/guion.md` y escribe un `guion.json` en la carpeta de trabajo del usuario. Reglas clave:

- Primera escena `gancho` (pregunta o dato sorprendente en ≤ 8 palabras), última escena `cierre`.
- 4 a 7 escenas; cada `narracion` de 1–2 frases cortas, tono conversacional, de tú.
- En `narracion` escribe los números como se dicen ("veinte por ciento"); en `valor`, `items` y textos en pantalla usa cifras ("20%").
- Marca con `*asteriscos*` la palabra clave de cada texto en pantalla (sale en color de acento).
- Textos en pantalla cortos: títulos ≤ 6 palabras, ítems ≤ 5 palabras.

Hay ejemplos completos en `ejemplos/`.

## 4. Revisar antes de renderizar

```bash
python scripts/crear_short.py guion.json --vista-previa
```

Genera `shorts/<titulo>/vista_previa.png` (un cuadro por escena, en segundos). Ábrela y revisa que nada se corte, se encime o quede ilegible. Si algo falla, acorta el texto y repite.

## 5. Renderizar

```bash
python scripts/crear_short.py guion.json
```

Opciones: `--calidad rapida` (720p, para pruebas), `--sin-voz`, `--salida carpeta`. En un portátil normal tarda menos que la duración del video.

La salida en `shorts/<titulo>/`:
- `video.mp4` — el short (H.264 + AAC, listo para subir)
- `portada_1.png`, `portada_2.png`, `portada_3.png` — miniaturas
- `subtitulos.srt` — subtítulos para subir aparte
- `guion.json` — copia del guion usado

La última línea impresa es `RESULTADO {...}` con las rutas y el motor de voz usado (`piper`, `sistema` o `silencio`).

## 6. Entregar

Entrega el video y las portadas. Di en una línea qué estilo, mascota y voz se usaron, y ofrece un ajuste concreto (otro estilo, otra mascota, acortar).

## Problemas comunes

- **"Faltan dependencias"** → `python scripts/instalar.py`.
- **Voz `silencio`** → no hay internet para descargar la voz o Piper no se instaló; reintenta `instalar.py`.
- **Texto cortado o encimado** → acorta títulos e ítems; en `comparacion` usa máximo 3 puntos por lado.
- **Otra voz** → agrega `"voz": "es_AR-daniela-high"` al guion (lista en `referencias/guion.md`).
