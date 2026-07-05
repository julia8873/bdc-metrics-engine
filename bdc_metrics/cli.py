"""
Punto de entrada: descarga la BdC desde GitHub, calcula las métricas y las
escribe en un fichero JSON.

Uso:
    python -m bdc_metrics.cli --output metrics.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from datetime import datetime, timezone

from dotenv import load_dotenv

from .github_client import GithubClientError, descargar_markdown_del_repo
from .metrics import calcular_metricas


def parsear_argumentos(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Calcula métricas de la BdC en GitHub.")
    parser.add_argument("--owner", default=os.getenv("GITHUB_OWNER", ""))
    parser.add_argument("--repo", default=os.getenv("GITHUB_REPO", ""))
    parser.add_argument("--branch", default=os.getenv("GITHUB_BRANCH", "main"))
    parser.add_argument("--token", default=os.getenv("GITHUB_TOKEN", ""))
    parser.add_argument("--path", default="", help="Subcarpeta inicial dentro del repo (opcional).")
    parser.add_argument("--output", default="metrics.json", help="Fichero JSON de salida.")
    return parser.parse_args(argv)


async def ejecutar(args: argparse.Namespace) -> dict:
    if not args.owner or not args.repo:
        raise SystemExit("Faltan --owner/--repo (o GITHUB_OWNER/GITHUB_REPO en el entorno).")

    archivos_bdc = await descargar_markdown_del_repo(
        owner=args.owner,
        repo=args.repo,
        token=args.token,
        branch=args.branch,
        ruta_inicial=args.path,
    )
    archivos = {a.ruta: a.contenido for a in archivos_bdc}

    resultado = calcular_metricas(archivos)
    resultado["generado_en"] = datetime.now(timezone.utc).isoformat()
    resultado["owner"] = args.owner
    resultado["repo"] = args.repo
    return resultado


def main(argv: list[str] | None = None) -> None:
    load_dotenv()
    args = parsear_argumentos(argv if argv is not None else sys.argv[1:])

    try:
        resultado = asyncio.run(ejecutar(args))
    except GithubClientError as exc:
        print(f"Error al leer el repositorio: {exc}", file=sys.stderr)
        sys.exit(1)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=2)

    print(f"Métricas escritas en {args.output}")
    print(f"  - Nodos huérfanos: {resultado['nodos_huerfanos']['cantidad']} "
          f"({resultado['nodos_huerfanos']['tasa'] * 100:.1f}%)")
    print(f"  - Densidad media de enlaces: {resultado['densidad_enlaces']['media_global']:.6f}")


if __name__ == "__main__":
    main()
