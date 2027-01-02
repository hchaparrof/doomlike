"""Versión 2D: la aguja rebota como en dibujos animados."""
from vista_arma import Conducta as Base


class Conducta(Base):
    def __init__(self):
        self.aguja, self.vel = 1.0, 0.0

    def actualizar(self, arma, dt, municion):
        nivel = min((municion or 0) / 40, 1.0)
        if arma.clip == "recargar" and arma.t > 0.47 * arma.duracion(arma.nombre, "recargar"):
            nivel = 1.0                                   # la botella nueva llega llena
        self.vel += ((nivel - self.aguja) * 180 - self.vel * 9) * dt      # resorte
        if arma.destello > 0.8:
            self.vel -= 1.5
        self.aguja = min(max(self.aguja + self.vel * dt, -0.05), 1.05)
        arma.ajuste["aguja"] = dict(giro=-135 + 270 * self.aguja)
        arma.uniforme["nivel"] = min(max(self.aguja, 0.0), 1.0)
