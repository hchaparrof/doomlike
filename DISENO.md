# Documento de diseño

Fuente de verdad del formato de mapas, la arquitectura y el diseño. **Todo cambio en el código
que altere lo aquí descrito se anota en el mismo cambio.**

| Trabajo en | Leer además |
|---|---|
| Audio | `DISENO_audio.md` |
| Enemigos (modelo, animación, conducta, efectos) | `DISENO_enemigos.md` y `enemigo/<nombre>/NOTAS.md` |

Estado: diciembre de 2026.

## 0. Para quien retome el trabajo (persona o asistente)
- Roguelike en primera persona, raycaster de columnas sobre mapas SVG, Python + wgpu.
- Partida: `python jugar.py [semilla]`. Un mapa suelto: `python main.py maps/nivel1.svg`
  (sin enemigos, armas ni HUD).
- Dependencias en `requirements.txt`.
- La sección 8 separa lo **decidido** de lo **propuesto**. No tratar una propuesta como decisión.
- El código todavía no refleja el diseño nuevo: usa llaves (no krill), no hay tienda.
- Antes de tocar renderizado, sprites o mapas, leer la sección 7.

## 1. Archivos
| Archivo | Qué hace |
|---|---|
| `jugar.py` | Entrada de la partida |
| `juego.py` | `Juego(main.Game)`: salas, combate, llave, escaleras, muerte, HUD |
| `partida.py` | Genera el piso actual: salas, portales, iconos, llave; mapa del piso |
| `red.py` | Grafo de salas y PageRank. Lógica pura |
| `algoritmos.py` | Algoritmos de red con interfaz común |
| `ver_red.py`, `ver_salas.py` | Visores de redes y de salas |
| `llenar.py`, `cascarones.py` | Rellena cascarones / genera `cascarones/*.svg` |
| `main.py` | `Game` base: bucle, controles, minimapa de sala |
| `world.py` | Colisiones, puertas, portales, caché de niveles |
| `svg_map.py` | SVG → segmentos, zonas, puertas, portales, sprites, jugador |
| `armas.py` | Armas, jugador, proyectiles, `Combate`. Lógica pura |
| `odio.py`, `inventario.py` | Odio por sala; bloques, mochila, krill. Lógica pura |
| `enemigos.py`, `bestiario.py`, `marioneta.py`, `enemigo/` | Ver `DISENO_enemigos.md` |
| `particulas.py`, `particulas.wgsl` | Partículas en GPU |
| `decorado.py` | Huecos de sol y cascadas en las salas |
| `krill.py` | Bancos de krill: movimiento y choque en CPU |
| `hud.py` | HUD 480×300 con pase wgpu propio |
| `vista_arma.py`, `pase_arma.py`, `arma/` | Arma en primera persona; ver `DISENO_armas.md` |
| `gpu.py` | Renderizador |
| `shaders.wgsl` | Rayos (compute), escena, cielo, abismo, coral |
| `materials.wgsl` | Material por textura y paralaje |
| `effects.wgsl` | Portal, antorcha, lava, agua |
| `sprites.wgsl`, `sprites.py` | Sprites, su atlas y efectos por sprite |
| `paredes.py` | Cada segmento → prisma de 4 caras con uniones en inglete |
| `textures.py` | `textures/<nombre>.png` o textura generada |
| `audio.py`, `sonidos.py` | Ver `DISENO_audio.md` |
| `test_red.py` | Garantías de la red en 2000 semillas |
| `mapa_grande.py`, `ruido.py` | Mapa de estrés; prototipo de Colab que el motor no usa |
| `parche_*.py` | Parches de un solo uso; se pueden borrar una vez aplicados |
| `maps/gen/` | Salas de una versión anterior; el juego no las lee |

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
| Cascada | `line`, `polyline`... con `class="cascada"` | Cortina de agua; se atraviesa (paso, balas, vista) |
| Objeto | `circle class="objeto" data-objeto data-angle` | Piezas superpuestas y choque invisible |
| Sprite | `circle class="sprite" data-sprite data-height data-width data-z data-glow` | Lámina que mira a la cámara |
| Ancla | `circle class="ancla" data-lado="N/S/O/E"` | Sitio de puerta de una sala |
| Aparición | `circle class="spawn" data-kind="enemigo/objeto"` | La usa `partida.py`; el motor la ignora |
| Material | `data-material` (se hereda) | Ver abajo |

Paredes con altura: `data-height` de 0 a 1 (se hereda; por defecto 1). Por debajo de la altura del ojo la
vista y las balas pasan por encima (`toque_pared`); siguen bloqueando el paso. Los choques de
embestidas y rodadas usan `toque_pared(..., True)`.

Materiales especiales:
- `coral_cerebro`, `coral_estrella`, `coral_porites`, `coral_organo` (y `_b`): coral macizo
  procedural con paralaje (`corales.wgsl`). `partida.py` los reparte entre las piezas interiores.
- `calado_fuego`, `calado_tubos`, `calado_hojas`, `calado_abanico`, `calado_anemona`,
  `calado_red`, `calado_jarcia`: paredes que dejan ver por detrás (`calados.wgsl`, lo usan la
  escena y las partículas). El dibujo se ajusta a `data-height`; no tienen tapa. Como `coral`,
  bloquean paso, balas y vista si llegan a la altura del ojo. Cuentan en las 4 capas.
- Estilo de las caladas: cada forma tiene relieve y normal (luz húmeda de los sprites), grano de
  textura y 2 o 3 planos superpuestos con paralaje (`cal_mirar` antes de `calado_color`).
  Un asset nuevo sigue esto; nada de siluetas de color plano.
- `coral`: pared calada. Se ve a través, pero es sólida para paso, balas y vista.
- `vacio`: muro invisible. Bloquea el paso; no se dibuja ni tapa la vista o las balas.
- Otro nombre: se usa como textura (si no existe el PNG, sale la de piedra).

Zonas especiales:
- `data-ceiling="cielo"`: cielo generado por shader. El piso 1 lo usa entero.
- `data-floor="abismo"`: foso con pinchos. Para que no se pise, añadir un contorno con
  `data-material="vacio"` (ejemplo en `maps/nivel1.svg`).
- `cielo` en solo parte del techo abre un hueco con luz inclinada y cáusticas (`abierto` y
  `luz_cielo` en `effects.wgsl`; inclinación en `SOL`). La zona necesita también `data-floor`.
  Bajo agua, `abierto` aclara la superficie. Usarlo como refugio o trampa está sin decidir.

Detalles:
- Texturas fijas, en orden: `piedra`, `madera`, `baldosa`, `pasto`, `portal`, `cielo`, `abismo`.
- `path`: `M L H V C S Q T A Z`. En arcos, separar las banderas con espacios.
- Las curvas se trocean en tramos de unos 0.35 m (`PASO`).
- `rect` admite `rx`, `ry`. Color de pared: `stroke` o `fill` `#rrggbb`, se hereda.
- `transform` se hereda por `<g>`. `defs`, `metadata`, `clipPath` se ignoran.
- `data-target` es relativo a la carpeta del mapa; `data-x/y` en unidades SVG.
- `llenar.py` y `partida.py` leen anclas y apariciones **sin aplicar `transform`**.
- `llenar.py` sobrescribe piso y techo de las zonas y el color de todo `stroke`: un abismo o
  material puesto en un cascarón se puede perder. Añadirlo después de llenar.
- Sprites: `textures/sprites/<nombre>.png` o `.svg`, 64×64.

## 3. Motor
- Medio grosor de pared 0.1 m; el jugador queda a 0.35 m o más del eje.
- Máximo 8192 caras = 2048 segmentos (`MAX_WALLS`).
- Altura: 0 piso, 1 techo, cámara en 0.5 (0.3 agachado, `renderer.ojo`). Las paredes pueden ser más bajas que el techo.
- Colisiones en CPU; rayos en GPU. Solo caras delanteras.
- Cada columna guarda los 4 impactos más cercanos (`CAPAS`), para ver a través del coral.
  El patrón de huecos es `hueco`. Los sprites usan la profundidad de la pared opaca.
- Sprite: 8 floats (posición, tamaño, código, `glow`, `z`, `giro`). El código empaqueta capa
  del atlas (8 bits), material (2), efecto (8) y valor del efecto (6).
- Sprite con `glow` > 1.5: su silueta se ve a través de las paredes (tecla `F`, 4 s).
- `info` por pared: x = textura, y = es puerta, z = 1 coral, 2 vacío, w = altura. x ≤ -2 es coral macizo.
- Bits de `effects`: 1 resplandor de portal, 2 antorcha.
- `lava` y `agua` están **siempre activas** en `apply_effects`; la altura del agua es variable.
  El abismo no pasa por `apply_effects`.

### Partículas (`particulas.py`, `particulas.wgsl`)
- 10496 en GPU: 1536 de ambiente, 1152 de krill, 768 de luz, 1536 de cascada y 5504 en anillo.
- `renderer.particulas.emitir(tipo, pos, z, cantidad, direccion)`; aspecto en `estilo()`.
- Tipos emitibles: burbuja, tinta, sedimento, chispa, brasa, portal, estela, sangre.
- Automáticos: nieve marina y plancton, portales abiertos, brasas de `lampara`.
- Desde `juego.py`: sangre al morir un crustáceo, chispas en impactos, estela en proyectiles,
  sedimento al pisar. `tinta` se reserva para criaturas con tinta.
- Las tapan las paredes y el minimapa; los sprites no. No chocan con paredes. Al cambiar de sala se borran.

### Rayos de sol y cascadas
- Hueco: zona con `data-ceiling="cielo"` en una sala con otro techo. Las motas usan la elipse
  inscrita en su caja. `SOL` debe coincidir en `effects.wgsl` y `particulas.wgsl`.
- Cascada: cortina (`fs_cortina`), gotas y salpicaduras. Se dibujan hasta 4 huecos y 4 cascadas
  (las más cercanas). La cortina la tapan las paredes, no los sprites (tiñe también lo que está delante).
- `decorado.py` las pone al entrar por primera vez: hueco 40 %, cascada 35 %. El piso 1, a cielo
  abierto, no tiene huecos. Mapa de prueba: `python main.py maps/prueba_agua.svg`.

### Agua
- Una sola altura: `renderer.agua` (0 piso, 1 techo, por defecto 0.25). La usan `agua()` en
  `effects.wgsl` y las partículas. Por encima del ojo la cámara queda sumergida.
- Todo menos chispa, brasa y portal es acuático (`acuatico()`): solo se ve bajo la superficie.
  Burbujas y estelas mueren al salir; lo demás se queda debajo.
- El cielo y el abismo no se tiñen. La altura no afecta todavía a movimiento ni enemigos.

### Bancos de krill (`krill.py`)
- 0 a 2 por sala (1 en la de inicio, ninguno en la del jefe), de 6 a 14 krill cada uno.
- En CPU: pasean, chocan con paredes, huyen a la vista (menos de 2 m), se asustan con
  proyectiles y se cansan. En GPU: la nube sigue al banco y se aparta del jugador.
- A menos de 0.65 m se recogen 6 por segundo. Suman a la mochila y por tanto al olor.
- Se recuerdan por semilla, piso y sala.

### Mundo por piezas (`mundo.py`, `maps/mundo/`)
- En prueba, como alternativa al mapa aleatorio. `mundo.json`: rejilla de piezas SVG de 12 m;
  `.` vacío, `@90` gira. El muro exterior se añade solo donde no hay vecina.
- Cada SVG se parsea una vez al arrancar y se une en un solo `Level`; no se carga nada al andar.
- La GPU recibe paredes y sprites a menos de 28 m (`LEJOS`). Máximo unos 200 m de lado.
- Se prueba con `main.py` (sin enemigos ni HUD): la malla de navegación no está hecha para mapas grandes.

### Objetos puntuales (`objetos.py`, `crear_objetos.py`)
- esponjas, esponja_gigante, balde, anfora, ancla, canon. Imagen 64×64 + `#n` (normales), material 1.
- El choque es un octágono de material `solido` (invisible; bloquea paso, y balas y vista según altura).
- `partida.py` pone uno por sala (no en llave ni jefe). Las esponjas de tubo sueltan burbujas.
- El shader recorre todos los sprites: cuidar el número de piezas (el cañón usa 13).

## 4. Pisos y salas
- `RECETAS` (`partida.py`): salas por piso y a qué pisos se baja: 7, 9, 10, 12, 14.
  `SALAS_POR_PISO` de `red.py` solo lo usan `red.py` y su prueba.
- El piso se genera al llegar; el anterior se descarta. No se puede subir.
- Misma semilla e id de piso = mismo piso. Rutas alternativas: hasta 3 valores en `sigue`.
- Cada sala ocupa una celda; puertas N/S/O/E con las vecinas (máximo 4).
- Algoritmo en `ALGORITMO` (`red.py`), por defecto `ramas`; `BUCLES` (0.25) añade conexiones.
  Disponibles: ramas, anillo, ocho, profundidad, mezcla, prim, kruskal, wilson, caminata.
  Uno nuevo es `f(n, rng) -> Trazado` registrado en `ALGORITMOS`.
- Tipos: inicio, combate, tesoro, llave, santuario, salida y jefe (último piso). La salida es
  lejana (callejón si lo hay), tiene puerta libre para la escalera y cerrarla no aísla salas.
  El santuario sale del PageRank (`pagerank` admite `calor`).
- Tamaños: chica 8 m (inicio, tesoro), mediana 18 m (llave, santuario, salida),
  grande 24 m (jefe); combate mediana o grande.
- Llegada: 0.8 m hacia dentro del ancla (`ENTRADA`).
- La puerta a la salida queda cerrada (radio 0, candado) hasta tomar la llave del piso.
- Se puede volver a las salas; los enemigos quedan como estaban.
- Mapa del piso (`Tab`): visitadas rellenas, vecinas con borde; cada puerta muestra un icono.

### Interiores
- `cascarones.py`: 11 formas (cuadrado, octágono, cruz, ele, hexágono, reloj, nichos, rotonda,
  cápsula, trébol, ondas) × 3 tamaños (8, 18, 24 m). Anclas a 0.8 m del borde.
- `llenar.py`: salas de 8 m casi vacías (refugio). Las demás toman un arquetipo (crater, anillo,
  flechas, ocho, reja, claro), coberturas al azar y extras para cortar líneas de más de 12 m.
  Las líneas sobre fosos se dejan a propósito.
- Las piezas son islas: 1.8 m entre ejes y con el borde, 3 m libres ante cada ancla. Se valida
  que las cuatro puertas estén conectadas. El límite de 12 m es un objetivo, no una garantía.
- Coral, fosos (`vacio` + `abismo`) y huecos de cielo los decide `llenar.py`.
- Apariciones: 1, 3 o 5 enemigos y un objeto. Misma semilla y cascarón = mismo interior.
- Nuevo arquetipo: función que recibe `Sala` y usa `poner`, `foso` o `claros`; se registra en
  `ARQUETIPOS`. Revisar con `python ver_salas.py`.

## 5. Combate, odio e inventario

| Arma | Clase | Daño | Cadencia | Munición inicial |
|---|---|---|---|---|
| cuchillo | melee | 30 | 0.45 s | — |
| pistola | hitscan | 20 | 0.35 s | 40 balas |
| escopeta | hitscan ×8 | 9 | 0.9 s | 12 cartuchos |
| lanzador | proyectil, radio 1.6 | 70 | 1.1 s | 4 cargas |

- Provisional: cada baja da 8 balas, 2 cartuchos y 25 % de una carga.
- Jefe: hay que matarlo antes de tocar la meta. Al morir o ganar, `Enter` = partida nueva.

### Odio (`odio.py`)
- Al crear el piso se sortea un total (`ODIO_PISO`: 8–14, 14–22, 22–32, 32–44, 44–60) y se
  reparte, redondeando hacia arriba, entre las salas de combate, llave y salida.
- Cada criatura cuesta odio (`COSTE`). El jefe va aparte.
- Al entrar, el odio libre de la sala compra criaturas (tope vivo: 4, 10 o 14 según tamaño).
- Al matar, su odio pasa a otras salas, preferentemente cercanas (`CERCANIA`). Con
  `POR_MUERTE = 1` el total se conserva. Las salas visitadas reciben refuerzos al volver.
- Inicio, tesoro y santuario no tienen enemigos.
- Las posiciones salen de la malla de navegación (no de las apariciones de `llenar.py`).
- Se muestra «Odio aquí» en el HUD y el número en el mapa del piso (`Tab`).

### Inventario (`inventario.py`)
- Bloques de 4 elementos, 2 visibles; máximo 3. Contenido decidido al crearse; sellado hasta el
  santuario. Solo se sueltan enteros (`Z` `X` `C`) y se recogen con `E` (máx. 6 por sala).
- Cada bloque tiene una **pista** (late, tintinea, gotea, cruje, está frío) que indica qué suele
  llevar (`PISTAS`). El dibujo del bulto también la muestra.
- Cada bloque quita un 8 % de velocidad.
- Krill: continuo, no se suelta. Cada 8 de krill (y cada huevo cargado) suman olor en metros
  (máx. 12): despierta enemigos a esa distancia de recorrido.
- Santuario de entrega: **la sala de inicio de cada piso** (provisional). Al entrar se abre todo.
  Restos, huevos y parásitos cambian el krill; vendas curan; balas; piezas y ofrendas se cuentan.
- `H` gasta 10 de krill y cura 15 (provisional).
- Botín: 2 bloques en tesoro y a veces 1 en combate, llave y salida; más hondo, menos bloques y
  más valiosos (`PROFUNDIDAD`). Krill suelto en algunas salas de combate.
- Sin efecto todavía: piezas (injertos) y ofrendas. Morir lo pierde todo.
- Los sprites de suelo usan ranuras registradas al entrar por primera vez a la sala.

Controles: `WASD`/flechas, `Ctrl` o `V` agacharse (más lento; da cobertura), `E` puerta y recoger, `Espacio` atacar, `Q` o `3`–`6` arma,
`F` sentido, `Tab` mapa del piso, `Z` `X` `C` soltar bloque, `H` comer krill, `M` minimapa,
`1`/`2` efectos, `R` recargar shaders y efectos, `P` pausa, `[` `]` volumen, `Esc` salir.

## 6. Cómo probar
- `python test_red.py`.
- `enemigos.py` y `armas.py` se prueban sin ventana: basta un nivel con arreglos `a`, `b`.
- `python ver_marioneta.py <tipo>`: poses de un enemigo articulado (sin shaders).
- Los shaders se pueden compilar y dibujar fuera de pantalla con una GPU por software
  (lavapipe/llvmpipe) y `wgpu`. Sirve para validar, no para medir rendimiento.
- Dentro del juego, `R` recarga los shaders y conserva los anteriores si hay error.

## 7. Reglas que no se deben romper
- El atlas y el buffer de sprites de una sala se fijan en su **primer dibujo**. Todos los
  sprites (nombres alternativos y ranuras para balas, `RANURAS` = 48, incluidos) se añaden antes.
  Después solo se cambia `name` (ya registrado), `pos`, tamaño, `glow`, `giro`, efecto y valor.
  Ocultar: `height` 0.
- El atlas admite 256 imágenes por sala (8 bits de capa).
- La capa `#n` (normales) debe quedar justo después de su imagen en el orden de nombres.
- El bloque `// <efectos>` de `sprites.wgsl` se genera: no editarlo a mano.
- `Renderer.cache` y `sprite_buffers` usan `id(level)`: vaciarlos al descartar niveles.
- Un sonido nuevo debe estar en `CATALOGO` o `play` falla.
- `juego.py` envuelve `renderer.draw` (HUD) y reemplaza `main.draw_minimap` (mapa del piso).
- Cambiar el orden de `NAMES` obliga a cambiar `PASTO`, `PORTAL`, `CIELO`, `ABISMO` en WGSL.
- La lógica de `red.py` y `armas.py` no depende de pygame ni de la GPU. `enemigos.py` tampoco;
  `marioneta.py` usa pygame para las imágenes y `armas.py` no debe importarlo.

- `acuatico()` y los índices de `estilo()` van juntos: revisar ambos al añadir un tipo.
- `AMBIENTE` y `POR_BANCO` deben coincidir en `particulas.py` y `particulas.wgsl`.
- `calado()` de las partículas copia a `hueco()` de `shaders.wgsl`.

- Hay 4 capas por columna: máximo 4 paredes en línea, también las bajas.

## 8. Diseño del juego
### Decidido
- Roguelike de desesperación; no compite como shooter de acción.
- Mundo marino, enemigos crustáceos y criaturas inventadas.
- Cada enemigo es individual y modular: sus partes, animaciones y conducta son suyas.
- Los pisos bajan de aguas superficiales al abismo: menos cosas y criaturas más extrañas.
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
- Faro o montaña en el cielo de los pisos 1 y 2 para orientar. Del 3 en adelante, no.
- Puntos débiles horizontales en enemigos.
- Columnas de distintas alturas (hecho: `data-height`). Marea y agua como mecánica (la altura ya es variable).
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
- Roguelike o mapa diseñado por piezas.
- Qué se necesita para bajar de piso.
- Qué se conserva al morir.
- De dónde sale el krill y cómo se obtienen las mejoras.
- Quién es el NPC y por qué se baja.
- Tono: horror o extraño y melancólico.

## 9. Pendientes técnicos
- Probar el conjunto en hardware real: abismo, coral, pathfinding y enemigos articulados.
- Arte y sonidos provisionales. Tesoro y santuario sin contenido.
- El resplandor solo usa el primer portal del nivel.
- `lava` afecta a todos los pisos.
- El krill se puede recoger aunque no haya agua que lo muestre.
- Medir el rendimiento de las partículas en hardware real.
- El sonido trata los muros `vacio` como paredes; el minimapa de sala los dibuja.
- Escaleras de rutas distintas se ven iguales.
