<!--
SPDX-FileCopyrightText: 2026 self-hosted-profile-mcp contributors
SPDX-License-Identifier: MIT
-->

# Contribuindo

[English](../../CONTRIBUTING.md) · **Português (Brasil)** · [Español](CONTRIBUTING.es.md) · [Italiano](CONTRIBUTING.it.md) · [עברית](CONTRIBUTING.he.md)

Se houver qualquer diferença entre as versões, o texto em inglês é a referência.

Obrigado pelo interesse. Este é um projeto pequeno, com um objetivo estreito: o perfil de uma única pessoa, servido com segurança a aplicativos de IA.
Mudanças que mantêm o projeto pequeno e mantêm verdadeiras as garantias do README são as mais fáceis de aceitar.

## Preparar o ambiente

```bash
git clone https://github.com/ulissesflores/self-hosted-profile-mcp.git && cd self-hosted-profile-mcp
uv sync
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run interrogate .      # todo módulo, classe e função tem docstring (estilo numpy)
```

Git, Python 3.13 e o [uv](https://docs.astral.sh/uv/) são os únicos requisitos. Os testes não precisam de rede nem de conta no GitHub.

## Antes de abrir um pull request

1. **Testes primeiro.** Uma mudança de comportamento vem com um teste que falha sem ela. Qualquer coisa que toque o filtro, o fluxo de consentimento ou o painel precisa de um teste do caso negado, não só do permitido.
2. **Preserve as garantias.** Negar por padrão, uma conta por id numérico, nenhum conteúdo no log de acesso, uma seção negada parecendo uma seção inexistente. Se uma mudança enfraquece alguma delas, precisa de um ADR em `docs/adr/` explicando o porquê.
3. **Nenhuma peça móvel nova sem um segundo uso.** Prefira a biblioteca padrão e o que já é dependência.
4. **Nenhum dado pessoal.** Use nomes inventados, endereços `example.com` e as seções de exemplo genéricas. Um teste (`tests/test_privacy.py`) varre o repositório atrás de vazamentos comuns.
5. **Arquivos gerados.** O banner, os cartões de achados e os diagramas são produzidos por código (`assets/brand/make_brand.py`, `docs/assets/make_diagrams.py`). Edite o gerador, execute-o e faça o commit do resultado; os números nas imagens são conferidos por testes.
6. **Docstrings.** Todo módulo, classe, método e função, inclusive os dos testes, tem uma docstring no estilo numpy com um resumo de uma linha no imperativo. O CI executa `ruff` (conjunto de regras `D`) e `interrogate` com 100%.
7. **Documentação primeiro em inglês.** As traduções ficam em `README.<lang>.md` e devem trazer os mesmos números e as mesmas seções do README em inglês.

## Alterar o FastMCP

O FastMCP está fixado de propósito ([ADR 0007](../adr/0007-pinned-fastmcp-private-attributes.md)). Para atualizá-lo: altere a versão fixada em `pyproject.toml`, execute `uv lock`, rode a suíte inteira e leia cada falha antes de corrigi-la; uma falha pode significar que um hook mudou de formato.

## Commits

Título curto no imperativo (cerca de 50 caracteres) e um corpo só quando o motivo não for óbvio. Assine seus commits se puder (veja [docs/verifying.md](../verifying.md)).

## Segurança

Não abra issues públicas para vulnerabilidades; veja [SECURITY.md](../../SECURITY.md).

A participação é regida pelo [Código de Conduta](CODE_OF_CONDUCT.pt-BR.md).
