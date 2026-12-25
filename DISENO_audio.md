## Audio (agregar a DISENO.md)

| Archivo | Qué hace |
|---|---|
| `audio.py` | Buses, mezclas, canales, posicional y oclusión |
| `sonidos.py` | Catálogo; `sounds/<nombre>.wav/.ogg` o sonido sintetizado |

- Buses: `musica`, `ambiente`, `juego`, `interfaz`, bajo `master`. Volúmenes en `audio.json`.
- Mezclas: `normal`, `pausa`, `combate`, `transicion` (`MEZCLAS` en `audio.py`).
- 32 canales: 4 ambiente, 2 música, 3 interfaz, 23 juego.
- `World.events` anota lo que ocurre; `Game` lo convierte en sonido.
- Los pasos dependen de `data-floor` de la zona.
- Controles: `P` pausa, `[` y `]` volumen general.
