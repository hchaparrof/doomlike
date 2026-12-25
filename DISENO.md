# Documento de diseño

Fuente de verdad del formato de mapas y del diseño. Si cambia `svg_map.py`, `world.py`
o `textures.py`, hay que actualizar este archivo en el mismo cambio.

## 1. Archivos
| Archivo | Qué hace |
|---|---|
| `main.py` | Bucle, controles, minimapa. `python main.py ruta.svg` |
| `world.py` | Colisiones, puertas, portales, caché de niveles |
| `svg_map.py` | SVG → segmentos, zonas, puertas, portales, jugador |
| `gpu.py`, `shaders.wgsl`, `effects.wgsl` | Raycaster y efectos |
| `textures.py` | `textures/<nombre>.png` o textura generada |
| `cascarones.py` | Genera `cascarones/*.svg` |
| `llenar.py` | Llena los cascarones en memoria |
| `paredes.py` | Engrosa las paredes (uniones en inglete) para el raycaster |
| `jugar.py` | Partida nueva; `python jugar.py [semilla]` |
| `ruido.py` | Prototipo de Colab (ruido, grafo, PageRank); no lo usa el motor |

## 2. Formato SVG
- Escala: `data-scale` en `<svg>`, unidades por metro (por defecto 64). `y` crece hacia abajo.
- Coordenadas de paredes **positivas** (el mapa de zonas empieza en 0,0).
- Ángulos en grados: 0 = este, 90 = sur, -90 = norte.

| Elemento | Cómo marcarlo | Efecto |
|---|---|---|
| Pared | `line`, `rect`, `polyline`, `polygon`, `path` sin clase especial; también `circle` y `ellipse` | Un segmento por tramo |
| Jugador (obligatorio) | `circle id="player" cx cy data-angle` | Punto de inicio |
| Puerta | `class="door"` en una figura de pared | Se encoge hacia su primer punto |
| Zona | `class="zone" data-floor data-ceiling` | Texturas; la última dibujada gana |
| Portal | `circle class="portal" cx cy r data-target data-x data-y data-angle` | Carga otro mapa |
| Ancla | `circle class="ancla" data-lado="N/S/O/E"` | Posible puerta (solo `llenar.py`) |
| Aparición | `circle class="spawn" data-kind="enemigo/objeto"` | Reservado; el motor lo ignora |

Detalles:
- `path`: `M L H V C S Q T A Z`. En arcos, separar las banderas con espacios.
- Las curvas se trocean en tramos de unos 0.35 m (`PASO` en `svg_map.py`).
- `rect` admite esquinas redondas (`rx`, `ry`). `ancla` y `spawn` nunca son paredes.
- Color de pared: `stroke` o `fill` en `#rrggbb`, por atributo o `style`; se hereda.
- `transform` (translate, scale, rotate, matrix) se hereda por `<g>`.
- `defs`, `metadata` y `clipPath` se ignoran.
- Texturas incluidas: `piedra`, `madera`, `baldosa`, `pasto`, `portal`.
- `data-target` es relativo a la carpeta del mapa actual; `data-x/y` van en unidades SVG.
- `llenar.py` lee las anclas sin aplicar `transform`: al editar a mano (p. ej. en Inkscape),
  deben seguir siendo `circle` sin transformaciones.

## 3. Medidas del motor
- Medio grosor de pared: 0.1 m. El jugador queda a 0.35 m o más del eje.
- Separación mínima entre ejes de paredes en el generador: 1.2 m.
- Máximo 4096 caras = 1024 segmentos.
- Colisiones: CPU (`world.py`), distancia a cada segmento. Rayos: GPU, contra 4 caras por segmento.
- Puerta: se usa con `E` o se abre al tocarla.

## 4. Diseño del juego
### Decidido
- Roguelike tipo Wolfenstein 3D con mapas SVG.
- Cascarones estáticos; el interior se genera en cada partida y no se guarda.
- Salas inconexas, con transición animada estilo Resident Evil.
- Se puede pasar por una sala sin derrotar a todos los enemigos.

### En consideración
- Antorcha como recurso que condiciona el tamaño de las salas.
- PageRank dinámico: las muertes dejan "calor" y cambian jefes y tiendas.
- Máximo 4 puertas por sala (las 4 anclas).
- 5 pisos con jefe final; tipos de sala: inicio, combate, tesoro, llave, santuario, salida.

### Abierto
- ¿Se puede volver a salas visitadas?
- ¿Centro en el combate o en la supervivencia y el sigilo?
- Forma de mostrar el mapa al jugador.

## 5. Generador
- Tamaños: chica 6 m, mediana 10 m, grande 14 m.
- Formas: cuadrado, octágono, cruz, ele, hexágono, reloj, nichos; curvas: rotonda, cápsula, trébol, ondas.
- Piezas: pilar, columna, arco, muro, ele, biombo. Un ruido suave decide dónde se agrupan.
- Como ninguna pieza queda a menos de 1.2 m de otra pared, no crea pasos bloqueados.
- Misma semilla y mismo cascarón dan el mismo interior.
- En `jugar.py`, el portal norte lleva a la sala siguiente.

## 6. Pendientes técnicos
- Sprites para enemigos y objetos (el buffer `hits` ya da la profundidad).
- Transición entre salas y conexiones generadas en juego.
- Estado de partida separado de `World`.
- `Renderer.cache` usa `id(level)`: vaciarla si se descartan niveles.
- El resplandor solo usa el primer portal del nivel.
- `lava` se aplica a todos los pisos.
