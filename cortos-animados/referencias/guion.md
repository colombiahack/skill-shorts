# Formato del guion

Un guion es un archivo JSON con opciones generales y una lista de `escenas`.

```json
{
  "titulo": "Tu *cerebro* gasta más de lo que crees",
  "estilo": "minimal",
  "formato": "9:16",
  "mascota": "blob",
  "color_mascota": "#FF8A65",
  "voz": "es_MX-claude-high",
  "velocidad": 1.0,
  "musica": true,
  "escenas": [ ... ]
}
```

| Campo | Obligatorio | Descripción |
|---|---|---|
| `titulo` | sí | Nombre de la carpeta de salida y texto de las portadas. Admite `*acento*`. |
| `estilo` | no | `minimal`, `comic`, `pixel` o `neon`. |
| `formato` | no | `9:16` (Shorts/Reels/TikTok), `4:5` (feed), `1:1`, `16:9` (YouTube). |
| `mascota` | no | `blob`, `gato`, `robot` o `fantasma`. |
| `color_mascota` | no | Color hex. Si falta, usa el color del estilo. |
| `voz` | no | Voz de Piper (ver tabla). |
| `velocidad` | no | 0.6 a 1.6. 1.1 suena más ágil para shorts. |
| `musica` | no | `false` para quitar la música. |

## Tipos de escena

Todas llevan `tipo` y `narracion` (lo que dice la voz). La duración de cada escena se ajusta sola a la narración.

### `gancho` — abrir con fuerza
```json
{"tipo": "gancho", "texto": "¿Tu *cerebro* gasta tanta energía?", "narracion": "¿Sabías que tu cerebro gasta muchísima energía, aunque estés quieto?"}
```
`texto`: frase grande que aparece palabra por palabra (≤ 8 palabras). La mascota reacciona sorprendida.

### `personaje` — la mascota explica
```json
{"tipo": "personaje", "titulo": "Es un *motor* interno", "narracion": "El ronroneo nace en la laringe..."}
```
`titulo` opcional. La mascota ocupa el centro y mueve la boca con la voz.

### `lista` — pasos, consejos, razones
```json
{"tipo": "lista", "titulo": "Por eso *cuídalo* así", "items": ["Duerme siete horas", "Toma agua", "Camina diez minutos"],
 "narracion": "Para cuidarlo: duerme siete horas, toma agua y camina diez minutos."}
```
1 a 5 `items` (ideal 3). Cada ítem aparece cuando la voz dice su primera palabra importante, así que **empieza cada ítem con una palabra que también esté en la narración**.

### `dato` — una cifra que impacta
```json
{"tipo": "dato", "valor": "20%", "etiqueta": "de la energía de tu cuerpo", "narracion": "Usa cerca del veinte por ciento de la energía de tu cuerpo."}
```
`valor` cuenta desde cero hasta la cifra ("20%", "1.500", "3,5 km", "x10", "1958"). `etiqueta` y `titulo` opcionales.

### `comparacion` — antes/después, mito/realidad, A vs B
```json
{"tipo": "comparacion", "titulo": "Pequeños cambios",
 "izquierda": {"titulo": "Antes", "puntos": ["Cansancio", "Poca memoria"]},
 "derecha": {"titulo": "Después", "puntos": ["Más energía", "Mejor foco"]},
 "narracion": "Pasas del cansancio y la poca memoria, a tener más energía y mejor foco."}
```
Máximo 3 puntos por lado, de 1–3 palabras cada uno.

### `cierre` — llamado a la acción
```json
{"tipo": "cierre", "texto": "¡Sígueme para *más* datos!", "boton": "Seguir +", "narracion": "Sígueme para más datos como este."}
```
La mascota saluda. `boton` opcional.

## Estructuras que funcionan

- **Dato curioso (25–35 s):** gancho → dato → personaje → cierre
- **Top 3 / consejos (30–45 s):** gancho → lista → personaje → cierre
- **Mito vs realidad (30–40 s):** gancho → comparacion → dato → cierre
- **Explicación (40–60 s):** gancho → personaje → lista → dato → comparacion → cierre

## Escribir para la voz

- Frases cortas; la coma hace una pausa breve y el punto una más larga.
- Escribe números, siglas y símbolos como se pronuncian: "tres D", "veinte por ciento", "mil novecientos cincuenta y ocho".
- Evita emojis y paréntesis en la narración.

## Voces disponibles (Piper, gratis y locales)

| `voz` | Acento |
|---|---|
| `es_MX-claude-high` | México, masculina (por defecto) |
| `es_AR-daniela-high` | Argentina, femenina |
| `es_MX-ald-medium` | México, masculina |
| `es_ES-davefx-medium` | España, masculina |
| `es_ES-sharvard-medium` | España |

Una voz nueva se descarga sola la primera vez que se usa (necesita internet).

## Estilos

| Estilo | Look | Música |
|---|---|---|
| `minimal` | Pasteles suaves, tarjetas blancas, tipografía Montserrat | Lo-fi tranquilo |
| `comic` | Rayos y trama de puntos, contornos negros, Bangers | Ukelele alegre |
| `pixel` | Arte de 8 bits con paleta PICO-8, Press Start 2P | Chiptune |
| `neon` | Synthwave: sol, rejilla en movimiento, brillo, Audiowide | Synthwave |
