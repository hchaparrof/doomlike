"""Pistola dibujada a mano en 2D (marioneta).   python arma/pistola_2d/dibujar.py
Lienzo de 256. La mira de la pantalla cae en (90, 68); el borde inferior, en y = 239."""
import json
import math
from pathlib import Path

AQUI = Path(__file__).parent
TINTA = "#0b1418"


def svg(nombre, *cuerpo):
    (AQUI / "partes" / f"{nombre}.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 256 256">'
        + "".join(cuerpo) + "</svg>\n", encoding="utf-8")


def f(d, color, w=2.8):
    return (f'<path d="{d}" fill="{color}" stroke="{TINTA}" stroke-width="{w}" '
            'stroke-linejoin="round" stroke-linecap="round"/>')


def t(d, color=TINTA, w=1.6):
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>'


def o(x, y, r, color, w=2.0):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" stroke="{TINTA}" stroke-width="{w}"/>'


# --- armazón de latón y boca ---
svg("cuerpo",
    f("M91 84 L104 80 L152 150 L156 176 L131 171 L94 100 Z", "#b98d43"),
    f("M96 98 L131 171 L139 173 L103 101 Z", "#80592a", 1.2),
    f("M84 76 Q88 64 103 66 Q115 72 111 86 Q101 96 89 91 Q83 85 84 76 Z", "#d4a954"),
    o(97, 79, 7, "#10181c"), t("M93 75 q4 -3 8 0", "#5d7884"),
    t("M108 100 L138 150", "#f2d58c", 2), o(118, 124, 2.4, "#f0d48c", 1), o(138, 157, 2.4, "#f0d48c", 1))
# --- corredera: cara de arriba, costado y tapa trasera ---
svg("corredera",
    f("M99 68 Q105 62 113 66 L190 111 L150 118 Z", "#7f9aa3"),
    f("M99 68 L150 118 L148 160 Q138 160 134 152 L94 80 Z", "#48616b"),
    f("M146 118 Q165 103 190 111 Q196 132 189 155 Q170 169 148 160 Q142 140 146 118 Z", "#334850"),
    t("M106 68 L175 108", "#d3e8ea", 3), t("M153 117 Q168 109 184 113", "#93b0b8", 2),
    "".join(f(f"M{120 + i * 8} {96 + i * 9} l6 1 l-2 24 l-6 -5 Z", "#26363d", 1) for i in range(3)),
    f("M101 66 L103 55 L109 56 L110 67 Z", "#d4a954", 2),
    f("M149 116 L148 101 L157 99 L160 112 Z", "#26363d", 2.2),
    f("M177 108 L180 95 L190 97 L189 112 Z", "#26363d", 2.2))
svg("martillo", f("M163 110 Q161 96 172 92 Q181 94 178 101 L172 103 L174 112 Z", "#b98d43", 2.2))
perc = ""
for x, y, r in ((121, 80, 6.5), (131, 85, 4.5), (108, 105, 4), (182, 156, 4.2)):
    perc += o(x, y, r, "#d8cfb4", 1.6) + o(x, y, round(r * .38, 1), "#2b241b", .6)
    perc += "".join(t(f"M{x + r * .5 * math.cos(a):.1f} {y + r * .5 * math.sin(a):.1f} "
                      f"L{x + r * math.cos(a):.1f} {y + r * math.sin(a):.1f}", "#7a6e58", .8) for a in range(6))
svg("percebes", perc, t("M184 160 q6 10 1 18", "#3f8a6c", 3), t("M118 85 q-8 6 -5 14", "#3f8a6c", 2.5))
# --- cargador: botella por piezas, dibujada en vertical ---
METAL, LATON_ = "#6f8890", "#c89c4c"
svg("bot_fondo", o(128, 128, 30, "#34474f", 3))
svg("bot_cuerpo", f("M98 68 L158 68 L158 188 L98 188 Z", METAL, 3),
    '<path d="M101 70 L114 70 L114 186 L101 186 Z" fill="#b9d2d6"/>'
    '<path d="M143 70 L156 70 L156 186 L143 186 Z" fill="#46585f"/>',
    f("M96 70 L160 70 L160 88 L96 88 Z", LATON_), f("M96 168 L160 168 L160 186 L96 186 Z", LATON_),
    "".join(o(x, y, 2.6, "#f0d48c", 1) for x in (106, 128, 150) for y in (79, 177)))
svg("bot_marca", f("M108 100 L148 104 L146 150 L110 146 Z", "#d8cfb4", 2),
    t("M114 114 L142 117 M114 124 L136 126", "#7a2b1f", 4), o(128, 138, 5, "#b0342a", 1.4))
svg("nivel", f("M117 92 L139 92 L139 164 L117 164 Z", "#0b2026", 3.5))
svg("bot_valvula", o(128, 128, 27, LATON_, 3), o(128, 128, 15, "#34474f", 2), o(128, 128, 6, "#10181c", 1),
    t("M108 118 q8 -12 22 -12", "#f7e2a4", 4))
svg("bot_base", o(128, 128, 27, METAL, 3), o(128, 128, 17, "#46585f", 2), t("M114 128 L142 128", TINTA, 5),
    t("M108 118 q8 -12 22 -12", "#cfe4e8", 4))

# --- manómetro ---
marcas = "".join(t(f"M{168 + 10 * math.cos(a):.1f} {136 + 10 * math.sin(a):.1f} "
                   f"L{168 + 13 * math.cos(a):.1f} {136 + 13 * math.sin(a):.1f}", w=1.4)
                 for a in (math.radians(135 + i * 45) for i in range(7)))
svg("manometro", o(168, 136, 18, "#c89c4c", 2.6), o(168, 136, 14, "#ece3c6", 1.4), marcas,
    t("M159.5 144.5 A12 12 0 0 1 156 135", "#b0342a", 3), t("M159 129 q4 -5 10 -5", "#ffffff", 2))
svg("aguja", f("M165.8 138 L168 123 L170.2 138 Z", "#b8261c", 1), o(168, 136, 3, "#2a2018", 1))
# --- empuñadura, gatillo ---
svg("empunadura", f("M150 154 L188 150 L204 226 L174 236 Z", "#7a4528"),
    "".join(t(f"M{160 + i * 4} {172 + i * 13} l28 -7", "#3d1f10", 2.5) for i in range(4)))
svg("guardamonte", t("M130 170 Q122 200 162 196", TINTA, 9), t("M130 170 Q122 200 162 196", "#b98d43", 4.5))
svg("gatillo", f("M145 172 Q140 184 151 193 L156 190 Q147 183 153 173 Z", "#9db2b8", 2))
# --- mano derecha ---
CUERO, LUZ, SOMBRA = "#9a7443", "#c29a60", "#6b4d2a"
svg("dedos", "".join(f(f"M168 {187 + i * 14} Q146 {180 + i * 14} 134 {190 + i * 15} Q133 {204 + i * 15} 147 {203 + i * 15} "
                       f"Q157 {198 + i * 14} 170 {202 + i * 14} Z", CUERO)
                     + t(f"M140 {190 + i * 15} q10 -6 20 -3", LUZ, 2.4) for i in range(3)))
svg("palma", f("M183 158 Q205 158 211 182 Q222 214 214 240 L176 244 Q160 226 166 204 Q184 194 183 158 Z", CUERO),
    t("M193 168 Q207 190 206 228", SOMBRA, 3), t("M178 206 Q195 214 196 240", SOMBRA, 2), t("M188 164 q12 4 15 16", LUZ, 3))
svg("pulgar", f("M186 188 Q168 180 158 160 Q150 146 140 148 Q130 156 137 168 Q148 190 164 208 Q184 214 186 188 Z", CUERO),
    t("M143 154 Q152 172 167 188", LUZ, 3), t("M150 176 q8 -2 12 -8", SOMBRA, 2))
svg("brazo", f("M176 232 L214 222 L256 250 L256 256 L190 256 Z", "#55684c"),
    f("M170 228 Q192 212 222 220 L228 238 Q198 238 178 248 Z", "#c89c4c"),
    o(184, 236, 3, "#f0d48c", 1), o(200, 229, 3, "#f0d48c", 1), o(215, 229, 3, "#f0d48c", 1))
# --- mano izquierda: palma detrás de la botella y dedos delante; agarra en (128, 128) ---
svg("manga", f("M98 68 L158 68 L158 188 L98 188 Z", "#55684c", 3),
    "".join(t(f"M100 {y} q28 12 56 -2", "#37422d", 5) for y in (112, 138, 164)),
    f("M96 68 L160 68 L160 90 L96 90 Z", "#c89c4c"))
svg("zurda_atras", f("M76 156 Q92 126 122 124 Q150 128 150 148 Q136 172 110 186 Z", CUERO),
    f("M66 160 Q86 154 112 184 L100 198 Q76 176 58 176 Z", "#c89c4c"), t("M92 150 Q112 132 136 138", LUZ, 3))
svg("zurda_dedos", "".join(f(f"M{92 + i * 10} {138 + i * 12} Q{118 + i * 9} {108 + i * 11} {150 + i * 4} {118 + i * 11} "
                             f"Q{156 + i * 4} {128 + i * 11} {144 + i * 4} {130 + i * 11} Q{124 + i * 8} {126 + i * 11} "
                             f"{102 + i * 10} {150 + i * 11} Z", CUERO, 2.4) for i in range(3)))

# --- fogonazo en dos dibujos que se alternan, y trazo de retroceso ---
def estrella(n, largo, giro):
    pts = [(97 + (largo if i % 2 == 0 else 13) * math.cos(giro + math.pi * i / n),
            79 + (largo if i % 2 == 0 else 13) * math.sin(giro + math.pi * i / n)) for i in range(2 * n)]
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + " Z"


svg("fogonazo_a", f(estrella(7, 42, .3), "#ff9d33"), f(estrella(6, 25, .9), "#ffe9a3", 1), o(97, 79, 9, "#ffffff", 1))
svg("fogonazo_b", f(estrella(5, 36, 1.1), "#ffc04d"), f(estrella(5, 19, .1), "#ffffff", 1))
svg("trazo", t("M108 58 L164 90", "#d9f4f6", 4), t("M196 118 L226 140", "#d9f4f6", 5), t("M194 140 L214 156", "#d9f4f6", 3))


def P(nombre, padre="arma", prof=.45, **k):
    return dict(nombre=nombre, img=nombre, padre=padre, prof=prof, relieve=k.pop("relieve", .008), **k)


def B(nombre, img, papel, tubo="cargador", **k):
    return dict(nombre=nombre, img=img, tubo=tubo, papel=papel, padre="arma", prof=.45, relieve=0, **k)


# [ax, ay, ra, bx, by, rb, cara visible, rodar]
PUESTO = [136, 62, 11, 196, 104, 16, 0.45, 0]
FUERA = [10, 300, 30, 0, 340, 44, 0.9, 0]


def clave(t, ax, ay, ra, bx, by, rb, cara, rodar):
    return [t, ax, ay, ra, bx, by, rb, cara, rodar]


CARGADOR = [
    clave(0, *PUESTO), clave(.12, *PUESTO),
    clave(.17, 147, 75, 9, 202, 113, 14, .5, 0),          # se suelta hacia atrás
    clave(.26, 166, 56, 11, 226, 78, 20, .8, .7),         # salta hacia la cámara
    clave(.35, 214, 92, 16, 196, 30, 22, -.3, 2.2),       # voltereta
    clave(.46, 262, 235, 20, 222, 330, 26, -.9, 4.2),     # cae
    clave(.47, 80, 262, 20, 20, 320, 44, 1, -3.4),        # la nueva, pegada a la cámara
    clave(.59, 118, 132, 15, 66, 198, 35, .95, -2.0),
    clave(.70, 160, 50, 11, 204, 128, 24, .8, -.8),
    clave(.79, 150, 76, 10, 207, 116, 17, .6, 0),         # encarada
    clave(.83, 150, 76, 10, 207, 116, 17, .6, 0),
    clave(.87, 131, 63, 9, 186, 101, 13, .45, 0),         # golpe: se pasa
    clave(.91, *PUESTO), clave(1, *PUESTO)]
MANO = [
    clave(0, *FUERA), clave(.465, *FUERA),
    *[[t, *k[1:7], 0, 0] for t, k in zip((.47, .59, .70, .79, .83), (CARGADOR[6], CARGADOR[7], CARGADOR[8], CARGADOR[9], CARGADOR[10]))],
    clave(.87, 131, 63, 9, 188, 104, 14, 0, 0),
    clave(.90, 131, 63, 9, 212, 122, 18, .5, 0),          # coge impulso
    clave(.93, 131, 63, 9, 190, 106, 15, 0, 0),           # palmada
    clave(1, *FUERA)]

partes = [
    dict(nombre="todo", eje=[215, 235]),
    P("fogonazo_a", prof=.3, glow=1, alfa=0, eje=[97, 79], relieve=0),
    P("fogonazo_b", prof=.3, glow=1, alfa=0, eje=[97, 79], relieve=0),
    P("dedos", "todo", .55), P("empunadura", prof=.5), P("guardamonte"), P("gatillo", eje=[150, 173]),
    P("cuerpo", prof=.4), P("martillo", "corredera", eje=[172, 110]),
    P("corredera", eje=[168, 136]),
    P("percebes", "corredera", relieve=.025),
    P("manometro", "corredera", .5), P("aguja", "manometro", .52, eje=[168, 136], relieve=0),
    B("manga", "manga", "brazo", "mano", hasta=[-30, 330]),
    B("mano_atras", "zurda_atras", "mano", "mano"),
    B("fondo_a", "bot_fondo", "fondo_a"), B("fondo_b", "bot_fondo", "fondo_b"),
    B("botella", "bot_cuerpo", "cuerpo"),
    B("marca", "bot_marca", "pegado", fase=2.2),
    B("nivel", "nivel", "pegado", glow=.6, efecto="aire"),
    B("cara_a", "bot_valvula", "cara_a"), B("cara_b", "bot_base", "cara_b"),
    B("mano_dedos", "zurda_dedos", "mano", "mano"),
    P("brazo", "todo", .8), P("palma", "todo", .65), P("pulgar", "todo", .7),
    P("trazo", "todo", .4, glow=1, alfa=0, relieve=0),
    dict(nombre="arma", padre="todo", eje=[175, 190]),
]
(AQUI / "cuerpo.json").write_text(
    f'{{\n  "origen": [330, 178], "tam": 450,\n  "tubos": {json.dumps(dict(cargador=PUESTO, mano=FUERA))},\n  "puntos": {{"boca": ["cuerpo", 97, 79], "escape": ["corredera", 178, 110]}},\n'
    '  "partes": [\n    ' + ",\n    ".join(json.dumps(p) for p in partes) + "\n  ]\n}\n", encoding="utf-8")

# Poses con golpe, estiramiento y rebote: dibujos animados, no física.
culata = dict(dx=[0, 26, 30, 8, -4, 0, 0], dy=[0, 20, 22, 6, -3, 0, 0])
clips = {
    "reposo": dict(dur=1.0),
    "sacar": dict(dur=.38, pistas=dict(todo=dict(dy=[170, 30, -16, 5, 0], giro=[35, 4, -7, 2, 0],
                                                 alto=[1.25, 1.1, .92, 1.03, 1], ancho=[.82, .93, 1.06, .98, 1])),
                  eventos=[[.2, "sonido:clic"], [.24, "burbuja", "escape", 5]]),
    "guardar": dict(dur=.18, pistas=dict(todo=dict(dy=[0, -12, 180], giro=[0, -6, 30], alto=[1, .93, 1.2]))),
    "disparo": dict(dur=.3, pistas=dict(
        todo=dict(escala=[1, 1.12, 1.07, .98, 1, 1, 1], ancho=[1, 1.08, .97, 1, 1, 1, 1],
                  alto=[1, .9, 1.05, 1, 1, 1, 1], dx=[0, 8, 10, 3, -2, 0, 0], dy=[0, 12, 10, 3, -2, 0, 0]),
        arma=dict(giro=[0, 9, 6, -3, 1, 0, 0]),
        corredera=culata, martillo=dict(giro=[0, 45, 45, 20, 0, 0, 0]),
        gatillo=dict(giro=[25, 25, 10, 0, 0, 0, 0]),
        fogonazo_a=dict(alfa=[1, 1, 0, 0, 0, 0, 0, 0, 0, 0], escala=[.7, 1.2, 1, 1, 1, 1, 1, 1, 1, 1]),
        fogonazo_b=dict(alfa=[0, 0, 1, 1, 0, 0, 0, 0, 0, 0], escala=[1, 1, 1.15, 1.35, 1, 1, 1, 1, 1, 1]),
        trazo=dict(alfa=[0, 1, .6, 0, 0, 0, 0])),
        eventos=[[0, "destello"], [0, "chispa", "boca", 10], [.01, "burbuja", "boca", 10],
                 [.01, "mundo:burbuja", 6], [.05, "burbuja", "escape", 8], [.1, "humo", "boca", 4]]),
    "vacio": dict(dur=.25, pistas=dict(gatillo=dict(giro=[0, 25, 0]), martillo=dict(giro=[0, 45, 0, 0]),
                                       todo=dict(giro=[0, -3, 2, -1, 0])),
                  eventos=[[.03, "sonido:clic"], [.06, "burbuja", "escape", 2]]),
    # ladear, soltar, voltereta, la nueva sube desde la cámara, encajar, palmada, amartillar
    "recargar": dict(dur=1.9, tubos=dict(cargador=CARGADOR, mano=MANO), pistas=dict(
        todo=dict(giro=[0, -7, -13, -11, -8, -7, -8, -10, -9, -14, -5, -10, 2, 0],
                  sesgo=[0, .04, .12, .07, .02, 0, 0, -.03, 0, -.1, .05, -.06, .02, 0],
                  dy=[0, -6, 6, 2, 4, 4, 4, 0, 4, 14, -2, 6, -3, 0],
                  alto=[1, 1.04, 1, 1, 1, 1, 1, 1, 1, .92, 1.05, 1, 1, 1]),
        corredera=dict(dx=[0] * 11 + [30, -5, 0], dy=[0] * 11 + [25, -4, 0]),
        martillo=dict(giro=[0] * 11 + [45, 0, 0])),
        eventos=[[.25, "sonido:clic"], [.33, "burbuja", "escape", 12], [1.55, "sonido:clic"],
                 [1.66, "burbuja", "escape", 10], [1.75, "sonido:clic"]]),
}
(AQUI / "animaciones.json").write_text(
    "{\n" + ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in clips.items()) + "\n}\n", encoding="utf-8")
