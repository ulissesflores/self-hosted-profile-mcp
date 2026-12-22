# Errata: *Consentimento antes do login*, relatório 2026-12, versão 1.0.0

[English](../ERRATA.md) · **Português (Brasil)**

Publicada em 22/12/2026; uma segunda leva, itens 11 a 18, entrou no mesmo dia. Vale para a versão 1.0.0 do relatório nas quatro edições:
[English](https://doi.org/10.5281/zenodo.25531633), [Português (Brasil)](https://doi.org/10.5281/zenodo.25531637),
[Español](https://doi.org/10.5281/zenodo.25531639) e [Italiano](https://doi.org/10.5281/zenodo.25531642).

Uma leitura crítica feita depois da publicação, por um modelo de IA com o repositório inteiro à mão, achou frases
que estão erradas ou que dizem mais do que a evidência mostra. Cada ponto foi então conferido contra o texto, o
código no *commit* citado (`bd9cce3`) e as fontes primárias. Os arquivos publicados ficam como estão. Uma versão
corrigida, a 1.1.0, virá depois; até lá, leia a versão 1.0.0 junto com esta página. As citações são da edição em
português; as outras três afirmam o mesmo.

## O que continua valendo

O resultado medido não muda. Nos 20 perfis sintéticos, sem o portão do dono um cliente anônimo lê 153 de 153 nomes
de seção e 459 de 459 termos de descrição na página de consentimento; com o portão lê 0 e 0, e a página mascarada é
a mesma para os 20 perfis. As contagens de ameaças da Tabela 2 continuam sendo as que a matriz publicada dá; o item
6 diz até onde um dos rótulos dela merece confiança.

## Erros de fato

**1. O protocolo não causa a exposição** (Resumo; Seções 1, 2, 5, 6.2 e 7). O resumo diz que a regra do MCP exige o
consentimento antes do encaminhamento e que "a página de consentimento chega a quem ainda não entrou". Uma coisa não
decorre da outra. A regra pede o consentimento antes de encaminhar ao servidor de autorização *de terceiros*; ela
não proíbe o intermediário de autenticar o dono antes. O guia de segurança do MCP pede um registro de clientes
aprovados "per user" (por usuário), consultado antes desse encaminhamento, e a [RFC 6749, seção
3.1](https://www.rfc-editor.org/rfc/rfc6749.html#section-3.1), deixa em aberto o modo de autenticar e cita "session
cookies" como exemplo. O servidor estudado aqui mostra que as duas coisas se encaixam: com o portão, o dono entra
primeiro, por um login separado no GitHub; depois vem o consentimento, e só então o pedido do aplicativo é
encaminhado. O diagrama do guia desenha, sim, a página de consentimento antes de o usuário se autenticar no
terceiro. Mas o protocolo não exige o consentimento antes de o intermediário autenticar o dono, e nada nele pede
dados do dono nessa página.
*Leia-se:* quando a implementação desenha a escolha granular, com as seções do próprio dono, antes de autenticá-lo,
a página revela o inventário dele. Pelo mesmo motivo, a tensão não está "latente em qualquer servidor intermediário
que deixe o dono definir as unidades do consentimento" (Seção 5.1): um intermediário que autentica o dono antes não
a tem.

**2. A conta do primeiro percurso no navegador** (Seção 6.4). "Das seis etapas desse percurso, três correram limpas,
duas só passaram depois de uma mudança de configuração e uma falhou." O registro define "limpa" como o comportamento
documentado com a configuração padrão, e a etapa 5 rodou com a guarda do arcabouço desligada.
*Leia-se:* duas etapas correram limpas (1 e 2), três passaram com a configuração mudada (3, 4 e 5) e uma falhou (6).
As etapas 3 e 4 precisaram da mudança; a 5 rodou sob a que foi feita para a 4 e passou com a configuração padrão no
segundo percurso. O [registro do percurso](../browser-walk-2026-12-21.md) traz uma nota datada sobre isso; a linha
da conta original ficou como foi publicada.

**3. Como os números foram conferidos** (Declarações). "Cada número foi conferido contra o repositório por roteiro e
teste" não é verdade. Roteiros e testes conferem os números listados em `data/paper_numbers.json`. As contagens e
observações dos percursos no navegador e os números citados de outros estudos ficam fora dessa conferência. A Seção 3.5
descreve o alcance corretamente para os números listados e para os percursos.

## Afirmações além da prova

**4. A regra geral** (Resumo; Seções 1, 5.1 e 7). "O que cada principal vê depende só da concessão dele" é forte
demais, mesmo para este servidor. A página de login varia com o aplicativo solicitante, e um `POST /register`
anônimo é aceito ou recusado conforme os endereços de retorno que o dono liberou. A Seção 5.1 cita Saltzer e
Schroeder (1975) para a regra; o princípio de mediação completa deles pede que todo acesso seja conferido contra a
autoridade de quem pede, o que não é a mesma regra. E um servidor só não mostra que a regra possa "valer em qualquer
lugar" (Seção 7).
*Leia-se:* antes do login, a página não pode depender de dados do dono que o leitor não esteja autorizado a ver.

**5. O custo do portão** (Seção 1). "Medimos o portão de renderização [...] junto com o custo dele." O custo não foi
medido. Ele é deduzido do projeto, como diz a Seção 4.3.

**6. Repasse de token, "coberta"** (Seção 6.1, Tabela 2). Os testes recusam tokens assinados com outra chave, mas
nenhum isola um token bem assinado e emitido para outro destinatário: com a checagem de destinatário do FastMCP
desligada em memória, os 425 testes do *commit* citado continuam passando. A checagem existe no FastMCP fixado
(`JWTIssuer.verify_token`) e, chamada diretamente, recusou um token assim. O teste que falta virá na versão 1.1.0 do
software.

**7. Identificadores de estado, "um teste agora fixa a propriedade em que ela se apoia"** (Seção 6.1). Os dois
testes fixam os nomes dos argumentos das ferramentas e procuram algumas palavras nas descrições delas. Eles não
seguem um valor do resultado de uma ferramenta até o argumento de outra: quando mudamos uma cópia para que
`read_section` aceitasse o nome de proposta que `propose_fact` devolve, os dois continuaram passando. A
classificação, fora do escopo, se sustenta pela leitura do código. O teste que falta virá na versão 1.1.0 do
software.

**8. Nomes reais, "o que não mudaria uma contagem de zero"** (Seção 6.3). No nosso ensaio isso valeu para os nomes
de seção, que levam um prefixo numérico, e não para os termos de descrição. O instrumento conta subcadeias, e
palavras comuns como "profile" ou "sections" já estão no texto da página de login. Com palavras assim a contagem
passa de zero sem que nada tenha sido revelado.

**9. Outras frases amplas demais**

| Seção | Frase na versão 1.0.0 | O que a evidência sustenta |
|---|---|---|
| Resumo | o corpo mascarado da página "não muda entre perfis" | é o mesmo nos 20 perfis testados |
| 1 | "O consentimento granular foi feito para proteger essa lista" | ele limita o que cada aplicativo lê; neste servidor, quem oculta nas ferramentas os nomes das seções não concedidas é o [ADR 0003](../adr/0003-denied-section-looks-nonexistent.md) |
| 1 | "tudo nela pertence a quem pede" | a página também pode nomear o próprio servidor |
| 2.4 | "o inventário que a minimização devia proteger" | interpretação do autor; a regra de minimização citada ali não diz isso |
| 4.1 | "Um visitante anônimo não consegue saber os nomes, as descrições nem quantas seções existem" | não por esta página; outras rotas não foram examinadas quanto a isso |
| 4.2 | "a concessão indevida, que nenhum dos dois permite" | nos dois *builds*, uma aprovação enviada sem login do dono é recusada com HTTP 403; nada além disso foi medido |
| 5.1 | escopos comuns são "iguais para todo usuário" e os por seção, "diferentes para cada dono" | afirmações gerais sem fonte; só as seções deste servidor foram estudadas |
| 5.2 | o formulário do arcabouço, "cujas proteções o projeto herda e testa" | os testes cobrem a recusa de formulário forjado, os cabeçalhos contra enquadramento e o *cookie* do próprio projeto; no *cookie* que liga o retorno do arcabouço ao navegador, o projeto confia no FastMCP |

## Uma omissão

**10. O registro dinâmico de clientes está obsoleto** (Seção 1). O relatório chama o padrão de "uma implantação
comum" e não diz que a revisão 2026-07-28 do MCP torna obsoleto o registro dinâmico de clientes, mantido por
compatibilidade. O guia acrescenta que o ataque ainda vale para os intermediários que o aceitam.

## Segunda leva, de 22/12/2026

Os itens 11 a 14 vêm da conferência das fontes citadas, uma a uma. Os itens 15 a 18 vêm de mais duas leituras críticas de
um modelo de IA com o repositório à mão, feitas sobre o rascunho da versão 1.1.0; só entram os pontos que também valem
para a versão 1.0.0, cada um conferido contra o texto e o código. O resultado medido não muda.

### Como o relatório descreve outros trabalhos

Depois da primeira leva, abrimos os trabalhos que o relatório cita e comparamos cada frase sobre eles com a fonte, uma a
uma. As quatro edições citam as mesmas 33 referências; 32 são trabalhos de terceiros. Uma não pôde ser aberta (item 14).
O item 11 é um erro de fato sobre outros autores; os itens 12 e 13 são descrições imprecisas.

**11. Fett et al. (2016)** (Seção 2.2). O relatório cita este artigo, junto com Sun e Beznosov (2012), sobre "como as
implementações de OAuth falham na prática". Está errado. Fett, Küsters e Schmitz fazem uma análise formal do próprio
padrão OAuth 2.0 e a contrapõem a trabalhos anteriores, que procuravam erros em implementações específicas
([arXiv:1601.01229](https://arxiv.org/abs/1601.01229), páginas 1 e 5 do PDF).
*Leia-se:* uma linha de trabalho analisa formalmente o padrão (Fett et al., 2016) e outra examina sistemas de login em
uso (Sun & Beznosov, 2012).

**12. Duas descrições que não correspondem à fonte**

| Seção | Frase na versão 1.0.0 | O que a fonte diz | Leia-se |
|---|---|---|---|
| 5.4 | Saltzer e Schroeder (1975) sobre a aceitabilidade psicológica: "proteção que o usuário acha penosa acaba contornada" | a interface deve ser fácil de usar, "so that users routinely and automatically apply the protection mechanisms correctly" (para que as pessoas apliquem a proteção de forma rotineira, automática e correta); ali não se fala em contornar (Seção I.A.3, princípio h) | a interface deve ser fácil de usar, para que as pessoas apliquem a proteção de forma rotineira e correta |
| 2.4 | Jing et al. (2025): "extensão de protocolo que confere os fluxos das chamadas de ferramenta de um agente contra normas de contexto" | uma versão mais segura do MCP, que acrescenta ferramentas de rastreamento e um modelo de guarda e descreve cada caso como uma trajetória de fluxos de informação ([arXiv:2505.14590](https://arxiv.org/abs/2505.14590), páginas 2 e 3 do PDF) | uma variante proposta do protocolo, que descreve as interações de um agente como fluxos de informação |

**13. Microsoft Threat Intelligence (2021)** (Seção 5.3). O relatório escreve que o *phishing* de consentimento não
depende de qual vem primeiro, o consentimento ou o login, e cita este texto. O texto descreve o ataque, mas não diz nada sobre essa
sequência. *Leia-se:* isso é uma forma de *phishing* de consentimento, ataque conhecido de outras implantações de OAuth;
que ele não dependa da sequência é raciocínio nosso.

**14. Nissenbaum (2010), não aberto** (Seção 2.4). O relatório cita este livro junto com Nissenbaum (2004) numa única
frase: um fluxo de informação é adequado quando segue as normas do contexto, e as normas mudam com o destinatário e com
o tipo de informação. Conferimos a frase no artigo de 2004, que a sustenta. Não conseguimos abrir o livro e, por isso,
não o confirmamos como fonte. Nenhuma frase do relatório se apoia só no livro.

### Erros de fato sobre os nossos testes e o nosso código

**15. O cliente da medição, "sem *cookies*"** (Seção 3.4). O cliente começa sem *cookies* e nunca está com o login do dono, mas
guarda os que recebe. No *build* sem o portão, o formulário do arcabouço grava um, e o cliente o devolve junto com a
aprovação. Repetimos a medição apagando os *cookies* antes de cada pedido de consentimento: todos os números de
`data/surface.json` saíram iguais.
*Leia-se:* um cliente de teste anônimo, que começa sem *cookies* e nunca está com o login do dono.

**16. "Só um login pode estar em curso por navegador"** (Seção 4.3). Isso vale para o login do dono no painel, que guarda
o estado num único *cookie*: um segundo, iniciado antes de o primeiro voltar, faz o primeiro falhar com HTTP 400. Não
vale para a segunda volta no GitHub, depois da aprovação, em que o arcabouço usa um *cookie* por transação. Na nossa
conferência, duas aprovações do mesmo navegador seguiram para o GitHub, cada uma com o seu *cookie*.
*Leia-se:* só um login do dono no painel pode estar pendente por navegador.

**17. Os testes antes citados para identificadores de estado** (Seção 6.1). O relatório diz que eles tratavam do
consentimento pendente do fluxo OAuth. Três dos quatro tratavam. O quarto,
`test_orphan_binding_does_not_revive_after_reconsent`, confere que um token continua recusado depois que a concessão dele
é revogada e outra é criada. Nenhum dos quatro segue um identificador entre ferramentas, de modo que a razão dada para a
mudança de classificação se mantém.

### Mais afirmações além da prova

**18. Outras frases amplas demais**

| Seção | Frase na versão 1.0.0 | O que a evidência sustenta |
|---|---|---|
| 2.3 | um servidor que responde "acesso negado" para uma seção não concedida "revela que a seção existe" | só se ele responder de outro modo para uma seção que não existe |
| 3.2 | se a página do arcabouço perder a marca, o dono recebe um erro, "nunca uma página sem as caixas" | testado para um pedido pendente ainda guardado; se ele expirar enquanto a página é montada, o código devolve a página do arcabouço como está |
| 4.3 | "no primeiro uso, ou com um OAuth App separado para o painel, o GitHub pergunta" | uma expectativa, não uma medida; se o GitHub pergunta depende dele e das autorizações anteriores |
| 5.2 | escolher as seções dentro do retorno do arcabouço obriga a segurar um código de autorização que ele já tornou válido | verdade se esse retorno for reaproveitado sem mudança; outra implementação poderia mostrar a escolha antes de emitir o código |
| 5.4 | consentimento por aplicativo sem seções "dá a cada aplicativo o perfil inteiro" | verdade para o consentimento de tudo ou nada, a alternativa de que se falava ali; subconjuntos fixos também são possíveis |
| 6.1, Tabela 2 | cada chamada é atendida só para a concessão vigente, "lida de novo a cada chamada, por teste" | um teste confere que a concessão é relida quando um token é carregado, e outros conferem o filtro nas ferramentas; nenhum teste citado cobre os dois juntos |
| 6.4 | "A causa foi então provada no Chrome" | vista no Chrome no formulário de consentimento e na saída do painel; para a revogação, é deduzida do código e da página de resposta, e os testes automáticos a apoiam |

### O que a versão 1.1.0 do software muda

Os dois testes que os itens 6 e 7 anunciam estão em `tests/test_token_audience.py` e `tests/test_no_state_handles.py`.
Item 18, Seção 3.2: se o pedido expira enquanto a página é montada, o servidor agora responde com um erro, e não com
aquela página. Aprovar a página não concedia nada, porque uma aprovação sem seção marcada é recusada. Item 18, Tabela 2:
`tests/test_grant_per_call.py` segue um token numa ferramenta enquanto a concessão dele é reduzida e depois revogada.

## Fontes

- Model Context Protocol, revisão 2026-07-28: [considerações de segurança](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations),
  [guia de segurança](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices) e
  [autorização](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization).
- Código no *commit* citado: `src/profile_mcp/server.py` (`_owner_login_page`, `_show_consent_page`, `register_client`),
  `tests/test_consent.py`, `tests/test_provider.py`, `tests/test_redirect_flow.py`, `tests/test_no_state_handles.py`,
  `scripts/measure_surface.py`, `data/threat-matrix.json`.
