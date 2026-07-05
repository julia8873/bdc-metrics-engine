from bdc_metrics.links import extraer_enlaces
from bdc_metrics.metrics import (
    calcular_densidad_enlaces,
    calcular_metricas,
    calcular_tasa_nodos_huerfanos,
    construir_grafo,
    contar_palabras,
)

ARCHIVOS_EJEMPLO = {
    "asignaturas/tema1/intro.md": (
        "# Introducción\n\n"
        "Este tema se conecta con [el tema 2](../tema2/desarrollo.md) "
        "y con [[asignaturas/tema1/ejercicios]].\n"
    ),
    "asignaturas/tema2/desarrollo.md": (
        "# Desarrollo\n\n"
        "Aquí retomamos lo visto en [[asignaturas/tema1/intro]].\n"
    ),
    "asignaturas/tema1/ejercicios.md": (
        "# Ejercicios\n\nSin enlaces a otros documentos, solo texto suelto.\n"
    ),
    "notas/suelta.md": (
        "# Nota suelta\n\n"
        "Este archivo no enlaza a nada ni nadie enlaza a él. "
        "Tiene bastantes palabras para probar la densidad cero.\n"
    ),
}


def test_extraer_enlaces_markdown_y_wikilink_ignora_externos():
    contenido = (
        "Ver [guía](../tema2/desarrollo.md), "
        "[[asignaturas/tema1/ejercicios]], "
        "[web externa](https://example.com), "
        "y [ancla local](#seccion)."
    )
    enlaces = extraer_enlaces("asignaturas/tema1/intro.md", contenido)
    assert "asignaturas/tema2/desarrollo.md" in enlaces
    assert "asignaturas/tema1/ejercicios.md" in enlaces
    assert not any("example.com" in e for e in enlaces)
    assert len(enlaces) == 2


def test_grafo_solo_cuenta_enlaces_a_ficheros_existentes():
    grafo = construir_grafo(ARCHIVOS_EJEMPLO)
    assert grafo.salientes["asignaturas/tema1/intro.md"] == {
        "asignaturas/tema2/desarrollo.md",
        "asignaturas/tema1/ejercicios.md",
    }
    assert grafo.entrantes["asignaturas/tema1/intro.md"] == {
        "asignaturas/tema2/desarrollo.md"
    }


def test_tasa_nodos_huerfanos():
    grafo = construir_grafo(ARCHIVOS_EJEMPLO)
    resultado = calcular_tasa_nodos_huerfanos(grafo)
    # "notas/suelta.md" no tiene ni salientes ni entrantes -> huérfano.
    # "ejercicios.md" tiene un entrante (desde intro.md) -> NO es huérfano.
    assert resultado["archivos"] == ["notas/suelta.md"]
    assert resultado["cantidad"] == 1
    assert resultado["tasa"] == round(1 / 4, 4)


def test_densidad_enlaces_por_archivo_y_media_global():
    grafo = construir_grafo(ARCHIVOS_EJEMPLO)
    resultado = calcular_densidad_enlaces(grafo, ARCHIVOS_EJEMPLO)

    datos_intro = resultado["por_archivo"]["asignaturas/tema1/intro.md"]
    assert datos_intro["enlaces_salientes"] == 2
    assert datos_intro["num_palabras"] == contar_palabras(
        ARCHIVOS_EJEMPLO["asignaturas/tema1/intro.md"]
    )
    assert datos_intro["densidad"] == round(2 / datos_intro["num_palabras"], 6)

    datos_suelta = resultado["por_archivo"]["notas/suelta.md"]
    assert datos_suelta["enlaces_salientes"] == 0
    assert datos_suelta["densidad"] == 0.0

    assert resultado["media_global"] >= 0.0


def test_calcular_metricas_end_to_end():
    resultado = calcular_metricas(ARCHIVOS_EJEMPLO)
    assert resultado["total_archivos_md"] == 4
    assert "nodos_huerfanos" in resultado
    assert "densidad_enlaces" in resultado
    assert resultado["nodos_huerfanos"]["cantidad"] == 1


def test_contar_palabras_basico():
    assert contar_palabras("hola mundo, esto son cinco palabras") == 6
    assert contar_palabras("") == 0
