"""Pistola de aire: el manómetro y el tanque SON el contador de munición."""
from vista_arma import Conducta as Base

LLENO = 40


class Conducta(Base):
    def __init__(self):
        self.aguja = 1.0

    def actualizar(self, arma, dt, municion):
        nivel = min((municion or 0) / LLENO, 1.0)
        self.aguja += (nivel - self.aguja) * min(1.0, dt * 8)
        temblor = 14 if arma.destello > 0.2 else 0
        arma.ajuste["aguja"] = dict(giro=-135 + 270 * self.aguja + temblor * arma.rng.uniform(-1, 1))
        arma.uniforme["tanque"] = self.aguja
