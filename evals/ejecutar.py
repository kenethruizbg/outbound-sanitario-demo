"""Ejecuta el programa sobre las 15 cuentas de más valor esperado y deja la hoja de atribución.

    uv run python -m evals.ejecutar
"""

import csv
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from agente.programa import Redactor, puntuar

RAIZ = Path(__file__).resolve().parent.parent
N = 15


def main() -> None:
    cuentas = json.loads((RAIZ / "datos" / "cuentas.json").read_text())
    ranking = puntuar(cuentas)
    top = ranking[:N]
    r = Redactor()
    t0 = time.time()
    with ThreadPoolExecutor(5) as pool:
        emails = list(pool.map(r.escribir, top))
    filas = [{**c, "email": e} for c, e in zip(top, emails)]
    listos = [f for f in filas if f["email"]["estado"] == "listo"]
    resumen = {
        "fecha": time.strftime("%Y-%m-%d %H:%M"), "cuentas": len(cuentas), "contactadas": N,
        "listos": len(listos), "bloqueados": N - len(listos),
        "a_la_primera": sum(f["email"]["intentos"] == 1 and f["email"]["estado"] == "listo" for f in filas),
        "respuestas_esperadas": round(sum(f["p_respuesta"] for f in listos), 2),
        "pipeline_esperado": sum(f["valor_esperado"] for f in listos),
        "pipeline_esperado_resto": sum(f["valor_esperado"] for f in ranking[N:]),
        "palabras_media": round(sum(len(f["email"]["cuerpo"].split()) for f in listos) / max(len(listos), 1), 1),
        "segundos": round(time.time() - t0, 1), "tokens": r.tokens,
    }
    (RAIZ / "resultados" / "ejecucion.json").write_text(json.dumps({**resumen, "filas": filas}, ensure_ascii=False, indent=2))
    with open(RAIZ / "resultados" / "atribucion.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["cuenta", "ciudad", "sedes", "senal", "p_respuesta", "contrato_anual", "valor_esperado",
                    "asunto", "dato_usado", "estado", "respondio", "reunion", "oportunidad"])
        for f in filas:
            w.writerow([f["nombre"], f["ciudad"], f["sedes"], f["senal"], f["p_respuesta"], f["contrato_anual"],
                        f["valor_esperado"], f["email"]["asunto"], f["email"]["dato_usado"], f["email"]["estado"], "", "", ""])
    print({k: v for k, v in resumen.items()})
    for f in filas:
        e = f["email"]
        marca = "✓" if e["estado"] == "listo" else "✗"
        print(f"\n{marca} {f['nombre']} · VE {f['valor_esperado']} € · intentos {e['intentos']} {e['fallos'] or ''}\n  {e['asunto']}\n  {e['cuerpo']}")


if __name__ == "__main__":
    main()
