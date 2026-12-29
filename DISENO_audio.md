# Audio (complemento de DISENO.md)

Actualizar este archivo cuando cambien `audio.py`, `sonidos.py` o los sonidos del juego.

| Archivo | Qué hace |
|---|---|
| `audio.py` | Buses, mezclas, canales, sonido posicional y oclusión |
| `sonidos.py` | Catálogo; `sounds/<nombre>.wav/.ogg` o sonido sintetizado |

- Buses: `musica`, `ambiente`, `juego`, `interfaz`, bajo `master`. Volúmenes en `audio.json`.
- Mezclas: `normal`, `pausa`, `combate`, `transicion` (`MEZCLAS`). El juego usa `normal` y `pausa`.
- 32 canales: 4 ambiente, 2 música, 3 interfaz, 23 juego. Si se llenan, se roba la voz menos importante.
- Variantes: `sounds/<nombre>_1.wav`, `_2`...

## Sonidos
| Nombre | Cuándo |
|---|---|
| `paso_piedra`, `paso_madera`, `paso_baldosa`, `paso_pasto` | Según `data-floor`; otro piso suena a piedra |
| `puerta`, `teleport` | `World.events`; `teleport` también en las escaleras |
| `portal` | Bucle posicional en cada portal |
| `cueva`, `viento` | Ambiente: viento si se entra a la sala sobre `pasto` |
| `clic` | Interfaz y recoger la llave |
| `disparo`, `golpe`, `dolor`, `muerte` | Combate; `juego.registrar_sonidos` los sintetiza |

- Los cuatro de combate no leen archivos de `sounds/`: se añaden al catálogo desde `juego.py`.
  Moverlos a `sonidos.py` cuando haya audio definitivo.
- Sin archivo ni sintetizador, `cargar()` falla.
- Cada pared cruzada deja el 55 % del volumen (mínimo 20 %). Cuentan también coral y muros `vacio`.
- El "oído" de los enemigos es aparte: usa distancia de recorrido (`ruido` de cada arma en `armas.py`).
- Controles: `P` pausa, `[` y `]` volumen general.

## Voces de enemigos
- `voces.registrar` crea `<tipo>_{paso,alerta,ataca,dolor,muerte}` en el bus `juego`, posicionales.
- El timbre sale de `Tipo.voz` (tono, ruido, chasquidos) en `bestiario.py`.
- `sounds/<tipo>_<evento>.wav` reemplaza al sintetizado.
- Los eventos los anota cada enemigo al cambiar de estado y cada 0.6 m recorridos.

## Ideas sin implementar
- Señales audibles del nivel de odio.
- Ambiente por profundidad y efecto bajo el agua.
