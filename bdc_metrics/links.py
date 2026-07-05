"""
Extracción de enlaces internos entre documentos de la BdC.

Se reconocen dos sintaxis:
  - Markdown estándar:  [texto](ruta/al/fichero.md)
  - Wikilinks estilo Obsidian: [[ruta/al/fichero]] o [[ruta/al/fichero|alias]]

Los enlaces externos (http/https) y las anclas dentro del propio documento
(#seccion) se ignoran: no representan una conexión entre nodos de la BdC.
"""

from __future__ import annotations

import re

PATRON_MD_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
PATRON_WIKILINK = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]")


def _es_enlace_externo_o_ancla(destino: str) -> bool:
    destino = destino.strip()
    if not destino or destino.startswith("#"):
        return True
    if destino.startswith(("http://", "https://", "mailto:")):
        return True
    return False


def _resolver_relativa(origen: str, destino: str) -> str:
    """
    Resuelve una ruta de enlace markdown estándar (relativa al fichero que
    la contiene, admite '../') contra la carpeta de `origen`.
    """
    if destino.startswith("/"):
        return destino.lstrip("/")

    carpeta_origen = origen.rsplit("/", 1)[0] if "/" in origen else ""
    partes = (carpeta_origen.split("/") if carpeta_origen else []) + destino.split("/")
    pila: list[str] = []
    for parte in partes:
        if parte in ("", "."):
            continue
        if parte == "..":
            if pila:
                pila.pop()
            continue
        pila.append(parte)
    return "/".join(pila)


def _con_extension_md(ruta: str) -> str:
    return ruta if ruta.lower().endswith(".md") else ruta + ".md"


def extraer_enlaces(ruta_origen: str, contenido: str) -> set[str]:
    """
    Devuelve el conjunto de rutas (normalizadas, relativas a la raíz del
    repo) a las que enlaza el documento `ruta_origen`.

    - Los enlaces markdown `[texto](ruta)` se resuelven de forma relativa a
      la carpeta donde vive `ruta_origen`, como hace cualquier visor de
      Markdown/GitHub.
    - Los wikilinks `[[ruta]]` se interpretan como rutas ya relativas a la
      raíz del repo (convención habitual de Obsidian/Foam).
    """
    enlaces: set[str] = set()

    for destino in PATRON_MD_LINK.findall(contenido):
        if _es_enlace_externo_o_ancla(destino):
            continue
        destino_sin_ancla = destino.split("#", 1)[0].strip()
        if not destino_sin_ancla:
            continue
        ruta = _con_extension_md(_resolver_relativa(ruta_origen, destino_sin_ancla))
        if ruta and ruta != ruta_origen:
            enlaces.add(ruta)

    for destino in PATRON_WIKILINK.findall(contenido):
        destino_sin_ancla = destino.split("#", 1)[0].strip()
        if not destino_sin_ancla:
            continue
        ruta = _con_extension_md(destino_sin_ancla.lstrip("/"))
        if ruta and ruta != ruta_origen:
            enlaces.add(ruta)

    return enlaces
