# O que mudou no relatório da versão 1.0.0 para a 1.1.0

[English](../report-changes-1.1.0.md) · **Português (Brasil)**

Esta lista das principais mudanças acompanha a versão 1.1.0 de *Consentimento antes do login*, relatório 2026-12. As seções são as da versão
1.1.0. Os resultados medidos da Seção 4 não mudaram. A [errata](ERRATA.md) explica as correções publicadas antes dela.

1. Causa da exposição: a implementação, e não o protocolo (Resumo; Seções 1, 2, 5, 6.2 e 7).
2. Regra: limitada à página antes do login (Seção 5.1).
3. Custo do portão: deduzido do desenho, não medido (Seções 1 e 4.3).
4. Comprometimento de servidor local: parcial, e não coberto; os totais da Tabela 2 passam de 2, 4, 2 e 3 para 1, 5, 2 e 3 (Resumo; Seção 6.1).
5. Descrição do caso: a versão 1.0.0 o chamava de quase acidente (Seções 5.1 e 7 dela); uma implantação privada tinha rodado sem o portão (Seção 1).
6. Primeira caminhada no navegador: duas etapas limpas, e não três (Seção 6.4).
7. Conferência dos números: o alcance real está dito (Declarações).
8. Fett et al. (2016): a análise formal é do padrão OAuth 2.0 (Seção 2.2).
9. Cliente da medição: na versão ablada ele guarda o cookie que o formulário do arcabouço define (Seção 3.4).
10. Um login pendente por navegador: o limite vale só para o painel (Seção 4.3).
11. Contagem zero: o efeito de palavras reais foi corrigido (Seção 6.3).
12. Aceitabilidade psicológica: a leitura segue a fonte (Seção 5.4).
13. Testes de propriedade: o projeto tem três, e não dois.
14. Registro dinâmico de clientes: o texto diz que a revisão 2026-07-28 o tornou obsoleto (Seção 1).
15. Jing et al. (2025) e Microsoft Threat Intelligence (2021): as descrições seguem as fontes (Seções 2.4 e 5.3).
16. Nissenbaum (2010): deixou de ser citado (Seção 2.4).
17. Outras frases amplas foram limitadas ou retiradas.
18. Software 1.1.0: 432 casos de teste coletados em vez de 425; a matriz por trás da Tabela 2 cita 30 testes distintos em vez de 26; e um erro, em vez de uma página sem caixas, se o pedido pendente já não existir quando o servidor o reler antes de acrescentá-las.

## Um limite da versão 1.0.0

Pelo menos quatro dos testes citados na versão 1.0.0 podiam passar com uma proteção retirada; sozinhos, portanto, não
mostravam aquilo para que o relatório os citava. Foram corrigidos no software 1.1.0. Nenhum teste
citado para o repasse de token conferia que token chega ao verificador do GitHub; agora dois conferem que o substituto
desse verificador recebe só o token do provedor guardado.
