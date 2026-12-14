"""Programa outbound: puntuar por valor esperado, escribir el primer contacto y medir.

1. Puntuar (código): probabilidad de respuesta según señales x tamaño del contrato = valor esperado.
2. Escribir (modelo): un email corto por cuenta, solo con datos de su ficha.
3. Comprobar (código): cada número del email existe en la ficha, menos de 90 palabras, una sola pregunta.
   Si falla, se devuelve al modelo con el motivo, una vez. Si vuelve a fallar, no se envía.
4. Atribuir (código): hoja con la cuenta, la señal usada, el valor esperado y el estado.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Callable

import anthropic

MODELO = os.environ.get("MODELO", "claude-opus-5-5")

# Supuestos del programa. Son hipótesis para la demo, no datos de nadie: se cambian aquí.
PRECIO_SEDE_ANUAL = 6000  # € por sede y año
TASA_BASE = 0.03  # respuesta de un email frío sin señal
MULTIPLICADOR = {"abre_sede": 2.5, "ofertas_recepcion": 3.0, "resenas_telefono": 2.0, "nuevo_director_ops": 2.0, "ninguna": 1.0}
PALABRAS_MAX = 90
MINUTOS_LLAMADA = 15  # la petición del programa: una llamada de 15 minutos

ESQUEMA = {
    "type": "object",
    "properties": {
        "asunto": {"type": "string"},
        "cuerpo": {"type": "string"},
        "dato_usado": {"type": "string", "description": "Qué dato de la ficha justifica escribir ahora"},
    },
    "required": ["asunto", "cuerpo", "dato_usado"],
    "additionalProperties": False,
}

SISTEMA = """Escribes el primer email frío de un programa outbound para un producto de agentes de voz que cogen las llamadas \
de pacientes (citas, cambios, recordatorios) en grupos de clínicas dentales.

Reglas:
- Español de España, tuteo profesional, sin markdown, sin emojis.
- Máximo 70 palabras en el cuerpo: cuéntalas. Sin saludo largo ni firma.
- Abre con el dato concreto de la ficha que justifica escribir hoy (la señal; si no hay, el volumen de llamadas o las sedes).
- Usa solo cifras que estén en la ficha. No inventes porcentajes, clientes ni resultados.
- Una sola pregunta al final, que se responda con sí o no. Si pides una llamada, es de 15 minutos.
- No digas que es IA en el asunto.
- No supongas nada que no diga la ficha (por ejemplo, que el destinatario es quien acaba de llegar)."""


def probabilidad(c: dict) -> float:
    p = TASA_BASE * MULTIPLICADOR[c["senal"]]
    if c["ofertas_recepcion_abiertas"] >= 2:
        p *= 1.3
    if c["software_gestion"] in ("Gesden", "Clinic Cloud", "Dentalink"):
        p *= 1.2  # integración conocida: menos fricción en la demo
    return round(min(p, 0.35), 4)


def puntuar(cuentas: list[dict]) -> list[dict]:
    filas = []
    for c in cuentas:
        p = probabilidad(c)
        contrato = c["sedes"] * PRECIO_SEDE_ANUAL
        filas.append({**c, "p_respuesta": p, "contrato_anual": contrato, "valor_esperado": round(p * contrato)})
    return sorted(filas, key=lambda f: f["valor_esperado"], reverse=True)


def numeros(texto: str) -> set[str]:
    return {n.replace(".", "") for n in re.findall(r"\d[\d.]*", texto)}


def comprobar(email: dict, c: dict) -> list[str]:
    fallos = []
    permitidos = {str(v) for v in c.values() if isinstance(v, int)} | numeros(c["senal_texto"]) | {str(MINUTOS_LLAMADA)}
    inventados = numeros(email["asunto"] + " " + email["cuerpo"]) - permitidos
    if inventados:
        fallos.append(f"cifras que no están en la ficha: {sorted(inventados)}")
    palabras = len(email["cuerpo"].split())
    if palabras > PALABRAS_MAX:
        fallos.append(f"{palabras} palabras (máximo {PALABRAS_MAX})")
    if email["cuerpo"].count("?") != 1:
        fallos.append(f"{email['cuerpo'].count('?')} preguntas (tiene que haber una)")
    return fallos


class Redactor:
    def __init__(self, llamar: Callable[..., Any] | None = None):
        if llamar is None:
            cliente = anthropic.Anthropic()

            def llamar(**kw: Any) -> Any:
                return cliente.beta.messages.create(
                    model=MODELO, betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kw)

        self._llamar = llamar
        self.tokens = 0

    def _pedir(self, mensajes: list[dict]) -> tuple[dict, Any]:
        resp = self._llamar(max_tokens=2000, system=SISTEMA, messages=mensajes,
                            output_config={"effort": "low", "format": {"type": "json_schema", "schema": ESQUEMA}})
        self.tokens += resp.usage.input_tokens + resp.usage.output_tokens
        if resp.stop_reason != "end_turn":
            raise RuntimeError(f"respuesta incompleta: {resp.stop_reason}")
        return json.loads("".join(b.text for b in resp.content if b.type == "text")), resp

    def escribir(self, c: dict) -> dict:
        ficha = {k: c[k] for k in ("nombre", "ciudad", "sedes", "llamadas_semana", "ofertas_recepcion_abiertas",
                                   "software_gestion", "contacto_cargo", "senal_texto")}
        mensajes = [{"role": "user", "content": json.dumps(ficha, ensure_ascii=False)}]
        email, resp = self._pedir(mensajes)
        fallos = primeros = comprobar(email, c)
        intentos = 1
        if fallos:
            mensajes += [{"role": "assistant", "content": resp.content},
                         {"role": "user", "content": "No cumple: " + "; ".join(fallos) + ". Reescríbelo."}]
            email, _ = self._pedir(mensajes)
            fallos = comprobar(email, c)
            intentos = 2
        return {**email, "intentos": intentos, "fallos": fallos, "fallos_primer_intento": primeros, "estado": "listo" if not fallos else "bloqueado"}
