<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/banner-es-dark.svg">
  <img alt="self-hosted-profile-mcp: tu perfil, servido a tus apps de IA. Solo las secciones que marques." src="assets/brand/banner-es-light.svg" width="100%">
</picture>

**Dile a cada IA quién eres una sola vez. Decide, app por app y sección por sección, qué puede leer cada una.**

[English](README.md) · [Português (Brasil)](README.pt-BR.md) · **Español** · [Italiano](README.it.md) · [עברית](README.he.md)

[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25531596-0f766e)](https://doi.org/10.5281/zenodo.25531596)
![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-0f766e)
![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-0f766e)
![pruebas: 432](https://img.shields.io/badge/tests-432-0f766e)
![servidor MCP](https://img.shields.io/badge/MCP-server-0f766e)
![FastMCP 4.2.9](https://img.shields.io/badge/FastMCP-4.2.9-0f766e)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/18493/badge)](https://www.bestpractices.dev/projects/18493)

</div>

> [!IMPORTANT]
> **Qué es.** Un servidor pequeño que alojas tú mismo. Publica tu perfil personal (un archivo Markdown por
> sección) a apps de IA mediante el [Model Context Protocol](docs/how-mcp-works.md). Entras con una única
> cuenta de GitHub y, cuando una app se conecta, ves una pantalla con una casilla por sección, **todas sin
> marcar**. La app lee solo lo que marques. Puedes cambiarlo o cortar la app cuando quieras, y cada lectura
> queda registrada sin su contenido.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/cards-es-dark.svg">
  <img alt="0 secciones marcadas por defecto; 4 herramientas, todas filtradas por el permiso de la app; 4 direcciones de retorno integradas; 432 pruebas" src="assets/brand/cards-es-light.svg" width="100%">
</picture>

## Por qué existe: seis dolores, y la pieza que resuelve cada uno

| El dolor | Qué lo resuelve |
|---|---|
| Repites quién eres a cada IA | Un perfil, una dirección; cualquier app MCP lo lee |
| Compartir es todo o nada | Una pantalla de consentimiento por app con una casilla por sección |
| Una app de terceros ve lo que no debe | Un permiso comprobado en cada llamada; una sección denegada parece inexistente |
| No hay forma de cortar el acceso de una app | Revocar en el panel; la siguiente llamada falla |
| No sabes quién leyó qué | Un registro de accesos: app, sección, hora, nunca el contenido |
| Los datos sensibles acaban fuera de tu máquina | Un MCP local para ellos; nunca van a la carpeta alojada |

Cada fila tiene una explicación más larga, el código y la prueba que la demuestra en
[docs/pain-points.md](docs/pain-points.md) (documentación en inglés).

## Míralo funcionar

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/demo/consent-filter-dark.gif">
  <img alt="Grabación de terminal: dos apps con permisos distintos listan y leen secciones distintas; una sección denegada responde 'unknown section'; el registro muestra solo nombres" src="assets/demo/consent-filter-light.gif" width="760">
</picture>
</p>

Dos apps, un perfil. La app de notas recibió dos secciones; el agente de código recibió tres. Una sección que
la app no recibió responde exactamente igual que una sección que no existe.

## Inicio rápido (sin servidor)

```bash
git clone https://github.com/ulissesflores/self-hosted-profile-mcp.git self-hosted-profile-mcp && cd self-hosted-profile-mcp
uv sync
uv run pytest -q          # 432 passed
uv run python examples/demo.py
```

La demostración de arriba es el último comando. Para ejecutarlo de verdad en tu dominio, sigue la
[guía de autoalojamiento](docs/self-hosting.md): OAuth App de GitHub, archivo de entorno, systemd, nginx,
primer inicio de sesión, conexión de claude.ai, ChatGPT o Claude Code.

## Cómo funciona

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/login-flow-dark.svg">
  <img alt="Recorrido del inicio de sesión entre tú, la app de IA, este servidor y GitHub, en ocho pasos" src="docs/assets/login-flow-light.svg" width="100%">
</picture>

Si MCP es nuevo para ti, empieza por [Cómo funciona MCP](docs/how-mcp-works.md) (también como
[página interactiva](docs/how-mcp-works.html)): protocolo, API, servidor y cliente, un servidor de ocho líneas
que puedes ejecutar, los mensajes JSON y el inicio de sesión de arriba, paso a paso. El diseño está en
[docs/architecture.md](docs/architecture.md) y cada decisión tiene un registro en [docs/adr](docs/adr/README.md).

## De un vistazo

| | |
|---|---|
| Herramientas | `list_sections`, `read_section`, `read_profile`, `propose_fact` (se puede desactivar) |
| Inicio de sesión | OAuth de GitHub, restringido a **una cuenta por id numérico** |
| Consentimiento | Por app y por sección, denegado por defecto, modificable después |
| Direcciones de retorno | Lista cerrada (claude.ai, ChatGPT, loopback); el propietario libera otras en el panel |
| Panel | Apps, secciones, revocar, direcciones liberadas, registro de accesos; login propio, CSRF, CSP estricta |
| Datos sensibles | MCP local por stdio, comando externo de descifrado opcional |
| Stack | Python 3.13, [FastMCP](https://gofastmcp.com) fijado en 4.2.9, sin base de datos |
| Configuración | Variables de entorno `PROFILE_*` ([lista](docs/self-hosting.md#4-configure-the-environment)) |

## Qué se afirma y qué no

| Afirmado (y probado) | No afirmado |
|---|---|
| Solo la cuenta de GitHub configurada obtiene un token o abre el panel | Que una app a la que se dio una sección no pueda copiar lo que leyó |
| Una app lee solo las secciones marcadas para ella, en cada llamada | Protección frente a un servidor comprometido o un archivo de entorno filtrado |
| Revocar o editar un permiso se aplica en la siguiente llamada | Varios usuarios, grupos o roles: una persona, un perfil |
| El registro de accesos nunca guarda contenido | Una pista de auditoría a prueba de manipulación: el registro es limitado y el nombre de la app es autodeclarado |
| Las direcciones de retorno fuera de la lista cerrada se rechazan hasta que se liberan | Que el framework en el que se apoya no cambie: está fijado y sus ganchos están bloqueados por pruebas ([ADR 0007](docs/adr/0007-pinned-fastmcp-private-attributes.md)) |

Cómo quedan las pruebas del proyecto frente a las once amenazas de la guía de seguridad de MCP, según la lectura del responsable del proyecto ([datos](data/threat-matrix.json)):

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/figures/threats-es-dark.svg">
  <img alt="Las once amenazas de la guía de seguridad de MCP frente a este proyecto: estado de cada una y número de pruebas citadas" src="assets/figures/threats-es-light.svg" width="100%">
</picture>

## Integridad

Las versiones y los builds deben poder ser comprobados por cualquiera: consulta [docs/verifying.md](docs/verifying.md)
para el archivo de checksums, commits firmados, atestación de build y la comprobación de licencias REUSE. Los
commits y las etiquetas de versión del mantenedor se firman con una clave SSH; los commits de squash que GitHub
crea al fusionar un pull request llevan la firma del propio GitHub. Cada versión se archiva en Zenodo bajo el DOI concepto
[10.5281/zenodo.25531596](https://doi.org/10.5281/zenodo.25531596), que lleva siempre a la versión más reciente.

```bash
uv run pytest -q                 # la suite, con las guardas de privacidad y de números
uvx --from "reuse[charset-normalizer]" reuse lint   # cada archivo declara su licencia
```

## Estructura del repositorio

```text
src/profile_mcp/      el servidor (núcleo, permisos, retornos, panel, pantalla de consentimiento, MCP local)
tests/                432 pruebas, incluidas las que fijan los ganchos de FastMCP y los ejemplos de la documentación
docs/                 dolores, cómo funciona MCP, arquitectura, autoalojamiento, verificación, adr/
deploy/               unidad de systemd, fragmentos de nginx, plantilla del archivo de entorno
examples/             un perfil de ejemplo genérico, descripciones, un archivo sensible local, una demo sin conexión
assets/               banner, tarjetas de hallazgos y grabaciones de la demo (generados por código)
```

## El artículo

Este repositorio es el paquete de replicación del Codex Hash Research Report 2026-12, *Consentimiento antes del
inicio de sesión: cuando el consentimiento granular muestra a extraños la lista que debía proteger. Una ablación en un servidor MCP
personal*, publicado en cuatro ediciones, cada una con su propio DOI:

| Edición | DOI | Archivo |
|---|---|---|
| **Español** | [10.5281/zenodo.25531638](https://doi.org/10.5281/zenodo.25531638) | [PDF](docs/paper/paper-final-es.pdf) · [DOCX](docs/paper/paper-final-es.docx) |
| English | [10.5281/zenodo.25531632](https://doi.org/10.5281/zenodo.25531632) | [PDF](docs/paper/paper-final-en.pdf) · [DOCX](docs/paper/paper-final-en.docx) |
| Português (Brasil) | [10.5281/zenodo.25531636](https://doi.org/10.5281/zenodo.25531636) | [PDF](docs/paper/paper-final.pdf) · [DOCX](docs/paper/paper-final.docx) |
| Italiano | [10.5281/zenodo.25531641](https://doi.org/10.5281/zenodo.25531641) | [PDF](docs/paper/paper-final-it.pdf) · [DOCX](docs/paper/paper-final-it.docx) |

## Cómo citar

Cita el software a partir de [CITATION.cff](CITATION.cff); el botón "Cite this repository" de GitHub lee el mismo archivo.

```bibtex
@software{self_hosted_profile_mcp,
  author  = {Flores, Carlos Ulisses},
  title   = {self-hosted-profile-mcp: a personal MCP server with per-application, per-section consent},
  version = {1.1.0},
  year    = {2026},
  doi     = {10.5281/zenodo.25531596},
  url     = {https://github.com/ulissesflores/self-hosted-profile-mcp}
}
```

## Cómo contribuir

Empieza por la guía de contribución ([English](CONTRIBUTING.md) · [Português (Brasil)](docs/community/CONTRIBUTING.pt-BR.md) · [Español](docs/community/CONTRIBUTING.es.md) · [Italiano](docs/community/CONTRIBUTING.it.md) · [עברית](docs/community/CONTRIBUTING.he.md)): preparación, pruebas primero, las garantías que un cambio debe
mantener y las comprobaciones que ejecuta un pull request. Las issues usan los formularios de
`.github/ISSUE_TEMPLATE/`, y los pull requests la plantilla de `.github/`. La participación sigue el Código de Conducta ([English](CODE_OF_CONDUCT.md) · [Português (Brasil)](docs/community/CODE_OF_CONDUCT.pt-BR.md) · [Español](docs/community/CODE_OF_CONDUCT.es.md) · [Italiano](docs/community/CODE_OF_CONDUCT.it.md) · [עברית](docs/community/CODE_OF_CONDUCT.he.md)). Las
vulnerabilidades se informan en privado, como explica [SECURITY.md](SECURITY.md).

## Licencia

[MIT](LICENSE) ([por qué](docs/adr/0008-mit-license.md)), excepto el código de conducta, que es el texto del
Contributor Covenant, y el informe en `docs/paper/`, ambos bajo [CC BY 4.0](LICENSES/CC-BY-4.0.txt) (consulta [NOTICE](NOTICE)).

---

**Autor:** [Ulisses Flores](https://ulissesflores.com) · [página del informe en el sitio](https://ulissesflores.com/es/research/consent-before-login)

<sub>Nota de corrección: la versión 1.1.0 del informe sustituye a la 1.0.0. La causa de la exposición es la implementación, no el protocolo, y una amenaza pasó de cubierta a parcial. Los resultados medidos de la Sección 4 no cambiaron. Qué cambió ([English](docs/report-changes-1.1.0.md) · [Português (Brasil)](docs/pt-BR/report-changes-1.1.0.md)).</sub>
