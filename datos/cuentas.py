"""60 cuentas ficticias de un segmento sanitario: grupos de clínicas dentales con varias sedes en España.

    uv run python -m datos.cuentas

Nombres, cifras y señales son inventados. En un programa real esta tabla saldría del CRM y del enriquecimiento.
"""

import json
import random
from pathlib import Path

random.seed(11)
AQUI = Path(__file__).resolve().parent

PREFIJOS = ["Clínicas", "Grupo", "Dental", "Sonrisas", "Odonto", "Centros"]
NOMBRES = ["Arganzuela", "Ribera", "Levante", "Montaña", "Bahía", "Meseta", "Olivo", "Faro", "Alameda", "Puerto",
           "Sierra", "Vega", "Mirador", "Atalaya", "Retiro", "Cierzo", "Albor", "Duero", "Ebro", "Turia"]
CIUDADES = ["Madrid", "Barcelona", "Valencia", "Sevilla", "Bilbao", "Málaga", "Zaragoza", "Murcia", "Valladolid", "Alicante"]
SOFTWARE = ["Gesden", "Clinic Cloud", "Dentalink", "propio", "desconocido"]
SENALES = [
    ("abre_sede", "Ha anunciado la apertura de una sede nueva"),
    ("ofertas_recepcion", "Tiene ofertas abiertas de recepcionista o call center"),
    ("resenas_telefono", "Varias reseñas recientes se quejan de que no cogen el teléfono"),
    ("nuevo_director_ops", "Ha incorporado un director de operaciones en los últimos 3 meses"),
    ("ninguna", ""),
]


def main() -> None:
    cuentas, usados = [], set()
    while len(cuentas) < 60:
        nombre = f"{random.choice(PREFIJOS)} {random.choice(NOMBRES)}"
        if nombre in usados:
            continue
        usados.add(nombre)
        sedes = random.choice([2, 3, 3, 4, 5, 6, 8, 12, 18])
        senal, texto = random.choices(SENALES, weights=[2, 3, 2, 1, 4])[0]
        cuentas.append({
            "id": f"C{len(cuentas) + 1:03d}",
            "nombre": nombre,
            "ciudad": random.choice(CIUDADES),
            "sedes": sedes,
            "llamadas_semana": sedes * random.choice([180, 220, 260, 320, 400]),
            "ofertas_recepcion_abiertas": random.choice([0, 0, 1, 2, 3]) if senal != "ofertas_recepcion" else random.choice([2, 3, 4]),
            "software_gestion": random.choice(SOFTWARE),
            "contacto_cargo": random.choice(["Director de operaciones", "CEO", "Gerente", "Responsable de atención al paciente"]),
            "senal": senal,
            "senal_texto": texto,
        })
    (AQUI / "cuentas.json").write_text(json.dumps(cuentas, ensure_ascii=False, indent=2))
    print(f"{len(cuentas)} cuentas")


if __name__ == "__main__":
    main()
