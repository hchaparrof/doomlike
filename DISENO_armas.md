# Armas en primera persona (complemento de DISENO.md)

Actualizar al cambiar la interfaz común. Lo propio de un arma va en `arma/<nombre>/`.
Daño, cadencia y munición siguen en `armas.py` (lógica pura); aquí solo está lo que se ve.

## Qué compartir al trabajar en un arma
Este archivo, `vista_arma.py`, `vista_arma.wgsl`, `armas.py` y **solo** su carpeta.

| Archivo | Responsabilidad |
|---|---|
| `vista_arma.py` | Carga, poses, estados, partículas de pantalla (sin GPU) |
| `pase_arma.py`, `vista_arma.wgsl` | Dibujo: entre la escena y el HUD, a resolución de ventana |
| `ver_arma.py` | Visor; `--captura` dibuja sin ventana |

## Carpeta
- `cuerpo.json`: `origen` y `tam` (pantalla de 600 de alto, centro x = 480), `puntos`
  (`boca` obligatorio) y `partes`, escritas de atrás hacia delante.
- `animaciones.json`: clips `reposo`, `sacar`, `guardar`, `disparo`, `vacio`.
- Vista: **desde atrás**, apuntando a la mira. `modelar.py` modela el arma en 3D (cajas y
  cilindros, `modelar_arma.py`) y la proyecta; genera `partes/`, los JSON y `efectos.wgsl`.
  Editar el modelo, no los archivos generados.
- Manos: comunes, en `arma/_manos/` (`dibujar.py`). Cada arma las coloca con `"en": [x, y]`.
- `partes/`: `.svg` o `.png` (manda el PNG; ojo, `.gitignore` excluye `*.png`), lienzo de 256.
  `x_n.svg` opcional: normales reales de `x`.
  Todas comparten lienzo: cada pieza se dibuja ya en su sitio.
- `conducta.py` (opcional): `Conducta.actualizar(arma, dt, municion)` cambia `arma.ajuste`
  (pose) y `arma.uniforme` (valor de los efectos).
- `efectos.wgsl` (opcional): `fn fx_nombre(uv, valor, base) -> vec4f`, igual que en enemigos.

| Clave de parte | Significado |
|---|---|
| `nombre`, `img` | Sin `img` es un pivote (mueve a sus hijas) |
| `padre`, `eje` | Jerarquía y punto de giro en el lienzo |
| `prof` | Cuánto se mueve la capa al andar y girar (paralaje entre piezas) |
| `relieve` | Paralaje dentro de la pieza; la altura se calcula del dibujo |
| `efecto`, `glow`, `alfa` | `fx_`, ignora luz, opacidad de reposo |

Pistas: `dx`, `dy`, `giro`, `escala`, `alfa`, repartidas en `dur`.
Eventos: `[t, "destello"]`, `[t, "sonido:x"]` (debe estar en `CATALOGO`),
`[t, "burbuja|chispa|humo", punto, n]`, `[t, "mundo:tipo", n]`.

## Estado
| Arma | Estado |
|---|---|
| pistola | articulada (arte provisional) |
| cuchillo, escopeta, lanzador | dibujo anterior en `hud.py` |

## Dos estilos en prueba
- `arma/pistola/` (3D proyectado) y `arma/pistola_2d/` (dibujada a mano, `dibujar.py`).
- El sufijo `_2d` marca la alternativa; `T` la alterna (`parche_estilo.py`) y el visor tiene botón.
- La 2D usa pistas `ancho` y `alto` (estirar y aplastar), dibujos que se alternan (fogonazo) y
  sus propias manos. `recargar` es solo visual: el juego no tiene recarga.
- Falta decidir cuál queda; la otra se borra.

## Decidido: 2D
La pistola va dibujada en 2D (`arma/pistola_2d/`, estilo por defecto). La 3D queda como referencia.

- La boca es la «punta del cursor»: lo más arriba y a la izquierda del arma, junto a la mira, y
  el eje del cañón pasa por ella. Se ajusta en el visor (flechas y Enter → `ajuste.json`).
- Piezas con volumen (cargadores, cartuchos): `tubos`. Un tubo son dos extremos con radio, la
  tapa visible y el giro sobre su eje: `[ax, ay, ra, bx, by, rb, cara, rodar]`. Sus partes llevan
  `tubo` y `papel` (`cuerpo`, `pegado`, `fondo_a/b`, `cara_a/b`, `mano`, `brazo`).
- Pistas nuevas: `sesgo`. El nivel del cargador muestra `municion / 40`.
