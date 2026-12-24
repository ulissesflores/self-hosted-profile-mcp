<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/banner-it-dark.svg">
  <img alt="self-hosted-profile-mcp: il tuo profilo, servito alle tue app di IA. Solo le sezioni che spunti." src="assets/brand/banner-it-light.svg" width="100%">
</picture>

**Di' a ogni IA chi sei una volta sola. Decidi, app per app e sezione per sezione, che cosa può leggere ciascuna.**

[English](README.md) · [Português (Brasil)](README.pt-BR.md) · [Español](README.es.md) · **Italiano** · [עברית](README.he.md)

[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25531596-0f766e)](https://doi.org/10.5281/zenodo.25531596)
![Licenza: MIT](https://img.shields.io/badge/licenza-MIT-0f766e)
![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-0f766e)
![test: 432](https://img.shields.io/badge/tests-432-0f766e)
![server MCP](https://img.shields.io/badge/MCP-server-0f766e)
![FastMCP 4.2.9](https://img.shields.io/badge/FastMCP-4.2.9-0f766e)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/18493/badge)](https://www.bestpractices.dev/projects/18493)

</div>

> [!IMPORTANT]
> **Che cos'è.** Un piccolo server che ospiti tu. Pubblica il tuo profilo personale (un file Markdown per
> sezione) alle app di IA tramite il [Model Context Protocol](docs/how-mcp-works.md). Accedi con un solo
> account GitHub e, quando un'app si collega, vedi una schermata con una casella per sezione, **tutte non
> spuntate**. L'app legge solo ciò che spunti. Puoi cambiarlo o tagliare l'app quando vuoi, e ogni lettura
> viene registrata senza il contenuto.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/cards-it-dark.svg">
  <img alt="0 sezioni spuntate di default; 4 strumenti, tutti filtrati dal permesso dell'app; 4 indirizzi di ritorno integrati; 432 test" src="assets/brand/cards-it-light.svg" width="100%">
</picture>

## Perché esiste: sei problemi, e il pezzo che risolve ciascuno

| Il problema | Che cosa lo risolve |
|---|---|
| Ripeti chi sei a ogni IA | Un profilo, un indirizzo; qualsiasi app MCP lo legge |
| Condividere è tutto o niente | Una schermata di consenso per app con una casella per sezione |
| Un'app di terzi vede ciò che non dovrebbe | Un permesso verificato a ogni chiamata; una sezione negata sembra inesistente |
| Non c'è modo di togliere l'accesso a un'app | Revoca dal pannello; la chiamata successiva fallisce |
| Non sai chi ha letto che cosa | Un registro degli accessi: app, sezione, ora, mai il contenuto |
| I dati sensibili finiscono fuori dalla tua macchina | Un MCP locale per loro; non entrano mai nella cartella ospitata |

Ogni riga ha una spiegazione più lunga, il codice e il test che la dimostra in
[docs/pain-points.md](docs/pain-points.md) (documentazione in inglese).

## Guardalo in azione

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/demo/consent-filter-dark.gif">
  <img alt="Registrazione del terminale: due app con permessi diversi elencano e leggono sezioni diverse; una sezione negata risponde 'unknown section'; il registro mostra solo nomi" src="assets/demo/consent-filter-light.gif" width="760">
</picture>
</p>

Due app, un profilo. L'app di note ha ricevuto due sezioni; l'agente di codice ne ha ricevute tre. Una sezione
che l'app non ha ricevuto risponde esattamente come una sezione che non esiste.

## Avvio rapido (senza server)

```bash
git clone https://github.com/ulissesflores/self-hosted-profile-mcp.git self-hosted-profile-mcp && cd self-hosted-profile-mcp
uv sync
uv run pytest -q          # 432 passed
uv run python examples/demo.py
```

La dimostrazione qui sopra è l'ultimo comando. Per usarlo davvero sul tuo dominio, segui la
[guida al self-hosting](docs/self-hosting.md): OAuth App di GitHub, file di ambiente, systemd, nginx, primo
accesso, collegamento di claude.ai, ChatGPT o Claude Code.

## Come funziona

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/login-flow-dark.svg">
  <img alt="Percorso del login tra te, l'app di IA, questo server e GitHub, in otto passi" src="docs/assets/login-flow-light.svg" width="100%">
</picture>

Se MCP è nuovo per te, parti da [Come funziona MCP](docs/how-mcp-works.md) (anche come
[pagina interattiva](docs/how-mcp-works.html)): protocollo, API, server e client, un server di otto righe che
puoi eseguire, i messaggi JSON e il login qui sopra, passo dopo passo. Il progetto è in
[docs/architecture.md](docs/architecture.md) e ogni decisione ha un registro in [docs/adr](docs/adr/README.md).

## In sintesi

| | |
|---|---|
| Strumenti | `list_sections`, `read_section`, `read_profile`, `propose_fact` (si può disattivare) |
| Login | OAuth di GitHub, limitato a **un solo account tramite id numerico** |
| Consenso | Per app e per sezione, negato di default, modificabile in seguito |
| Indirizzi di ritorno | Elenco chiuso (claude.ai, ChatGPT, loopback); il proprietario ne abilita altri nel pannello |
| Pannello | App, sezioni, revoca, indirizzi abilitati, registro degli accessi; login proprio, CSRF, CSP rigorosa |
| Dati sensibili | MCP locale via stdio, comando esterno di decifratura opzionale |
| Stack | Python 3.13, [FastMCP](https://gofastmcp.com) bloccato a 4.2.9, nessun database |
| Configurazione | Variabili d'ambiente `PROFILE_*` ([elenco](docs/self-hosting.md#4-configure-the-environment)) |

## Che cosa si afferma e che cosa no

| Affermato (e testato) | Non affermato |
|---|---|
| Solo l'account GitHub configurato ottiene un token o apre il pannello | Che un'app a cui è stata data una sezione non possa copiare ciò che ha letto |
| Un'app legge solo le sezioni spuntate per lei, a ogni chiamata | Protezione da un host compromesso o da un file di ambiente trapelato |
| Revocare o modificare un permesso vale dalla chiamata successiva | Più utenti, gruppi o ruoli: una persona, un profilo |
| Il registro degli accessi non conserva mai il contenuto | Una traccia di audit a prova di manomissione: il registro è limitato e il nome dell'app è autodichiarato |
| Gli indirizzi di ritorno fuori dall'elenco chiuso sono rifiutati finché non vengono abilitati | Che il framework su cui si appoggia non cambi: è bloccato e i suoi agganci sono vincolati dai test ([ADR 0007](docs/adr/0007-pinned-fastmcp-private-attributes.md)) |

Come si collocano i test del progetto rispetto alle undici minacce della guida di sicurezza di MCP, secondo la lettura del manutentore ([dati](data/threat-matrix.json)):

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/figures/threats-it-dark.svg">
  <img alt="Le undici minacce della guida di sicurezza di MCP rispetto a questo progetto: stato di ciascuna e numero di test citati" src="assets/figures/threats-it-light.svg" width="100%">
</picture>

## Integrità

Le versioni e le build devono poter essere verificate da chiunque: vedi [docs/verifying.md](docs/verifying.md)
per il file dei checksum, commit firmati, l'attestazione di build e il controllo di licenza REUSE. I commit e i tag
di versione del maintainer sono firmati con una chiave SSH; i commit di squash che GitHub crea quando unisce una
pull request portano la firma di GitHub. Ogni versione è archiviata su Zenodo con il DOI concetto
[10.5281/zenodo.25531596](https://doi.org/10.5281/zenodo.25531596), che porta sempre alla versione più recente.

```bash
uv run pytest -q                 # la suite, con le guardie di privacy e dei numeri
uvx --from "reuse[charset-normalizer]" reuse lint   # ogni file dichiara la licenza
```

## Struttura del repository

```text
src/profile_mcp/      il server (nucleo, permessi, ritorni, pannello, schermata di consenso, MCP locale)
tests/                432 test, inclusi quelli che bloccano gli agganci di FastMCP e gli esempi della documentazione
docs/                 problemi, come funziona MCP, architettura, self-hosting, verifica, adr/
deploy/               unit di systemd, frammenti nginx, modello del file di ambiente
examples/             un profilo di esempio generico, descrizioni, un file sensibile locale, una demo offline
assets/               banner, schede dei risultati e registrazioni della demo (generati da codice)
```

## L'articolo

Questo repository è il pacchetto di replica del Codex Hash Research Report 2026-12, *Consenso prima del login:
quando il consenso granulare mostra agli estranei l'elenco che doveva custodire. Un'ablazione su un server MCP
personale*, pubblicato in quattro edizioni,
ciascuna con il proprio DOI:

| Edizione | DOI | File |
|---|---|---|
| **Italiano** | [10.5281/zenodo.25531641](https://doi.org/10.5281/zenodo.25531641) | [PDF](docs/paper/paper-final-it.pdf) · [DOCX](docs/paper/paper-final-it.docx) |
| English | [10.5281/zenodo.25531632](https://doi.org/10.5281/zenodo.25531632) | [PDF](docs/paper/paper-final-en.pdf) · [DOCX](docs/paper/paper-final-en.docx) |
| Português (Brasil) | [10.5281/zenodo.25531636](https://doi.org/10.5281/zenodo.25531636) | [PDF](docs/paper/paper-final.pdf) · [DOCX](docs/paper/paper-final.docx) |
| Español | [10.5281/zenodo.25531638](https://doi.org/10.5281/zenodo.25531638) | [PDF](docs/paper/paper-final-es.pdf) · [DOCX](docs/paper/paper-final-es.docx) |

## Come citare

Cita il software a partire da [CITATION.cff](CITATION.cff); il pulsante "Cite this repository" di GitHub legge lo stesso file.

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

## Come contribuire

Parti dalla guida per contribuire ([English](CONTRIBUTING.md) · [Português (Brasil)](docs/community/CONTRIBUTING.pt-BR.md) · [Español](docs/community/CONTRIBUTING.es.md) · [Italiano](docs/community/CONTRIBUTING.it.md) · [עברית](docs/community/CONTRIBUTING.he.md)): preparazione, prima i test, le garanzie che una modifica deve
mantenere e i controlli che una pull request esegue. Le issue usano i moduli in `.github/ISSUE_TEMPLATE/`, e le pull request il modello in `.github/`. La
partecipazione segue il Codice di Condotta ([English](CODE_OF_CONDUCT.md) · [Português (Brasil)](docs/community/CODE_OF_CONDUCT.pt-BR.md) · [Español](docs/community/CODE_OF_CONDUCT.es.md) · [Italiano](docs/community/CODE_OF_CONDUCT.it.md) · [עברית](docs/community/CODE_OF_CONDUCT.he.md)). Le vulnerabilità si
segnalano in privato, come spiega [SECURITY.md](SECURITY.md).

## Licenza

[MIT](LICENSE) ([perché](docs/adr/0008-mit-license.md)), tranne il codice di condotta, che è il testo del Contributor
Covenant, e l'articolo in `docs/paper/`, entrambi sotto [CC BY 4.0](LICENSES/CC-BY-4.0.txt) (vedi [NOTICE](NOTICE)).

---

**Autore:** [Ulisses Flores](https://ulissesflores.com) · [pagina dell'articolo sul sito](https://ulissesflores.com/it/research/consent-before-login)

<sub>Nota di correzione: la versione 1.1.0 dell'articolo sostituisce la 1.0.0. La causa dell'esposizione è l'implementazione, non il protocollo, e una minaccia è passata da coperta a parziale. I risultati misurati della Sezione 4 non sono cambiati. Che cosa è cambiato ([English](docs/report-changes-1.1.0.md) · [Português (Brasil)](docs/pt-BR/report-changes-1.1.0.md)).</sub>
