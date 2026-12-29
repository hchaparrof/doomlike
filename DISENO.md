# Documento de diseño

Fuente de verdad del formato de mapas, la arquitectura y el diseño. **Todo cambio en el código
que altere lo aquí descrito se anota en el mismo cambio.** El audio está en `DISENO_audio.md`.

Estado: diciembre de 2026.

## 0. Para quien retome el trabajo (persona o asistente)
- Roguelike en primera persona, raycaster de columnas sobre mapas SVG, Python + wgpu.
- Partida: `python jugar.py [semilla]`. Un mapa suelto: `python main.py maps/nivel1.svg`
  (sin enemigos, armas ni HUD).
- Dependencias en `requirements.txt`.
- La sección 8 separa lo **decidido** de lo **propuesto**. No tratar una propuesta como decisión.
- El código todavía no refleja el diseño nuevo: usa llaves (no krill), no hay tienda.
- Antes de tocar renderizado, sprites o mapas, leer la sección 7 (reglas que no se deben romper).

## 1. Archivos
| Archivo | Qué hace |
|---|---|
| `jugar.py` | Entrada de la partida |
| `juego.py` | `Juego(main.Game)`: salas, combate, llave, escaleras, muerte, HUD |
| `partida.py` | Genera el piso actual: salas, portales, iconos, llave; mapa del piso |
| `red.py` | Grafo de salas y PageRank. Lógica pura |
| `algoritmos.py` | Algoritmos de red con interfaz común |
| `ver_red.py` | Visor interactivo de redes: `python ver_red.py` |
| `ver_salas.py` | Visor de salas: `python ver_salas.py` |
| `llenar.py` | Rellena un cascarón con piezas interiores |
| `cascarones.py` | Genera `cascarones/*.svg` |
| `main.py` | `Game` base: bucle, controles, minimapa de sala |
| `world.py` | Colisiones, puertas, portales, caché de niveles |
| `svg_map.py` | SVG → segmentos, zonas, puertas, portales, sprites, jugador |
| `enemigos.py` | Tipos, navegación, comportamiento. Lógica pura |
| `armas.py` | Armas, jugador, proyectiles, `Combate`. Lógica pura |
| `hud.py` | HUD 480×300 con pase wgpu propio |
| `gpu.py` | Renderizador |
| `shaders.wgsl` | Rayos (compute), escena, cielo, abismo, coral |
| `materials.wgsl` | Material por textura y paralaje |
| `effects.wgsl` | Portal, antorcha, lava, agua |
| `sprites.wgsl`, `sprites.py` | Sprites y su atlas |
| `paredes.py` | Cada segmento → prisma de 4 caras con uniones en inglete |
| `textures.py` | `textures/<nombre>.png` o textura generada |
| `audio.py`, `sonidos.py` | Ver `DISENO_audio.md` |
| `test_red.py` | Garantías de la red en 2000 semillas |
| `mapa_grande.py` | Mapa de estrés |
| `ruido.py` | Prototipo de Colab; el motor no lo usa |
| `parche_capas.py` | Parche ya aplicado; se puede borrar |
| `maps/gen/` | Salas rellenas de una versión anterior; el juego no las lee |

## 2. Formato SVG
- Escala: `data-scale` en `<svg>`, unidades por metro (64). `y` crece hacia abajo.
- Coordenadas de paredes **positivas** (el mapa de zonas empieza en 0,0).
- Ángulos en grados: 0 = este, 90 = sur, -90 = norte.

| Elemento | Cómo marcarlo | Efecto |
|---|---|---|
| Pared | `line`, `rect`, `polyline`, `polygon`, `path`, `circle`, `ellipse` sin clase especial | Un segmento por tramo |
| Jugador (obligatorio) | `circle id="player" cx cy data-angle` | Inicio |
| Puerta | `class="door"` | Se encoge hacia su primer punto |
| Zona | `class="zone" data-floor data-ceiling` | Texturas; la última dibujada gana |
| Portal | `circle class="portal" cx cy r data-target data-x data-y data-angle` | Carga otro mapa |
| Sprite | `circle class="sprite" data-sprite data-height data-width data-z data-glow` | Lámina que mira a la cámara |
| Ancla | `circle class="ancla" data-lado="N/S/O/E"` | Sitio de puerta de una sala |
| Aparición | `circle class="spawn" data-kind="enemigo/objeto"` | La usa `partida.py`; el motor la ignora |
| Material | `data-material` (se hereda) | Ver abajo |

Materiales especiales:
- `coral`: pared calada. Se ve a través, pero sigue siendo sólida para paso, balas y vista.
- `vacio`: muro invisible. Bloquea el paso; no se dibuja ni tapa la vista o las balas.
- Otro nombre: se usa como textura (si no existe el PNG, sale la de piedra).

Zonas especiales:
- `data-ceiling="cielo"`: cielo generado por shader. El piso 1 lo usa entero.
- `data-floor="abismo"`: foso con pinchos y profundidad. Para que no se pueda pisar, añadir
  además un contorno con `data-material="vacio"` (ejemplo en `maps/nivel1.svg`).

- `data-ceiling="cielo"` en solo una parte del techo abre un hueco por el que cae luz
  inclinada con cáusticas (`abierto` y `luz_cielo` en `effects.wgsl`; inclinación en `SOL`).
  La zona necesita también `data-floor`. Bajo agua, `abierto` aclara la superficie.
  En el juego puede servir de refugio o de trampa (idea sin decidir).

Detalles:
- Texturas fijas, en este orden: `piedra`, `madera`, `baldosa`, `pasto`, `portal`, `cielo`, `abismo`.
- `path`: `M L H V C S Q T A Z`. En arcos, separar las banderas con espacios.
- Las curvas se trocean en tramos de unos 0.35 m (`PASO`).
- `rect` admite `rx`, `ry`. Color de pared: `stroke` o `fill` `#rrggbb`, se hereda.
- `transform` se hereda por `<g>`. `defs`, `metadata`, `clipPath` se ignoran.
- `data-target` es relativo a la carpeta del mapa; `data-x/y` en unidades SVG.
- `llenar.py` y `partida.py` leen anclas y apariciones **sin aplicar `transform`**.
- `llenar.py` sobrescribe piso y techo de todas las zonas y el color de todo `stroke`:
  un abismo o material puesto en un cascarón se puede perder. Añadirlo después de llenar.
- Sprites: `textures/sprites/<nombre>.png` o `.svg`, 64×64.

## 3. Motor
- Medio grosor de pared 0.1 m; el jugador queda a 0.35 m o más del eje.
- Máximo 8192 caras = 2048 segmentos (`MAX_WALLS`).
- Altura: 0 piso, 1 techo, cámara en 0.5. Todas las paredes miden lo mismo.
- Colisiones en CPU; rayos en GPU. Solo caras delanteras.
- Cada columna guarda los 4 impactos más cercanos (`CAPAS`), para ver a través del coral.
  El patrón de huecos es la función `hueco`. Los sprites usan la profundidad de la pared opaca.
- Sprite con `glow` > 1.5: su silueta se ve a través de las paredes (tecla `F`, 4 s).
- `info` por pared: x = textura, y = es puerta, z = 1 coral, 2 vacío.
- Bits de `effects`: 1 resplandor de portal, 2 antorcha.
- `lava` y `agua` (altura fija 0.25) están **siempre activas** en `apply_effects`.
  El abismo no pasa por `apply_effects`.

## 4. Pisos y salas
- `RECETAS` (`partida.py`) define salas por piso y a qué pisos se baja: 7, 9, 10, 12, 14.
  `SALAS_POR_PISO` de `red.py` solo lo usan `red.py` y su prueba.
- El piso se genera al llegar; el anterior se descarta. No se puede subir.
- Misma semilla e id de piso = mismo piso. Rutas alternativas: hasta 3 valores en `sigue`.
- Cada sala ocupa una celda; puertas solo N/S/O/E con las vecinas (máximo 4).
- Algoritmo en `ALGORITMO` (`red.py`), por defecto `ramas`; `BUCLES` (0.25) añade conexiones
  entre vecinas sueltas. Disponibles: ramas, anillo, ocho, profundidad, mezcla, prim, kruskal,
  wilson, caminata. Un algoritmo nuevo es `f(n, rng) -> Trazado` registrado en `ALGORITMOS`.
- Tipos: inicio, combate, tesoro, llave, santuario, salida y jefe (último piso).
  La salida es lejana (callejón si lo hay), tiene una puerta libre para la escalera y cerrarla
  no aísla ninguna sala. El santuario sale del PageRank. `pagerank` admite `calor`.
- Tamaños: chica 8 m (inicio, tesoro), mediana 18 m (llave, santuario, salida),
  grande 24 m (jefe); combate mediana o grande.
- Llegada: 0.8 m hacia dentro del ancla (`ENTRADA`).
- La puerta a la salida queda cerrada (radio 0, candado) hasta tomar la llave del piso.
- Se puede volver a las salas; los enemigos quedan como estaban.
- Mapa del piso (`Tab`): visitadas rellenas, vecinas con borde. Cada puerta muestra un icono.

### Interiores
- `cascarones.py`: 11 formas (cuadrado, octágono, cruz, ele, hexágono, reloj, nichos, rotonda,
  cápsula, trébol, ondas) × 3 tamaños (8, 18, 24 m). Anclas a 0.8 m del borde.
- `llenar.py`: salas de 8 m casi vacías (refugio). Las demás toman un arquetipo (crater, anillo,
  flechas, ocho, reja, claro), coberturas al azar y coberturas extra para cortar líneas de
  más de 12 m. Las líneas sobre fosos se dejan a propósito.
- Las piezas son islas: 1.8 m entre ejes y con el borde, 3 m libres ante cada ancla. Se valida
  que las cuatro puertas estén conectadas. El límite de 12 m es un objetivo, no una garantía.
- Coral, fosos (`vacio` + `abismo`) y huecos de cielo los decide `llenar.py`.
- Apariciones: 1, 3 o 5 enemigos y un objeto. Misma semilla y cascarón = mismo interior.
- Nuevo arquetipo: función que recibe `Sala` y usa `poner`, `foso` o `claros`; se registra
  en `ARQUETIPOS`. `python ver_salas.py` para revisarlo.

## 5. Combate
Fauna de crustáceos (`enemigos.py`: `TIPOS`, `RANGOS`, `FAUNA`):

| Tipo | Vida | Daño | Pisos | Comportamiento / respuesta |
|---|---|---|---|---|
| camaron | 45 | 8 | 1–5 | básico, rápido, frágil |
| cangrejo | 140 | 18 | 1–3, 5 | lento; pinza izquierda (en pantalla) recibe 20 %: apuntar a su derecha |
| pistola | 60 | 10 | 2, 3, 5 | camarón que dispara al instante y retrocede |
| ermitano | 100 | 22 | 2, 4, 5 | parece roca; despierta a 2.5 m; el ruido no lo despierta |
| langosta | 90 | 14 | 3–5 | proyectil; al despertar alerta a la sala; máx. 1 |
| bogavante | 220 | 30 | 4, 5 | avisa y embiste en línea recta; si choca queda aturdido; máx. 1 |
| jefe | 600 | 18 | 5 | 3 proyectiles |

- Rangos por color (vida/daño/velocidad): pisos 1–2 coral, 3–4 rojo (×1.5/1.25/1.1),
  5 violeta (×2.2/1.5/1.2). Una sala con el doble de odio inicial sube un rango.
- Cangrejo, bogavante y jefe no se interrumpen. El cuchillo y la explosión ignoran el blindaje.
- Tienen **orientación** y giran a velocidad limitada (`giro`): se les puede rodear. El blindaje
  es el lado de la pinza grande según hacia dónde miran. Solo golpean lo que tienen delante.
- Estados: dormido, persigue, ataca, embiste, recupera, dolor, muerto.
- Navegación: rejilla de 0.25 m y un campo de distancias desde el jugador, compartido,
  recalculado como mucho cada 0.25 s. Ignora las puertas. Despiertan al ver (10 m) o por ruido.

### Sistema de enemigos
| Archivo | Responsabilidad |
|---|---|
| `bestiario.py` | **Único sitio de definición**: cifras, piezas del cuerpo, voz, colores, pisos, animaciones |
| `inventario.py` | Bloques, mochila, krill y botín por piso. Lógica pura |
| `odio.py` | Odio por sala y compra de criaturas. Lógica pura |
| `enemigos.py` | Navegación, comportamiento, orientación, cuadro y vista actuales, eventos de sonido |
| `arte.py` | Dibuja cada cuadro con piezas: patas, pinzas, antenas, percebes |
| `voces.py` | Sintetiza paso, alerta, ataca, dolor y muerte; `sounds/<tipo>_<evento>.wav` lo reemplaza |
| `ver_enemigos.py` | Visor: tipos, rangos, estados, rotación y voces |

- Cuadros `<tipo><rango>_<vista>_<estado><n>`; vistas `f` frente, `l` lado (se refleja con ancho
  negativo), `e` espalda. Se dibujan al entrar en la sala; un PNG con ese nombre en
  `textures/sprites/` reemplaza al generado.
- La langosta tiene una segunda capa que brilla (`<tipo><rango>_luz_<n>`).
- Límite de 256 imágenes por sala: hoy el peor caso ronda 180.
- Enemigo nuevo: entrada en `TIPOS` y en `FAUNA`. Comportamiento nuevo: `Enemigo._pensar`.

### Odio (`odio.py`)
- Al crear el piso se sortea un total entre `a` y `b` (`ODIO_PISO`: 8–14, 14–22, 22–32, 32–44, 44–60)
  y se reparte, redondeando hacia arriba, entre las salas de combate, llave y salida.
- Cada criatura cuesta odio (`COSTE` en `bestiario.py`): camaron 1, pistola 2, ermitano 2,
  cangrejo 3, langosta 3, bogavante 5. El jefe va aparte.
- Al entrar, el odio libre de la sala compra criaturas (tope vivo: 4, 10 o 14 según tamaño).
- Al matar, su odio pasa a otras salas, con preferencia por las cercanas (`CERCANIA`).
  Con `POR_MUERTE = 1` el total se conserva. Las salas visitadas reciben refuerzos al volver.
- Inicio, tesoro y santuario no tienen enemigos.
- Las posiciones salen de la malla de navegación (no de las apariciones de `llenar.py`).
- Se muestra «Odio aquí» en el HUD y el número en el mapa del piso (`Tab`).

### Inventario (`inventario.py`)
- Bloques de 4 elementos, 2 visibles; máximo 3. Contenido decidido al crearse; sellado hasta
  el santuario. Solo se sueltan bloques enteros (`Z` `X` `C`) y se recogen con `E` (máx. 6 por sala).
- Cada bloque tiene una **pista** (late, tintinea, gotea, cruje, está frío) que indica qué suele
  llevar (`PISTAS`). El dibujo del bulto también la muestra.
- Cada bloque quita un 8 % de velocidad.
- Krill: continuo, no se suelta. Cada 8 de krill (y cada huevo cargado) suman olor en metros
  (máx. 12): despierta enemigos a esa distancia de recorrido.
- Santuario de entrega: **la sala de inicio de cada piso** (provisional). Al entrar se abre todo.
  Restos, huevos y parásitos cambian el krill; vendas curan; balas; piezas y ofrendas se cuentan.
- Krill: `H` gasta 10 y cura 15 (provisional).
- Botín: 2 bloques en la sala de tesoro y a veces 1 en combate, llave y salida; más hondo, menos
  bloques y más valiosos (`PROFUNDIDAD`). Krill suelto en algunas salas de combate.
- Sin efecto todavía: piezas (injertos) y ofrendas. Morir lo pierde todo.
- Los sprites de suelo usan ranuras registradas la primera vez que se entra a la sala.

| Arma | Clase | Daño | Cadencia | Munición inicial |
|---|---|---|---|---|
| cuchillo | melee | 30 | 0.45 s | — |
| pistola | hitscan | 20 | 0.35 s | 40 balas |
| escopeta | hitscan ×8 | 9 | 0.9 s | 12 cartuchos |
| lanzador | proyectil, radio 1.6 | 70 | 1.1 s | 4 cargas |

- Provisional: cada baja da 8 balas, 2 cartuchos y 25 % de una carga.
- Jefe: hay que matarlo antes de tocar la meta. Al morir o ganar, `Enter` = partida nueva.

Controles: `WASD`/flechas, `E` puerta, `Espacio` atacar, `Q` o `3`–`6` arma, `F` sentido,
`Tab` mapa del piso, `E` recoger, `Z` `X` `C` soltar bloque, `H` comer krill, `M` minimapa, `1`/`2` efectos, `R` recargar shaders, `P` pausa,
`[` `]` volumen, `Esc` salir.

## 6. Cómo probar
- `python test_red.py`.
- `enemigos.py` y `armas.py` se prueban sin ventana: basta un nivel con arreglos `a`, `b`.
- Los shaders se pueden compilar y dibujar fuera de pantalla con una GPU por software
  (lavapipe/llvmpipe) y `wgpu`. Sirve para validar, no para medir rendimiento.
- Dentro del juego, `R` recarga los shaders y conserva los anteriores si hay error.

## 7. Reglas que no se deben romper
- El atlas y el buffer de sprites de una sala se fijan en su **primer dibujo**. Todos los
  sprites (incluidos nombres alternativos y ranuras para balas, `RANURAS` = 40) se añaden antes.
  Después solo se cambia `name` (uno ya registrado), `pos`, tamaño o `glow`. Ocultar: `height` 0.
- `Renderer.cache` y `sprite_buffers` usan `id(level)`: vaciarlos al descartar niveles.
- Un sonido nuevo debe estar en `CATALOGO` o `play` falla.
- `juego.py` envuelve `renderer.draw` (HUD) y reemplaza `main.draw_minimap` (mapa del piso).
- Cambiar el orden de `NAMES` obliga a cambiar `PASTO`, `PORTAL`, `CIELO`, `ABISMO` en WGSL.
- La lógica de `red.py`, `enemigos.py` y `armas.py` no debe depender de pygame ni de la GPU.

## 8. Diseño del juego
### Decidido
- Roguelike de desesperación; no compite como shooter de acción.
- Mundo marino, enemigos crustáceos y criaturas inventadas.
- Los pisos bajan de aguas superficiales al abismo: allí hay menos cosas y criaturas más extrañas.
- Inventario por bloques con parte visible y parte oculta; se abandonan bloques completos.
- Krill continuo y no abandonable.
- Ciclo inspirado en los extraction shooters: un NPC en el santuario, salir a buscar al laberinto.
- **Una sola moneda, krill**, con usos que compiten entre sí.
- En el santuario se compran cosas que duran solo ese piso; en el laberinto se necesita krill
  para hacer cosas.
- Enemigos muy duros; limpiar una sala es costoso y se puede huir o no pelear.
- Matar sube el odio en las demás salas.
- Se puede volver a las salas.
- Cascarones fijos, interior generado cada partida y no guardado.

### Deseado, sin implementar
- Faro o montaña en el cielo de los pisos 1 y 2 para orientar. En el 3 en adelante, no.
- Puntos débiles horizontales en enemigos.
- Columnas de distintas alturas. Marea y agua como mecánica.
- Partículas en GPU (nieve marina, burbujas, tinta, sedimento, plancton).
- Transición entre salas.

### Propuesto, sin decidir
- Krill también para bajar (cuota), en lugar de la llave.
- Santuario como sala de inicio y regreso con lo recogido.
- Injertos de crustáceo que dan y quitan, obtenidos al cazar la criatura.
- Entre partidas: conocimiento y desbloqueos, no estadísticas. Posibilidad de retirarse.
- Situaciones por sala: compuerta, nido dormido, carga pesada, atajo con guardián.
- Duración: victoria 35–45 min; primera victoria 8–15 h; consistencia 25–40 h.
- Unas 12 criaturas distintas, cada una con un problema y una respuesta propios.
- Escenario: ciudad hundida visitable con marea baja.
- Descartado: almejas como fuente de recursos.

### Abierto
- Qué se necesita para bajar de piso.
- Qué se conserva al morir.
- De dónde sale el krill y cómo se obtienen las mejoras.
- Quién es el NPC y por qué se baja.
- Tono: horror o extraño y melancólico.

## 9. Pendientes técnicos
- Probar el conjunto en hardware real: rendimiento del abismo, coral y pathfinding.
- Arte y sonidos provisionales.
- Tesoro y santuario sin contenido.
- El resplandor solo usa el primer portal del nivel.
- `lava` afecta a todos los pisos; `agua` no se puede variar desde Python.
- El sonido trata los muros `vacio` como paredes.
- El minimapa de sala dibuja los muros `vacio`.
- Escaleras de rutas distintas se ven iguales.
