"""python test_red.py : comprueba las garantías de la red en muchas semillas."""
from red import DIRS, OPUESTA, crear_partida, sin_cortar

for seed in range(2000):
    for p in crear_partida(seed):
        assert len(p.distancias(0)) == len(p.salas), "desconectado"
        for s in p.salas:
            for k, j in s.puertas.items():
                o = p.salas[j]
                assert o.puertas[OPUESTA[k]] == s.id
                assert o.celda == (s.celda[0] + DIRS[k][0], s.celda[1] + DIRS[k][1])
        tipos = [s.tipo for s in p.salas]
        for t in ("inicio", "llave", "tesoro", "santuario"):
            assert tipos.count(t) == 1, (seed, t)
        assert len(p.salas[p.salida].puertas) < 4 and sin_cortar(p, p.salida)
print("OK: 2000 semillas")
