# Camarón
El enemigo común (pisos 1 a 5). Vida 45, daño 8, coste 1. Conducta propuesta, sin decidir.

| Rango | Dónde | Añade |
|---|---|---|
| 0 | pisos 1–2 | Se acerca en zigzag y da un zarpazo (aviso 0.3 s) |
| 1 | pisos 3–4 o sala furiosa | Espina; rodea en grupo, atacan 2 a la vez, esquiva al recibir daño (cada 3 s), frenesí de 3 s si cae otro camarón |
| 2 | piso 5 o sala furiosa | Luces que laten; la primera esquiva deja una muda (solo visual, 2.5 s) |

- La sala furiosa (doble de odio) sube un rango, así que la conducta nueva puede aparecer antes.
- El grupo se forma con los camarones de la misma sala (lista compartida en `malla.banco`).
