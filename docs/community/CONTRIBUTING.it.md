<!--
SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
SPDX-License-Identifier: MIT
-->

# Contribuire

[English](../../CONTRIBUTING.md) · [Português (Brasil)](CONTRIBUTING.pt-BR.md) · [Español](CONTRIBUTING.es.md) · **Italiano** · [עברית](CONTRIBUTING.he.md)

In caso di differenze tra le versioni, fa fede il testo in inglese.

Grazie per l'interesse. È un progetto piccolo con un obiettivo preciso: il profilo di una sola persona, servito in modo sicuro alle app di IA.
Le modifiche che lo mantengono piccolo e mantengono vere le garanzie del README sono le più facili da accettare.

## Preparare l'ambiente

```bash
git clone https://github.com/ulissesflores/self-hosted-profile-mcp.git && cd self-hosted-profile-mcp
uv sync
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run interrogate .      # ogni modulo, classe e funzione ha una docstring (stile numpy)
```

Git, Python 3.13 e [uv](https://docs.astral.sh/uv/) sono gli unici requisiti. I test non richiedono rete né un account GitHub.

## Prima di aprire una pull request

1. **Prima i test.** Una modifica di comportamento arriva con un test che fallisce senza di essa. Tutto ciò che tocca il filtro, il flusso di consenso o il pannello richiede un test del caso negato, non solo di quello consentito.
2. **Mantieni le garanzie.** Negazione per impostazione predefinita, un account per id numerico, nessun contenuto nel log di accesso, una sezione negata che sembra inesistente. Se una modifica ne indebolisce una, serve un ADR in `docs/adr/` che spieghi il perché.
3. **Nessuna nuova parte in movimento senza un secondo utilizzo.** Preferisci la libreria standard e ciò che è già una dipendenza.
4. **Nessun dato personale.** Usa nomi inventati, indirizzi `example.com` e le sezioni di esempio generiche. Un test (`tests/test_privacy.py`) scansiona il repository alla ricerca di fughe di dati comuni.
5. **File generati.** Il banner, le schede dei risultati e i diagrammi sono prodotti dal codice (`assets/brand/make_brand.py`, `docs/assets/make_diagrams.py`). Modifica il generatore, eseguilo e fai il commit del risultato; i numeri nelle immagini sono verificati dai test.
6. **Docstring.** Ogni modulo, classe, metodo e funzione, test compresi, ha una docstring in stile numpy con un riepilogo di una riga all'imperativo. La CI esegue `ruff` (insieme di regole `D`) e `interrogate` al 100%.
7. **Prima la documentazione in inglese.** Le traduzioni stanno in `README.<lang>.md` e devono riportare gli stessi numeri e le stesse sezioni del README in inglese.

## Modificare FastMCP

FastMCP è fissato di proposito ([ADR 0007](../adr/0007-pinned-fastmcp-private-attributes.md)). Per aggiornarlo: cambia la versione fissata in `pyproject.toml`, esegui `uv lock`, lancia l'intera suite e leggi ogni errore prima di correggerlo; un errore può significare che un hook ha cambiato forma.

## Commit

Titolo breve all'imperativo (circa 50 caratteri) e un corpo solo quando il motivo non è ovvio. Firma i commit se puoi (vedi [docs/verifying.md](../verifying.md)).

## Sicurezza

Non aprire issue pubbliche per le vulnerabilità; vedi [SECURITY.md](../../SECURITY.md).

La partecipazione è regolata dal [Codice di Condotta](CODE_OF_CONDUCT.it.md).
