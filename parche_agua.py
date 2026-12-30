"""Altura del agua variable y DISENO.md al día.   python parche_agua.py
Una sola vez, después de parche_particulas.py y parche_krill.py."""
from pathlib import Path

AQUI = Path(__file__).parent

AGUA = '''// La altura llega desde Python (renderer.agua): 0 piso, 1 techo; la cámara está en 0.5
fn agua(color: vec3f, p: vec3f, dist: f32) -> vec3f {
    let nivel = u.agua;
    let ojo_dentro = nivel > 0.5;
    let punto_dentro = p.z < nivel;
    if (!ojo_dentro && !punto_dentro) { return color; }
    var hondo = dist;           // tramo del rayo que va bajo el agua
    var sup = p.xy;
    if (ojo_dentro != punto_dentro) {
        let t = clamp((0.5 - nivel) / (0.5 - p.z), 0.0, 1.0);   // dónde cruza la superficie
        sup = mix(u.pos, p.xy, t);
        hondo = dist * select(t, 1.0 - t, punto_dentro);
    }
    let onda = sin(sup.x * 7.0 + u.time * 1.6) * sin(sup.y * 6.0 - u.time * 1.3);
    let tinte = color * vec3f(0.35, 0.75, 0.8);
    let turbio = mix(tinte, vec3f(0.02, 0.10, 0.12), 1.0 - exp(-hondo * 0.6));
    return turbio + vec3f(0.10, 0.20, 0.20) * pow(max(onda, 0.0), 3.0)
              + vec3f(0.12, 0.18, 0.20) * abierto(sup);
}
'''

SECCION = '''### Partículas (`particulas.py`, `particulas.wgsl`)
- 8192 en GPU: 1536 de ambiente, 1152 de krill (3 bancos × 384) y 5504 en anillo para efectos.
- `renderer.particulas.emitir(tipo, pos, z, cantidad, direccion)`; aspecto en `estilo()`.
- Tipos emitibles: burbuja, tinta, sedimento, chispa, brasa, portal, estela, sangre.
- Automáticos: nieve marina y plancton, portales abiertos, brasas de `lampara`.
- Desde `juego.py`: sangre al morir un crustáceo, chispas en impactos, estela en proyectiles,
  sedimento al pisar. `tinta` se reserva para criaturas con tinta.
- Las tapan las paredes y el minimapa; los sprites no. No chocan con paredes. Al cambiar de sala se borran.

### Agua
- Una sola altura: `renderer.agua` (0 piso, 1 techo, por defecto 0.25). La usan `agua()` en
  `effects.wgsl` y las partículas. Por encima de 0.5 la cámara queda sumergida.
- Todo menos chispa, brasa y portal es acuático (`acuatico()`): solo se ve bajo la superficie.
  Burbujas y estelas mueren al salir; lo demás se queda debajo.
- El cielo y el abismo no se tiñen. La altura no afecta todavía a movimiento ni enemigos.

### Bancos de krill (`krill.py`)
- 0 a 2 por sala (1 en la de inicio, ninguno en la del jefe), de 6 a 14 krill cada uno.
- En CPU: pasean, chocan con paredes, huyen a la vista (menos de 2 m), se asustan con
  proyectiles y se cansan. En GPU: la nube sigue al banco y se aparta del jugador.
- A menos de 0.65 m se recogen 6 por segundo. Suman a la mochila y por tanto al olor.
- Se recuerdan por semilla, piso y sala.

'''


def cambiar(texto, viejo, nuevo, nombre):
    if texto.count(viejo) != 1:
        raise SystemExit(f"{nombre}: no encuentro un único {viejo!r}; no se cambió nada")
    return texto.replace(viejo, nuevo)


def main():
    leer = lambda n: (AQUI / n).read_text(encoding="utf-8")
    ef, sh, gpu = leer("effects.wgsl"), leer("shaders.wgsl"), leer("gpu.py")
    if "u.agua" in ef:
        raise SystemExit("Ya está aplicado")

    i, j = ef.find("const AGUA"), ef.find("const SOL")
    if not 0 <= i < j:
        raise SystemExit("effects.wgsl: no encuentro el bloque del agua; no se cambió nada")
    ef = ef[:i] + AGUA + ef[j:]

    linea = "    portal: vec2f, time: f32, effects: u32,\n"
    sh = cambiar(sh, linea, linea + "    agua: f32, r0: f32, r1: f32, r2: f32,\n", "shaders.wgsl")

    for viejo, nuevo in (
        ("size=48, usage=U.UNIFORM", "size=64, usage=U.UNIFORM"),
        ("*portal, time, 0], np.float32)", "*portal, time, 0, self.agua, 0, 0, 0], np.float32)"),
        ("math.tan(fov / 2)\n", "math.tan(fov / 2)\n        self.agua = 0.25        # 0 piso, 1 techo\n"),
        ("        self.particulas.encode(",
         "        self.particulas.agua = self.agua\n        self.particulas.encode("),
    ):
        gpu = cambiar(gpu, viejo, nuevo, "gpu.py")

    for nombre, texto in (("effects.wgsl", ef), ("shaders.wgsl", sh), ("gpu.py", gpu)):
        (AQUI / nombre).write_text(texto, encoding="utf-8")
    diseno()
    print("Listo")


def diseno():
    archivo = AQUI / "DISENO.md"
    doc = archivo.read_text(encoding="utf-8")

    # sección del motor: partículas, agua y krill (sustituye lo que dejaron los parches anteriores)
    fin = doc.find("## 4. Pisos y salas")
    ini = doc.find("### Partículas (")
    if fin >= 0:
        doc = doc[:ini if 0 <= ini < fin else fin] + SECCION + doc[fin:]
    else:
        print("DISENO.md: falta la sección 4; añade a mano partículas, agua y krill")

    cambios = [
        ("| `hud.py` |", "| `particulas.py`, `particulas.wgsl` | Partículas en GPU |\n"
                         "| `krill.py` | Bancos de krill: movimiento y choque en CPU |\n| `hud.py` |"),
        ("- `lava` y `agua` (altura fija 0.25) están **siempre activas** en `apply_effects`.",
         "- `lava` y `agua` están **siempre activas** en `apply_effects`; la altura del agua es variable."),
        ("## 8. Diseño del juego",
         "- `acuatico()` y los índices de `estilo()` van juntos: revisar ambos al añadir un tipo.\n"
         "- `AMBIENTE` y `POR_BANCO` deben coincidir en `particulas.py` y `particulas.wgsl`.\n"
         "- `calado()` de las partículas copia a `hueco()` de `shaders.wgsl`.\n\n## 8. Diseño del juego"),
        ("Columnas de distintas alturas. Marea y agua como mecánica.",
         "Columnas de distintas alturas. Marea y agua como mecánica (la altura ya es variable)."),
        ("- Partículas en GPU (nieve marina, burbujas, tinta, sedimento, plancton).\n", ""),
        ("- `lava` afecta a todos los pisos; `agua` no se puede variar desde Python.",
         "- `lava` afecta a todos los pisos.\n"
         "- El krill se puede recoger aunque no haya agua que lo muestre.\n"
         "- Medir el rendimiento de las partículas en hardware real."),
    ]
    for viejo, nuevo in cambios:
        if viejo in doc:
            doc = doc.replace(viejo, nuevo, 1)
        else:
            print("DISENO.md: no encontré", repr(viejo[:50]))
    archivo.write_text(doc, encoding="utf-8")


if __name__ == "__main__":
    main()
