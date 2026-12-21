<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/banner-pt-BR-dark.svg">
  <img alt="self-hosted-profile-mcp: seu perfil, servido aos seus apps de IA. Só as seções que você marcar." src="assets/brand/banner-pt-BR-light.svg" width="100%">
</picture>

**Diga a cada IA quem você é uma vez só. Decida, app por app e seção por seção, o que cada um pode ler.**

[English](README.md) · **Português (Brasil)** · [Español](README.es.md) · [Italiano](README.it.md) · [עברית](README.he.md)

![Licença: MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-0f766e)
![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-0f766e)
![testes: 372](https://img.shields.io/badge/tests-372-0f766e)
![servidor MCP](https://img.shields.io/badge/MCP-server-0f766e)
![FastMCP 4.2.9](https://img.shields.io/badge/FastMCP-4.2.9-0f766e)

</div>

> [!IMPORTANT]
> **O que é.** Um servidor pequeno que você mesmo hospeda. Ele publica o seu perfil pessoal (um arquivo
> Markdown por seção) para apps de IA pelo [Model Context Protocol](docs/how-mcp-works.md). Você entra com uma
> única conta do GitHub e, quando um app se conecta, vê uma tela com uma caixa por seção, **todas
> desmarcadas**. O app lê só o que você marcar. Você muda isso ou corta o app quando quiser, e cada leitura
> fica registrada sem o conteúdo.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/cards-pt-BR-dark.svg">
  <img alt="0 seções marcadas por padrão; 4 ferramentas, todas filtradas pela concessão do app; 4 endereços de retorno embutidos; 372 testes" src="assets/brand/cards-pt-BR-light.svg" width="100%">
</picture>

## Por que existe: seis dores, e a peça que resolve cada uma

| A dor | O que resolve |
|---|---|
| Você repete quem é para cada IA | Um perfil, um endereço; qualquer app MCP lê |
| Compartilhar é tudo ou nada | Uma tela de consentimento por app, com uma caixa por seção |
| Um app de terceiro vê o que não devia | Uma concessão conferida a cada chamada; seção negada parece inexistente |
| Não há como cortar o acesso de um app | Revogar no painel; a próxima chamada falha |
| Você não sabe quem leu o quê | Um registro de acessos: app, seção, hora, nunca o conteúdo |
| Dado sensível acaba fora da sua máquina | Um MCP local para ele; nunca vai para a pasta hospedada |

Cada linha tem uma explicação mais longa, o código e o teste que a prova em
[docs/pain-points.md](docs/pain-points.md) (documentação em inglês).

## Veja funcionando

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/demo/consent-filter-dark.gif">
  <img alt="Gravação de terminal: dois apps com concessões diferentes listam e leem seções diferentes; uma seção negada responde 'unknown section'; o registro mostra só nomes" src="assets/demo/consent-filter-light.gif" width="760">
</picture>
</p>

Dois apps, um perfil. O app de notas recebeu duas seções; o agente de código recebeu três. Uma seção que o
app não recebeu responde exatamente como uma seção que não existe.

## Início rápido (sem servidor)

```bash
git clone https://github.com/YOUR-ACCOUNT/self-hosted-profile-mcp.git self-hosted-profile-mcp && cd self-hosted-profile-mcp
uv sync
uv run pytest -q          # 372 passed
uv run python examples/demo.py
```

A demonstração acima é o último comando. Para rodar de verdade no seu domínio, siga o
[guia de hospedagem](docs/self-hosting.md): OAuth App do GitHub, arquivo de ambiente, systemd, nginx, primeiro
login, conexão do claude.ai, ChatGPT ou Claude Code.

## Como funciona

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/login-flow-dark.svg">
  <img alt="Passo a passo do login entre você, o app de IA, este servidor e o GitHub, em oito etapas" src="docs/assets/login-flow-light.svg" width="100%">
</picture>

Se o MCP é novidade, comece por [Como o MCP funciona](docs/how-mcp-works.md) (também como
[página interativa](docs/how-mcp-works.html)): protocolo, API, servidor e cliente, um servidor de oito linhas
que você roda, as mensagens JSON e o login acima, passo a passo. O desenho está em
[docs/architecture.md](docs/architecture.md) e cada decisão tem um registro em [docs/adr](docs/adr/README.md).

## Em resumo

| | |
|---|---|
| Ferramentas | `list_sections`, `read_section`, `read_profile`, `propose_fact` (pode ser desligada) |
| Login | OAuth do GitHub, restrito a **uma conta pelo id numérico** |
| Consentimento | Por app e por seção, negado por padrão, alterável depois |
| Endereços de retorno | Lista fechada (claude.ai, ChatGPT, loopback); o dono libera outros no painel |
| Painel | Apps, seções, revogar, endereços liberados, registro de acessos; login próprio, CSRF, CSP estrita |
| Dado sensível | MCP local por stdio, comando externo de decifragem opcional |
| Stack | Python 3.13, [FastMCP](https://gofastmcp.com) fixado em 4.2.9, sem banco de dados |
| Configuração | Variáveis de ambiente `PROFILE_*` ([lista](docs/self-hosting.md#4-configure-the-environment)) |

## O que é e o que não é afirmado

| Afirmado (e testado) | Não afirmado |
|---|---|
| Só a conta do GitHub configurada obtém token ou abre o painel | Que um app que recebeu uma seção não possa copiar o que leu |
| Um app lê só as seções marcadas para ele, a cada chamada | Proteção contra um servidor comprometido ou um arquivo de ambiente vazado |
| Revogar ou editar uma concessão vale na próxima chamada | Vários usuários, grupos ou papéis: uma pessoa, um perfil |
| O registro de acessos nunca guarda conteúdo | Trilha de auditoria à prova de adulteração: o registro é limitado e o nome do app é autodeclarado |
| Endereços de retorno fora da lista fechada são recusados até serem liberados | Que o framework em que se apoia não mude: ele é fixado e os ganchos são travados por testes ([ADR 0007](docs/adr/0007-pinned-fastmcp-private-attributes.md)) |

## Integridade

Versões e builds devem poder ser conferidos por qualquer pessoa: veja [docs/verifying.md](docs/verifying.md)
para o arquivo de checksums, commits assinados, atestação de build e a checagem de licença REUSE. Os commits
são assinados com uma chave SSH; as tags também serão assinadas quando existir um release (ainda não há).

```bash
uv run pytest -q                 # a suíte, com as guardas de privacidade e de números
uvx --from "reuse[charset-normalizer]" reuse lint   # todo arquivo declara a licença
```

## Estrutura do repositório

```text
src/profile_mcp/      o servidor (núcleo, concessões, retornos, painel, tela de consentimento, MCP local)
tests/                372 testes, incluindo os que travam os ganchos do FastMCP e os exemplos da documentação
docs/                 dores, como o MCP funciona, arquitetura, hospedagem, verificação, adr/
deploy/               unit do systemd, trechos do nginx, modelo do arquivo de ambiente
examples/             um perfil de exemplo genérico, descrições, um arquivo sensível local, uma demo offline
assets/               banner, cartões de achados e gravações da demo (gerados por código)
```

## Contribuir, segurança, licença

[CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) (reporte vulnerabilidades em privado) ·
[MIT](LICENSE) ([por quê](docs/adr/0008-mit-license.md)).
