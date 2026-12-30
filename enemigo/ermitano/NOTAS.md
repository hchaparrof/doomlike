# Ermitaño
Vida 100, daño 22, coste 2, pisos 2, 4 y 5. Conducta propuesta, sin decidir.

Dormido parece una roca y despierta a 2.5 m. Vive en una casa que aguanta 60/90/132 de daño.

| Casa | Desde rango | Ataque | Defensa |
|---|---|---|---|
| caracola | 0 | pinzazo (0.45 s) | espalda y lados; — |
| barril | 1 | rueda hacia ti; si choca queda aturdido | espalda y lados; casi total al rodar |
| escafandra | 2 | cabezazo (0.8 s) | solo entra daño entero por la mirilla delantera |

Al romperse la casa huye desnudo 3.5 s (daño doble), se detiene 1 s y estrena otra distinta.
Solo lo hace una vez: la segunda casa rota lo deja sin protección, peleando.

## Las tres casas
Al recibir daño (o cada 6 s si ya las repartió) se esconde y pasa a otra de tres casas iguales.
La que ocupa tiembla 0.45 s antes de salir. Un disparo rompe una casa vacía; a la ocupada casi
no le entra daño. Si le rompes la suya, corre a recuperar una vacía.
`armas.py` avisa de cada disparo a los enemigos que definan `rayo(desde, hasta, pared)`.
