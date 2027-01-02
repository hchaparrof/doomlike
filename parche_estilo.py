"""Parche de un solo uso: tecla T en la partida para alternar el arma 3D / 2D.
Ejecutar después de parche_armas.py."""
from pathlib import Path

archivo = Path(__file__).parent / "juego.py"
texto = archivo.read_text(encoding="utf-8")
ancla = '            elif key == "r":\n'
if "alternar_estilo" in texto:
    raise SystemExit("juego.py ya tiene la tecla T")
if "self.vista" not in texto or texto.count(ancla) != 1:
    raise SystemExit("Ejecuta antes parche_armas.py. No cambié nada.")
nuevo = '            elif key == "t":\n                self.vista.alternar_estilo()\n'
archivo.write_text(texto.replace(ancla, nuevo + ancla), encoding="utf-8")
print("Listo: T alterna el estilo del arma.")
