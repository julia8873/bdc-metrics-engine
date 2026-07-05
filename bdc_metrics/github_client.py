"""
Cliente mínimo para leer el árbol de ficheros Markdown de un repositorio de
GitHub, usando la Contents API. Sigue el mismo patrón que ya usa el bot de
maubot (github_bot/bot.py): recorrido recursivo de carpetas con aiohttp.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass

import aiohttp

GITHUB_API_BASE = "https://api.github.com"


@dataclass
class ArchivoBdC:
    """Un fichero Markdown descargado de la BdC."""

    ruta: str
    contenido: str


class GithubClientError(Exception):
    """Error de comunicación con la API de GitHub."""


def construir_headers(token: str) -> dict:
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


async def descargar_markdown_del_repo(
    owner: str,
    repo: str,
    token: str = "",
    branch: str = "main",
    ruta_inicial: str = "",
) -> list[ArchivoBdC]:
    """
    Recorre recursivamente el repo desde `ruta_inicial` y devuelve el
    contenido de todos los ficheros `.md` encontrados.
    """
    headers = construir_headers(token)
    async with aiohttp.ClientSession() as session:
        rutas = await _listar_rutas_md(session, owner, repo, headers, ruta_inicial, branch)
        tareas = [
            _descargar_fichero(session, owner, repo, headers, ruta, branch)
            for ruta in rutas
        ]
        resultados = await asyncio.gather(*tareas)
    return [ArchivoBdC(ruta=r, contenido=c) for r, c in zip(rutas, resultados)]


async def _listar_rutas_md(
    session: aiohttp.ClientSession,
    owner: str,
    repo: str,
    headers: dict,
    path: str,
    branch: str,
) -> list[str]:
    url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contents/{path}"
    params = {"ref": branch} if branch else {}
    async with session.get(url, headers=headers, params=params) as resp:
        if resp.status != 200:
            texto = await resp.text()
            raise GithubClientError(
                f"Error {resp.status} listando '{path}' en {owner}/{repo}: {texto}"
            )
        elementos = await resp.json()

    rutas: list[str] = []
    subcarpetas: list[str] = []
    for elem in elementos:
        if elem["type"] == "dir":
            subcarpetas.append(elem["path"])
        elif elem["type"] == "file" and elem["path"].lower().endswith(".md"):
            rutas.append(elem["path"])

    if subcarpetas:
        resultados_sub = await asyncio.gather(
            *[
                _listar_rutas_md(session, owner, repo, headers, sub, branch)
                for sub in subcarpetas
            ]
        )
        for lista in resultados_sub:
            rutas.extend(lista)

    return rutas


async def _descargar_fichero(
    session: aiohttp.ClientSession,
    owner: str,
    repo: str,
    headers: dict,
    path: str,
    branch: str,
) -> str:
    url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contents/{path}"
    params = {"ref": branch} if branch else {}
    raw_headers = dict(headers)
    raw_headers["Accept"] = "application/vnd.github.raw"
    async with session.get(url, headers=raw_headers, params=params) as resp:
        if resp.status != 200:
            texto = await resp.text()
            raise GithubClientError(
                f"Error {resp.status} descargando '{path}' en {owner}/{repo}: {texto}"
            )
        return await resp.text()
