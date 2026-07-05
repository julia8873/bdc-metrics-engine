# bdc-metrics-engine

Motor de cálculo de métricas estructurales para la Base de Conocimiento (BdC)
alojada en GitHub, usada por el bot de Matrix (`maubot` + `github_bot`).

Calcula, por ahora, dos métricas del documento de KPIs de CEPRUD:

1. **Tasa de nodos huérfanos**: porcentaje de archivos `.md` que no tienen
   ningún enlace entrante ni saliente hacia/desde otro documento de la BdC.
2. **Densidad de enlaces internos**: promedio de enlaces salientes de un
   archivo en relación al número de palabras del archivo (global y por
   fichero), para detectar documentos con muy poca conexión (riesgo de
   quedar huérfanos o no encontrarse en preguntas complejas) o con
   demasiada (ruido).

Este repo **no depende de Moodle ni de maubot**: es una librería + CLI
independiente que lee el repo de GitHub y escribe un JSON con los
resultados. Ese JSON es lo que después consumirá el bloque de Moodle
(otro repo, pendiente) o cualquier otro consumidor.

## Instalación

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configuración

Variables de entorno (puedes copiar `.env.example` a `.env`):

```bash
GITHUB_TOKEN=ghp_xxx        # token con permiso de lectura sobre el repo
GITHUB_OWNER=mi-organizacion
GITHUB_REPO=mi-bdc
GITHUB_BRANCH=main          # opcional, por defecto "main"
```

## Uso

```bash
python -m bdc_metrics.cli --output metrics.json
```

Salida (`metrics.json`):

```json
{
  "generado_en": "2026-07-05T12:00:00Z",
  "owner": "mi-organizacion",
  "repo": "mi-bdc",
  "total_archivos_md": 42,
  "nodos_huerfanos": {
    "cantidad": 5,
    "tasa": 0.119,
    "archivos": ["asignaturas/tema3/nota_suelta.md", "..."]
  },
  "densidad_enlaces": {
    "media_global": 0.0084,
    "por_archivo": {
      "asignaturas/tema1/intro.md": {
        "enlaces_salientes": 3,
        "num_palabras": 420,
        "densidad": 0.0071
      }
    }
  }
}
```

## Cómo se detectan los enlaces

Se reconocen dos sintaxis dentro de cada `.md`:

- Enlaces markdown a otros ficheros del propio repo: `[texto](ruta/al/fichero.md)`
- Wikilinks al estilo Obsidian: `[[ruta/al/fichero]]` o `[[ruta/al/fichero|alias]]`

Los enlaces externos (`http://`, `https://`, anclas `#seccion`) se ignoran:
no cuentan como conexión entre nodos de la BdC.

## Ejecutar los tests

```bash
pip install -r requirements.txt
pytest
```

Los tests no requieren red: usan un pequeño conjunto de ficheros de ejemplo
en memoria para validar el cálculo de las dos métricas.

## Próximos pasos (fuera de este repo)

- Repo `moodle-block-bdcmetrics`: bloque de Moodle/PRADO que lee el
  `metrics.json` generado aquí (o llama a un endpoint que lo sirva) y lo
  muestra en el curso.
- Añadir el resto de métricas del documento de KPIs (profundidad del
  árbol, existencia de `AGENTS.md`/`LOG.md`/`INDEX.md`, frontmatter, etc.)
  como nuevos módulos en `bdc_metrics/`.
