"""Modelo de la pistola de buzo.   python arma/pistola/modelar.py
Reescribe partes/, cuerpo.json, animaciones.json y efectos.wgsl."""
import json
import math
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI.parents[1]))
from modelar_arma import Modelo, escribir   # noqa: E402

ORIGEN, TAM = (322, 180), 450
ATRAS, FRENTE = (0.085, 0.080, 0.40), (0.038, 0.054, 0.70)
LATON, ACERO, OSCURO, MADERA = (190, 148, 76), (72, 86, 94), (40, 46, 52), (128, 76, 44)

m = Modelo(ORIGEN, TAM, ATRAS, FRENTE)
P = AQUI / "partes"

# cañón y armazón
m.caja("cuerpo", LATON, 0.02, 0.25, -0.022, 0.022, 0.022, 0.052, 0.008)
m.tubo("cuerpo", OSCURO, 0.20, 0.31, 0, 0.004, 0.017)
m.tubo("cuerpo", LATON, 0.29, 0.315, 0, 0.004, 0.024)
# corredera y miras
m.caja("corredera", ACERO, 0.0, 0.21, -0.027, 0.027, -0.028, 0.026, 0.012)
for a in (0.045, 0.062, 0.079):
    m.caja("corredera", OSCURO, a, a + 0.007, -0.029, 0.029, -0.014, 0.018, 0.012)
for s in (-1, 1):
    m.caja("corredera", OSCURO, 0.004, 0.022, s * 0.016 - 0.006, s * 0.016 + 0.006, -0.042, -0.027)
m.caja("corredera", LATON, 0.19, 0.205, -0.004, 0.004, -0.044, -0.027)
# tanque de aire en el costado izquierdo
m.tubo("tanque", ACERO, 0.035, 0.19, -0.047, 0.024, 0.019)
for a in (0.04, 0.17):
    m.tubo("tanque", LATON, a, a + 0.016, -0.047, 0.024, 0.022)
# empuñadura y gatillo
m.caja("empunadura", MADERA, 0.015, 0.07, -0.019, 0.019, 0.045, 0.17, 0.008)
m.caja("gatillo", OSCURO, 0.105, 0.115, -0.004, 0.004, 0.052, 0.078)
m.caja("gatillo", LATON, 0.078, 0.14, -0.004, 0.004, 0.084, 0.092)

for n in ("cuerpo", "corredera", "tanque", "empunadura", "gatillo"):
    m.guardar(P, n)

# percebes pegados al costado
perc = ""
for a, der, aba, r in ((0.15, -0.028, -0.012, 6.0), (0.168, -0.028, 0.004, 4.2), (0.12, -0.02, -0.03, 3.4),
                       (0.215, -0.02, 0.012, 3.8)):
    x, y = m.lienzo(m.p(a, der, aba))
    perc += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#d3c9ad" stroke="#4d4434"/>'
             f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * .4:.1f}" fill="#2d251c"/>')
escribir(P / "percebes.svg", perc)

# manómetro en la tapa trasera: mira al jugador
cx, cy = m.lienzo(m.p(-0.004, 0, -0.001))
R = 17.0
marcas = "".join(f'<path d="M{cx + 10 * math.cos(a):.1f} {cy + 10 * math.sin(a):.1f} '
                 f'L{cx + 13 * math.cos(a):.1f} {cy + 13 * math.sin(a):.1f}" stroke="#2a2018" stroke-width="1.4"/>'
                 for a in (math.radians(135 + i * 45) for i in range(7)))
rojo = [(cx + 12 * math.cos(math.radians(a)), cy + 12 * math.sin(math.radians(a))) for a in (135, 185)]
escribir(P / "manometro.svg",
         f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{R}" fill="#b98f47" stroke="#22160a" stroke-width="1.6"/>'
         f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{R - 3.5}" fill="#e9e0c6" stroke="#4a3818"/>{marcas}'
         f'<path d="M{rojo[0][0]:.1f} {rojo[0][1]:.1f} A12 12 0 0 1 {rojo[1][0]:.1f} {rojo[1][1]:.1f}" '
         'fill="none" stroke="#b0342a" stroke-width="3"/>')
escribir(P / "aguja.svg", f'<path d="M{cx - 2:.1f} {cy + 2:.1f} L{cx:.1f} {cy - 12:.1f} L{cx + 2:.1f} {cy + 2:.1f} Z" '
                          f'fill="#b0241c"/><circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.6" fill="#2a2018"/>')

# visor de nivel sobre el tanque
a0, a1 = m.lienzo(m.p(0.062, -0.057, 0.007)), m.lienzo(m.p(0.162, -0.057, 0.007))
eje = (a1 - a0) / np.linalg.norm(a1 - a0)
lado = np.array([-eje[1], eje[0]])
esq = [a0 + lado * 5.5, a1 + lado * 3.5, a1 - lado * 3.5, a0 - lado * 5.5]
escribir(P / "nivel.svg", '<polygon points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in esq)
         + '" fill="#0b2026" stroke="#d6b36a" stroke-width="1.8"/>')

boca = m.lienzo(m.p(0.318, 0, 0.004))
escape = m.lienzo(m.p(0.02, 0.028, -0.02))
escribir(P / "fogonazo.svg", f'<circle cx="{boca[0]:.1f}" cy="{boca[1]:.1f}" r="3" fill="#fff4c8"/>')

v = lambda q: f"vec2f({q[0]:.2f}, {q[1]:.2f})"
(AQUI / "efectos.wgsl").write_text(f"""// Generado por modelar.py
// Nivel de aire: baja con la munición, hierve y se pone rojo al final.
fn fx_aire(uv: vec2f, valor: f32, base: vec4f) -> vec4f {{
    if (base.a <= 0.5) {{ return vec4f(0.0); }}
    let p = vec2f(uv.x, 1.0 - uv.y) * 256.0 - {v(a0)};
    let s = dot(p, {v(eje)}) / {np.linalg.norm(a1 - a0):.2f};     // 0 = atrás
    let t = dot(p, {v(lado)}) / 4.5;
    if (s < 0.03 || s > 0.97 || abs(t) > 0.8) {{ return vec4f(0.0); }}
    var c = vec3f(0.02, 0.07, 0.09);
    if (s < valor) {{
        c = mix(vec3f(0.95, 0.2, 0.1), vec3f(0.2, 0.9, 0.82), smoothstep(0.15, 0.35, valor));
        let b = sin(s * 38.0 - u.time * 6.0) * sin(t * 4.0 + s * 13.0 + u.time * 3.0);
        c += vec3f(0.5) * pow(max(b, 0.0), 5.0);
    }}
    c += vec3f(0.3) * exp(-pow((t + 0.4) * 3.5, 2.0));
    return vec4f(c, 0.96);
}}

// Fogonazo visto desde atrás: corona irregular alrededor del cañón y anillo de presión.
fn fx_fogonazo(uv: vec2f, valor: f32, base: vec4f) -> vec4f {{
    let q = vec2f(uv.x, 1.0 - uv.y) * 256.0 - {v(boca)};
    let r = length(q) / 44.0;
    let a = atan2(q.y, q.x);
    let lengua = 0.6 + 0.22 * sin(a * 5.0 + u.time * 47.0) + 0.18 * sin(a * 11.0 - u.time * 31.0);
    let fuego = smoothstep(lengua, lengua * 0.2, r);
    let anillo = exp(-pow((r - 0.88) * 12.0, 2.0)) * 0.3;
    var color = mix(vec3f(1.0, 0.45, 0.12), vec3f(1.0, 0.95, 0.75), smoothstep(0.55, 0.1, r));
    color = mix(color, vec3f(0.7, 0.95, 1.0), step(0.75, r));
    return vec4f(color, clamp(fuego + anillo, 0.0, 1.0));
}}
""", encoding="utf-8")


def c(q):
    return [round(float(q[0]), 1), round(float(q[1]), 1)]


def pieza(nombre, **k):
    return dict({"nombre": nombre, "img": nombre}, **k)


def mano(nombre, padre, prof, en):
    """Pieza de arma/_manos, con su punto de agarre puesto en 'en'."""
    return dict(nombre=nombre, img=f"_manos/{nombre}", padre=padre, prof=prof, relieve=0.015, en=en)


agarre = c(m.lienzo(m.p(0.042, 0, 0.078)))
tapa = c([cx, cy])
partes = [
    dict(nombre="todo", eje=c(m.lienzo(m.p(-0.05, 0.03, 0.16)))),
    pieza("fogonazo", padre="arma", prof=.3, relieve=0, glow=1, alfa=0, efecto="fogonazo", eje=c(boca)),
    mano("dedos", "todo", .5, agarre),
    pieza("gatillo", padre="arma", prof=.45, relieve=0),
    pieza("empunadura", padre="arma", prof=.5, relieve=.006),
    pieza("cuerpo", padre="arma", prof=.4, relieve=.006),
    pieza("corredera", padre="arma", prof=.45, relieve=.006, eje=tapa),
    pieza("percebes", padre="corredera", prof=.45, relieve=.03),
    pieza("manometro", padre="corredera", prof=.48, relieve=.012),
    pieza("aguja", padre="manometro", prof=.5, relieve=0, eje=tapa),
    pieza("tanque", padre="arma", prof=.55, relieve=.006),
    pieza("nivel", padre="arma", prof=.55, relieve=0, glow=.6, efecto="aire"),
    mano("antebrazo", "todo", .8, agarre),
    mano("palma", "todo", .65, agarre),
    mano("pulgar", "todo", .7, agarre),
    dict(nombre="arma", padre="todo", eje=agarre),
]
puntos = dict(boca=["cuerpo", *c(boca)], escape=["corredera", *c(escape)])
(AQUI / "cuerpo.json").write_text(
    f'{{\n  "origen": {list(ORIGEN)}, "tam": {TAM},\n  "puntos": {json.dumps(puntos)},\n  "partes": [\n    '
    + ",\n    ".join(json.dumps(x) for x in partes) + "\n  ]\n}\n", encoding="utf-8")

# la corredera retrocede hacia la cámara: se desplaza y crece como en perspectiva
antes, despues = m.lienzo(m.p(0)), m.lienzo(m.p(-0.055))
dx, dy = (despues - antes).round(1).tolist()
esc = round(float(m.p(0)[2] / m.p(-0.055)[2]), 3)
medio = lambda k: [0, k, k * .6, k * .1, 0, 0]
clips = {
    "reposo": dict(dur=1.0),
    "sacar": dict(dur=.35, pistas=dict(todo=dict(dy=[150, 35, -5, 0], dx=[60, 14, -2, 0], giro=[25, 5, -1, 0])),
                  eventos=[[.2, "sonido:clic"], [.22, "burbuja", "escape", 5]]),
    "guardar": dict(dur=.18, pistas=dict(todo=dict(dy=[0, 40, 170], dx=[0, 15, 60], giro=[0, 8, 25]))),
    "disparo": dict(dur=.3, pistas=dict(
        todo=dict(dy=medio(12), dx=medio(7), escala=[1, 1.09, 1.05, 1.01, 1, 1]),
        arma=dict(giro=[0, -5, -3, 0.5, 0, 0], dy=medio(-7)),
        corredera=dict(dx=medio(dx), dy=medio(dy), escala=[1, esc, 1 + (esc - 1) * .6, 1.02, 1, 1]),
        gatillo=dict(dx=[5, 5, 2, 0, 0, 0], dy=[3, 3, 1, 0, 0, 0]),
        fogonazo=dict(alfa=[1, .9, 0, 0, 0, 0, 0, 0], escala=[.8, 1.25, 1.4, 1, 1, 1, 1, 1])),
        eventos=[[0, "destello"], [0, "chispa", "boca", 16], [.01, "burbuja", "boca", 9],
                 [.01, "mundo:burbuja", 6], [.05, "burbuja", "escape", 7], [.09, "humo", "boca", 3]]),
    "vacio": dict(dur=.2, pistas=dict(gatillo=dict(dx=[0, 5, 0], dy=[0, 3, 0]), todo=dict(giro=[0, -1.5, 1, 0])),
                  eventos=[[.03, "sonido:clic"], [.05, "burbuja", "escape", 2]]),
}
soltar = dict(dx=[0, 0, -30, -90, -90, -30, 0, 0, 0, 0], dy=[0, 0, 40, 150, 150, 45, 0, 0, 0, 0])
clips["recargar"] = dict(dur=1.5, pistas=dict(
    todo=dict(giro=[0, -14, -18, -16, -16, -18, -14, -10, -3, 0], dy=[0, 8, 12, 10, 10, 8, 16, 4, 0, 0]),
    tanque=soltar, nivel=soltar,
    corredera=dict(dx=[0, 0, 0, 0, 0, 0, 0, dx, 0, 0], dy=[0, 0, 0, 0, 0, 0, 0, dy, 0, 0])),
    eventos=[[.2, "sonido:clic"], [.25, "burbuja", "escape", 10], [.95, "sonido:clic"],
             [1.18, "sonido:clic"], [1.2, "burbuja", "escape", 6]])
(AQUI / "animaciones.json").write_text(
    "{\n" + ",\n".join(f'  "{k}": {json.dumps(x)}' for k, x in clips.items()) + "\n}\n", encoding="utf-8")
