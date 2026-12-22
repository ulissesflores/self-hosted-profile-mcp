<!--
SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
SPDX-License-Identifier: MIT
-->

# Contribuir

[English](../../CONTRIBUTING.md) · [Português (Brasil)](CONTRIBUTING.pt-BR.md) · **Español** · [Italiano](CONTRIBUTING.it.md) · [עברית](CONTRIBUTING.he.md)

Si hay alguna diferencia entre las versiones, el texto en inglés es la referencia.

Gracias por pasarte por aquí. Este es un proyecto pequeño con un objetivo acotado: el perfil de una sola persona, servido de forma segura a aplicaciones de IA.
Los cambios que lo mantienen pequeño y mantienen ciertas las garantías del README son los más fáciles de aceptar.

## Preparar el entorno

```bash
git clone https://github.com/ulissesflores/self-hosted-profile-mcp.git && cd self-hosted-profile-mcp
uv sync
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run interrogate .      # todo módulo, clase y función tiene docstring (estilo numpy)
```

Git, Python 3.13 y [uv](https://docs.astral.sh/uv/) son los únicos requisitos. Las pruebas no necesitan red ni cuenta de GitHub.

## Antes de abrir un pull request

1. **Primero las pruebas.** Un cambio de comportamiento viene con una prueba que falla sin él. Todo lo que toque el filtro, el flujo de consentimiento o el panel necesita una prueba del caso denegado, no solo del permitido.
2. **Conserva las garantías.** Denegar por defecto, una cuenta por id numérico, ningún contenido en el registro de acceso, una sección denegada que parezca una inexistente. Si un cambio debilita alguna, necesita un ADR en `docs/adr/` que explique el porqué.
3. **Ninguna pieza móvil nueva sin un segundo uso.** Prefiere la biblioteca estándar y lo que ya es una dependencia.
4. **Ningún dato personal.** Usa nombres inventados, direcciones `example.com` y las secciones de ejemplo genéricas. Una prueba (`tests/test_privacy.py`) recorre el repositorio en busca de filtraciones comunes.
5. **Archivos generados.** El banner, las tarjetas de hallazgos y los diagramas los produce código (`assets/brand/make_brand.py`, `docs/assets/make_diagrams.py`). Edita el generador, ejecútalo y haz commit del resultado; las pruebas comprueban los números de las imágenes.
6. **Docstrings.** Todo módulo, clase, método y función, incluidos los de las pruebas, tiene una docstring en estilo numpy con un resumen de una línea en imperativo. El CI ejecuta `ruff` (conjunto de reglas `D`) e `interrogate` al 100 %.
7. **Documentación primero en inglés.** Las traducciones viven en `README.<lang>.md` y deben llevar los mismos números y las mismas secciones que el README en inglés.

## Cambiar FastMCP

FastMCP está fijado a propósito ([ADR 0007](../adr/0007-pinned-fastmcp-private-attributes.md)). Para actualizarlo: cambia la versión fijada en `pyproject.toml`, ejecuta `uv lock`, corre toda la suite y lee cada fallo antes de corregirlo; un fallo puede significar que un hook cambió de forma.

## Commits

Título corto en imperativo (unos 50 caracteres) y un cuerpo solo cuando el motivo no sea evidente. Firma tus commits si puedes (consulta [docs/verifying.md](../verifying.md)).

## Seguridad

No abras issues públicas por vulnerabilidades; consulta [SECURITY.md](../../SECURITY.md).

La participación se rige por el [Código de Conducta](CODE_OF_CONDUCT.es.md).
