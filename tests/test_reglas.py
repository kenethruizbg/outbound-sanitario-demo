from agente.programa import comprobar, probabilidad, puntuar

C = {"id": "C1", "nombre": "Grupo Faro", "ciudad": "Bilbao", "sedes": 6, "llamadas_semana": 1320,
     "ofertas_recepcion_abiertas": 3, "software_gestion": "Gesden", "contacto_cargo": "CEO",
     "senal": "ofertas_recepcion", "senal_texto": "Tiene ofertas abiertas de recepcionista"}


def test_cifra_inventada_bloquea():
    e = {"asunto": "Recepción en Grupo Faro", "cuerpo": "Vi que tenéis 3 ofertas y 1320 llamadas. Reducimos un 40 %. ¿Hablamos?"}
    assert any("40" in f for f in comprobar(e, C))


def test_email_correcto_pasa():
    e = {"asunto": "Recepción en Grupo Faro", "cuerpo": "Vi que tenéis 3 ofertas de recepción abiertas para 6 sedes. ¿Te enseño cómo cogemos esas llamadas?"}
    assert comprobar(e, C) == []


def test_una_sola_pregunta():
    e = {"asunto": "x", "cuerpo": "¿Sí? ¿No?"}
    assert any("preguntas" in f for f in comprobar(e, C))


def test_senal_sube_valor_esperado():
    sin = {**C, "senal": "ninguna", "ofertas_recepcion_abiertas": 0}
    assert probabilidad(C) > probabilidad(sin)
    assert puntuar([sin, C])[0]["id"] == "C1"


def test_cifra_del_texto_de_la_senal_vale():
    c = {**C, "senal_texto": "Ha incorporado un director de operaciones en los últimos 3 meses"}
    e = {"asunto": "x", "cuerpo": "Habéis incorporado director hace menos de 3 meses en 6 sedes. ¿Hablamos?"}
    assert comprobar(e, c) == []
