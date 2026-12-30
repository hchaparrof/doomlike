# Enemigos (complemento de DISENO.md)

Actualizar al cambiar la interfaz común. Lo propio de una criatura va en `enemigo/<nombre>/NOTAS.md`.

## Qué compartir al trabajar en un enemigo
Este archivo, `bestiario.py`, `enemigos.py`, `marioneta.py` y **solo** su carpeta.
Añadir `sprites.wgsl` si se toca el dibujo común.

## Archivos
| Archivo | Responsabilidad |
|---|---|
| `bestiario.py` | Interfaz `Tipo`, rangos, carga de fichas. Aún contiene los enemigos sin migrar |
| `enemigos.py` | Navegación y conducta básica (`Enemigo`) |
| `marioneta.py` | Enemigos articulados: fábrica `crear`, poses, imágenes, normales, efectos |
| `enemigo/<nombre>/` | Todo lo propio de una criatura |
| `voces.py` | Sonidos a partir de `voz`; `sounds/<tipo>_<evento>.wav` los reemplaza |
| `arte.py`, `ver_enemigos.py` | Sistema anterior, solo para los no migrados |
| `ver_marioneta.py` | Visor de articulados (sin shaders) |

## Migración
| Enemigo | Estado | Pisos |
|---|---|---|
| cangrejo | articulado | 1, 2, 3, 5 |
| camaron | articulado | 1–5 |
| pistola | anterior | 2, 3, 5 |
| ermitano | articulado | 2, 4, 5 |
| langosta | articulado | 3–5 |
| bogavante | articulado | 4, 5 |
| isopodo | articulado | 4, 5 |
| jefe | anterior | 5 |

## Carpeta de un enemigo
- `ficha.json`: campos de `Tipo`, más `coste` (odio) y `pisos` (`{piso: peso}`).
- `cuerpo.json`: partes. El padre se escribe antes que el hijo.
- `animaciones.json`: clips.
- `partes/`: `.svg` o `.png` (manda el PNG), 64×64, gris claro (se multiplica el color del rango).
  Las que empiezan por `_` conservan sus colores.
- `conducta.py` (opcional): clase `Conducta(Marioneta)`.
- `efectos.wgsl` (opcional). `NOTAS.md`: diseño de la criatura.

### Partes
| Clave | Significado |
|---|---|
| `img`, `tam` | Imagen; ancho y alto en metros |
| `pos` | [lado de la pinza, frente, altura] en metros |
| `padre`, `en` | Cuelga de otra parte, a [u, v] sobre su imagen (en vez de `pos`) |
| `lado` | 1 o -1: se refleja según desde dónde se mira |
| `fondo` | Profundidad, para que el ancho cambie al rodearlo |
| `fase`, `giro` | Desfase del ciclo; giro de reposo en grados |
| `material` | 1 = mapa de normales automático y brillo húmedo |
| `grupo` | Para ocultar (`rotas`) o dar valor a varias partes |
| `efecto` | Nombre de un `fx_` |
| `rangos` | Rangos (0, 1, 2) en los que existe la parte; por defecto todos |
| `avisa` | Ataques en los que la parte se ilumina |

### Animaciones
- Estados: `quieto`, `camina`, `dolor`, `muerto`, los ataques (`self.ataque`) y los propios.
  Si falta un clip se usa `quieto`, que es obligatorio.
- `dur` (s) y `bucle`. Los ataques ignoran `dur`: avanzan con el aviso.
- `pistas`: patrón de parte (`pata_*`) → `dx`, `dy`, `dz`, `giro`, `alto`, como lista de valores
  repartidos a intervalos iguales.

### Conducta
Redefinir solo lo necesario: `actualizar`, `_pensar`, `_destino`, `_mirar`, `blindar`, `herir`,
`dano`. Un estado nuevo se resuelve en `_pensar` y se anima desde `actualizar`.

### Efectos
- `fn fx_nombre(uv: vec2f, valor: f32, base: vec4f) -> vec4f` devuelve color y opacidad
  superpuestos con luz propia. `u.time` disponible. Nombres únicos entre enemigos (máx. 255).
- Se activa con `"efecto"` en la parte y `self.uniforme[parte o grupo] = 0..1` (0 lo apaga).
- Un efecto y un valor (64 niveles) por parte. No pinta fuera del cuadro de la parte.
- Se insertan en `sprites.wgsl` al importar `marioneta`; `R` los recarga.

## Variar según el nivel
Partes con `rangos` y, en `conducta.py`, `self.rango`. Para coordinar a varios de una sala,
guardar una lista en `malla` (ver `camaron`).

## Comunes
- Rangos (vida/daño/velocidad): pisos 1–2 coral, 3–4 rojo (×1.5/1.25/1.1), 5 violeta
  (×2.2/1.5/1.2). Una sala con el doble de odio inicial sube un rango.
- Estados base: dormido, persigue, ataca, embiste, recupera, dolor, muerto.
- Navegación: rejilla de 0.25 m y un campo de distancias compartido, recalculado como mucho
  cada 0.25 s. Ignora las puertas. Despiertan al ver (10 m) o por ruido.
- El cuchillo y la explosión ignoran el blindaje.
- Límite de 256 imágenes por sala.

## Añadir o migrar uno
1. Crear la carpeta (copiar `cangrejo` como base).
2. Borrar su entrada de `TIPOS`, `FAUNA` y `COSTE` en `bestiario.py`.
3. Revisar con `python ver_marioneta.py <nombre>` y probar en partida.
4. Actualizar la tabla de migración.

## Pendiente
- `UNICOS` aún incluye a los no migrados en `bestiario.py` (los demás usan `"unico"` en su ficha); `armas.py` trata al jefe por su nombre.
- `coste`, `pisos` y `voz` de los no migrados siguen en `bestiario.py`.
- Medir el rendimiento: el cangrejo son 13 sprites y el shader recorre todos.
- Sin probar en una partida real.
