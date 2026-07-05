"""
Cálculo de dos métricas del documento de KPIs de CEPRUD para la BdC:

  1. Tasa de nodos huérfanos: % de archivos sin ningún enlace entrante ni
     saliente hacia/desde otro documento de la BdC.
  2. Densidad de enlaces internos: enlaces salientes de un archivo en
     relación al número de palabras del archivo.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .links import extraer_enlaces

PATRON_PALABRA = re.compile(r"\w+", re.UNICODE)


@dataclass
class Grafo:
    """Grafo dirigido de enlaces entre documentos de la BdC."""

    rutas: set[str]
    salientes: dict[str, set[str]] = field(default_factory=dict)
    entrantes: dict[str, set[str]] = field(default_factory=dict)


def contar_palabras(texto: str) -> int:
    return len(PATRON_PALABRA.findall(texto))


def construir_grafo(archivos: dict[str, str]) -> Grafo:
    """
    `archivos` es un dict {ruta: contenido}. Solo se cuentan como enlace los
    destinos que efectivamente existen dentro de `archivos` (para no
    contaminar la métrica con enlaces rotos o a ficheros fuera de la BdC).
    """
    rutas = set(archivos.keys())
    grafo = Grafo(rutas=rutas)
    for ruta in rutas:
        grafo.salientes[ruta] = set()
        grafo.entrantes[ruta] = set()

    for ruta, contenido in archivos.items():
        destinos = extraer_enlaces(ruta, contenido)
        destinos_validos = {d for d in destinos if d in rutas}
        grafo.salientes[ruta] = destinos_validos
        for destino in destinos_validos:
            grafo.entrantes[destino].add(ruta)

    return grafo


def calcular_tasa_nodos_huerfanos(grafo: Grafo) -> dict:
    """
    Un nodo es huérfano si no tiene enlaces salientes NI entrantes: está
    completamente desconectado del resto de la BdC.
    """
    huerfanos = [
        ruta
        for ruta in sorted(grafo.rutas)
        if not grafo.salientes.get(ruta) and not grafo.entrantes.get(ruta)
    ]
    total = len(grafo.rutas)
    tasa = (len(huerfanos) / total) if total else 0.0
    return {
        "cantidad": len(huerfanos),
        "tasa": round(tasa, 4),
        "archivos": huerfanos,
    }


def calcular_densidad_enlaces(grafo: Grafo, archivos: dict[str, str]) -> dict:
    """
    Densidad por archivo = enlaces_salientes / num_palabras.
    La media global es la media de las densidades por archivo (no el total
    de enlaces entre el total de palabras, para no dejar que los ficheros
    muy largos dominen el promedio).
    """
    por_archivo: dict[str, dict] = {}
    densidades: list[float] = []

    for ruta in sorted(grafo.rutas):
        num_palabras = contar_palabras(archivos[ruta])
        num_enlaces = len(grafo.salientes.get(ruta, set()))
        densidad = (num_enlaces / num_palabras) if num_palabras else 0.0
        por_archivo[ruta] = {
            "enlaces_salientes": num_enlaces,
            "num_palabras": num_palabras,
            "densidad": round(densidad, 6),
        }
        densidades.append(densidad)

    media_global = sum(densidades) / len(densidades) if densidades else 0.0
    return {
        "media_global": round(media_global, 6),
        "por_archivo": por_archivo,
    }


def calcular_metricas(archivos: dict[str, str]) -> dict:
    """Punto de entrada: recibe {ruta: contenido} y devuelve ambas métricas."""
    grafo = construir_grafo(archivos)
    return {
        "total_archivos_md": len(archivos),
        "nodos_huerfanos": calcular_tasa_nodos_huerfanos(grafo),
        "densidad_enlaces": calcular_densidad_enlaces(grafo, archivos),
    }
