# Sistema de Controle Financeiro Pessoal

Projeto individual da disciplina, desenvolvido em paralelo ao E-Commerce do curso, do Módulo 1 ao Módulo 6. O sistema registra lançamentos em uma conta, importa extratos de arquivos, gera relatórios, guarda os dados em SQLite e reage aos lançamentos por eventos.

## Como rodar

```bash
python -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Testes:

```bash
pytest -v
```

Programa:

```bash
python main.py                              # roda os dois cenários, com dados fixos
python main.py --cenario mes                # só o cenário de um mês de lançamentos
python main.py --cenario falha              # só o cenário em que uma reação falha
python main.py menu                         # menu de terminal (dados em memória)
python main.py menu --banco financeiro.db   # menu guardando os dados em um arquivo SQLite
python main.py --armazenamento memoria      # troca o SQLite por repositórios em memória
python main.py --help
```

Para ver os dados sobreviverem ao reinício, rode `python main.py menu --banco financeiro.db`, registre um lançamento (opção 3) e saia (opção 0). Rode o mesmo comando de novo: o lançamento aparece na opção 2 e o saldo (opção 1) continua refletindo-o.

## Estrutura

```
financeiro/
├── dominio/          o que o negócio é: entidades, regras, estratégias, eventos e o contrato do repositório
├── aplicacao/        o que o sistema faz: casos de uso, manipuladores de eventos e as portas que ele exige
├── infraestrutura/   como o sistema fala com o mundo externo: SQLite, memória, arquivos, relatórios, barramento
├── entrada/          quem chama o sistema: cenários com dados fixos e o menu de terminal
└── composicao.py     raiz de composição: o único lugar que conhece todas as camadas
main.py               ponto de partida do programa
```

Regra de dependência (verificada em `tests/test_arquitetura.py`): o domínio não importa ninguém; a aplicação importa só o domínio; a infraestrutura importa domínio e aplicação; a entrada importa domínio, aplicação e a raiz de composição, nunca a infraestrutura; ninguém importa a entrada.

## Classes principais

- `Conta` — nome, saldo inicial e lista de lançamentos; o `saldo` é calculado
- `Categoria` — nome
- `Lancamento` — identidade, descrição, valor, data, categoria
- `Fechamento` — consolida os lançamentos de um período
- `Conciliacao` — verifica se débitos e créditos batem
- `Extrato` — resume os fechamentos de um período
- `Aplicacao` — investimento que usa uma estratégia de rendimento
- `LancamentoRegistrado` — evento: fato de que um lançamento foi registrado

Um `Lancamento` usa o valor com sinal para indicar sua natureza: valor positivo é um crédito (entrada), valor negativo é um débito (saída). É a forma mais simples de diferenciar os dois sem criar um atributo `tipo` a mais.

## Decisões da entrega 1 (domínio)

**No `Fechamento`, os lançamentos originais foram copiados ou referenciados?**

Os objetos `Lancamento` são referenciados (não são clonados), mas a lista é copiada na criação do `Fechamento` e também sempre que `lancamentos` é acessado. Isso é a mesma solução usada em `Pedido.itens` no E-Commerce: guardar uma cópia da lista impede que alguém adicione ou remova lançamentos de um fechamento já feito mexendo na lista original por fora, mas não faz sentido duplicar os `Lancamento` em si, já que um fechamento só resume lançamentos que continuam existindo no sistema.

**`Conciliacao` virou uma classe própria ou um método de `Fechamento`?**

Classe própria. Um `Fechamento` resume lançamentos de uma única lista; a `Conciliacao` compara dois conjuntos diferentes (débitos e créditos) para checar se batem. São responsabilidades diferentes, assim como `Pagamento` no E-Commerce não é um método de `Pedido`, e sim uma classe separada que o `Pedido` usa.

**O que acontece quando não há lançamentos no período, ou quando a conciliação não bate?**

- Um `Fechamento` sem lançamentos não é erro: retorna totais zerados. Um período sem movimentação é uma informação válida, não uma falha (diferente do `Carrinho.finalizar()` do E-Commerce, que lança erro porque um pedido vazio não faz sentido finalizar).
- Uma `Conciliacao` que não bate pode ser consultada sem erro pelo método `esta_conciliada()`, que devolve `True` ou `False`. Já o método `verificar()` lança `ValueError` com o valor dos dois lados quando os totais não conferem, para quem precisa que a conciliação seja obrigatória.

**Extrato e conciliação pendente.** `Extrato` recebe um período, uma lista de `Fechamento` e, opcionalmente, uma lista de `Conciliacao`. Ele soma os totais de todos os fechamentos do período (`total_lancamentos`, `total_creditos`, `total_debitos`, `saldo_final`) e usa `possui_conciliacao_pendente()` para checar se alguma das conciliações informadas não bateu.

## Ajustes após o feedback do professor

O feedback foi que nada era consumido: as classes não estavam ligadas, e mudar algo não tinha efeito em lugar nenhum. O que mudou:

- A `Conta` guarda a lista de lançamentos e calcula o `saldo` (saldo inicial somado aos lançamentos), em vez de guardar um número solto. O `saldo` é somente leitura. É a mesma ideia do `Carrinho.calcular_total`: o total não é guardado, é calculado, então não fica desatualizado.
- `depositar` e `sacar` passaram a registrar lançamentos, então o saldo nunca fica fora de sincronia. A regra de saldo insuficiente passou para `registrar_lancamento`.
- O `Lancamento` recusa valor zero.
- A `Conciliacao` tinha um bug: a convenção do projeto diz que débito é negativo, mas o código somava os débitos sem inverter o sinal, e os testes passavam porque usavam débito positivo. Agora `total_debitos` inverte o sinal e os testes usam a convenção correta.
- O sistema passou a ter um fluxo que liga tudo (importar extrato, registrar na conta, guardar, gerar relatório) e um `main.py` que o executa.

## Decisões da entrega 2 (estratégias)

`EstrategiaRendimento` (poupança e CDB pré-fixado), `EstrategiaJuros` (simples e compostos) e `EstrategiaCorrecao` (IPCA e Selic) seguem o padrão Strategy. A `Aplicacao` usa a estratégia de rendimento.

**Rendimento, juros e correção monetária são interfaces separadas ou a mesma reaproveitada? Por quê?**

Separadas. Cada uma responde uma pergunta diferente e recebe entradas diferentes: o rendimento recebe só o valor aplicado, os juros recebem capital, taxa e meses, e a correção recebe o valor e os meses. Juntar tudo em uma interface obrigaria parâmetros que algumas implementações não usam. Reaproveitar uma interface só faz sentido quando o comportamento é realmente o mesmo, como o Cupom reaproveitando a estratégia de desconto. Um limite que eu reconheço: `CorrecaoIpca` ignora o parâmetro `meses`, porque usa o percentual acumulado, o que mostra que essa interface é um pouco forçada para o IPCA.

**Onde a estratégia escolhida é guardada?**

A `Aplicacao` guarda a estratégia de rendimento como atributo, porque a regra de um investimento é combinada na contratação e não muda depois, como o Cupom guardado no Pedido. Juros e correção não têm uma entidade que as guarde: quem chama passa os valores e a estratégia é usada direto.

**Que novo tipo de regra eu conseguiria adicionar hoje sem editar nenhuma classe existente?**

Um novo investimento (por exemplo uma LCI) é uma nova classe que implementa `EstrategiaRendimento`. Do mesmo jeito, um novo tipo de juros ou de correção é uma nova classe. Nenhuma classe existente muda (Open/Closed).

## Decisões da entrega 3 (criação de objetos e injeção de dependências)

Os leitores (`LeitorCsv`, `LeitorJson`), os importadores por banco (`ImportadorBancoAlfa`, `ImportadorBancoBeta`) e os exportadores de relatório (`ExportadorCsv`, `ExportadorHtml`) são criados por factories. O banco Beta informa as saídas como valores positivos (como uma fatura de cartão), então o `ImportadorBancoBeta` inverte o sinal para seguir a convenção do projeto.

**Em cada caso (leitor, importador, exportador), Simple Factory ou Factory Method? O que fez escolher?**

Leitor: Simple Factory (`CriadorLeitor`), porque a escolha depende de um dado simples, a extensão do arquivo. Importador: Simple Factory (`CriadorImportador`), porque a escolha depende de um dado, o banco de origem (enum `Banco`). Exportador: Factory Method, porque `ExportadorRelatorio.exportar` descreve o fluxo comum do relatório e cada subclasse decide qual documento criar em `criar_documento`, já que cada formato monta o documento de um jeito diferente.

**Nos serviços, o que é injetado e o que ainda é criado internamente?**

O caso de uso `ImportarExtrato` recebe a fábrica de importadores e o `RegistrarLancamento` pelo construtor. O `RegistrarLancamento` recebe o repositório e o barramento. O `CriadorImportador` e os importadores recebem o `CriadorLeitor`. O `GerarRelatorioMensal` recebe o repositório e o exportador. Ainda são criados internamente o `Fechamento` e o `Extrato` dentro do `GerarRelatorioMensal`, porque são objetos do domínio feitos para aquela operação e não precisam ser trocados, e os documentos, criados pelo próprio exportador.

**Onde está a raiz de composição? Que colaborador seria substituível hoje sem editar nenhum serviço?**

Em `financeiro/composicao.py`, na função `montar_sistema`, único lugar que cria as peças reais. Dá para trocar o repositório (memória ou SQLite) e o exportador (CSV ou HTML) só mudando parâmetros. Os testes de `tests/aplicacao/test_importar_extrato.py` substituem a fábrica de importadores por um dublê, e os de `test_gerar_relatorio_mensal.py` substituem o exportador por um espião, sem editar nenhum caso de uso.

## Decisões da entrega 4 (persistência e camadas)

**Que consultas o repositório oferece além de obter e listar? Por que fazem parte do contrato?**

`listar_por_categoria(nome)`. É uma pergunta que o negócio faz ("quanto gastei em alimentação?") e está na linguagem do domínio, não na do banco. Está no contrato para que cada implementação a resolva do seu jeito (um filtro em memória, um `WHERE` no SQLite), e para quem usa o repositório nunca precisar listar tudo e filtrar por conta própria.

**O que ficou de fora da persistência e por quê?**

Só o `Lancamento` é guardado. Ficam em memória: a `Conta` (é reconstruída ao abrir o sistema, com o saldo inicial fixo mais os lançamentos guardados, pelo caso de uso `CarregarConta`), a `Categoria` (guardada só como o nome, dentro do lançamento), o `Fechamento`, o `Extrato`, a `Aplicacao`, a trilha de auditoria e os eventos. Persistir só o lançamento já demonstra o repositório, o mapeamento e a persistência entre execuções sem multiplicar tabelas e mapeadores. O saldo inicial é uma constante do menu, e uma conta persistida de verdade guardaria isso também.

Para ficar completo, seria preciso persistir também a `Conta` (nome e saldo inicial), a `Categoria` como tabela própria (hoje é só um texto dentro do lançamento), o `Fechamento` e o `Extrato` se forem consultados depois, a `Aplicacao` com a sua estratégia (o que exige mapear a hierarquia de estratégias), a auditoria e os eventos. Com uma tabela, escrever o SQL à mão é viável. Um ORM passaria a compensar quando o número de classes e de consultas crescesse, ou quando mudar o esquema virasse rotina, e entraria como mais um adaptador do mesmo contrato de repositório, dentro de `infraestrutura/`.

**Algum teste passou em memória e falhou no SQLite? O que isso revelou?**

Nenhum teste do contrato falhou no SQLite. O que o SQLite revelou foi uma diferença de comportamento, fixada em `tests/infraestrutura/test_persistencia_sqlite.py`: em memória, `obter` devolve o mesmo objeto que foi guardado, então esquecer de chamar `atualizar` passa despercebido; no SQLite, cada leitura devolve um objeto novo, e uma mudança sem `atualizar` se perde. Por isso `atualizar` faz parte do contrato.

**Quantas violações de dependência o teste de arquitetura encontrou na primeira vez?**

Nenhuma no código: os contratos que a aplicação usa (`Importador`, `FabricaImportador`, `ExportadorExtrato`, `BarramentoEventos`, `RegistroAuditoria`) já foram criados dentro de `aplicacao/`, e é a infraestrutura que depende deles; o contrato do repositório mora no domínio. A única falha da primeira rodada foi do próprio teste, que não aceitava a infraestrutura importar a si mesma, e eu corrigi o teste.

**Se amanhã eu trocasse o SQLite por um ORM, quais arquivos mudariam? Quais não?**

Mudariam: `infraestrutura/repositorio_lancamento_sqlite.py` (viraria um repositório com ORM), `infraestrutura/esquema_sqlite.py`, `composicao.py` (um novo `elif` de armazenamento) e `requirements.txt`. Não mudariam: nada em `dominio/`, nada em `aplicacao/`, nada em `entrada/` e `main.py`. Os testes de contrato só ganhariam mais um valor na fixture `repositorio`.

## Decisões da entrega final (eventos, interface, falhas)

**Que fatos o sistema anuncia? Por que esses e não outros? Os eventos carregam objetos ou identificadores?**

Anuncia `LancamentoRegistrado`, um `@dataclass(frozen=True)` no domínio, com nome no passado. É o fato que interessa a mais de uma parte: a auditoria e o alerta de gasto alto reagem a ele, e uma reação nova (como uma meta) entraria sem abrir o caso de uso. Não criei eventos para o que só uma parte usa. O evento carrega o objeto `Lancamento`, que já tem identidade e já foi guardado quando o evento é publicado. Os manipuladores precisam da descrição e do valor, e carregar o objeto evita que cada um busque no repositório. Se os manipuladores passassem a rodar em outro processo, valeria carregar só o identificador.

**Se uma reação a um evento falha, o que acontece? Propaga ou isola? Como a falha é vista?**

Isola e registra. O lançamento já está guardado quando o evento é publicado, então é um fato consumado e a falha de uma reação não pode desfazê-lo nem impedir as outras. O `BarramentoEmMemoria` aceita uma função `ao_falhar`; sem ela, o erro sobe (comportamento padrão), e a raiz de composição escolhe isolar. A falha vira uma linha `FALHA: ...` na trilha de auditoria e uma mensagem no log do Python. Isso é demonstrado por `python main.py --cenario falha` e testado em `tests/test_composicao.py`. O limite é que ninguém é avisado ativamente: a linha só ajuda se alguém a ler.

**O que no sistema precisa ser atômico? Está dentro de uma única operação?**

Registrar o lançamento na conta e guardá-lo no repositório deveriam acontecer juntos, e ficam no mesmo caso de uso (`RegistrarLancamento`), mas não em uma única transação: a conta é um objeto em memória e o repositório tem a própria transação. Se guardar falhar depois de a conta ter registrado, a conta em memória fica diferente do banco até ser reconstruída com `CarregarConta`. O `ImportarExtrato` também não é atômico: se um lançamento do meio falhar (por saldo insuficiente, por exemplo), os anteriores já foram registrados e guardados. Para ficar atômico, seria preciso uma transação envolvendo o conjunto. Os eventos ficam de fora desse conjunto de propósito: auditoria e alerta são reações, vêm depois do fato.

**Qual interface foi escolhida e por quê? O que mudaria nas camadas internas se trocasse?**

Um menu de terminal e dois cenários com dados fixos, todos pelo `main.py`. É a opção mais simples de demonstrar e de testar, só com a biblioteca padrão, e o menu recebe `entrada` e `saida` por parâmetro, então os testes usam sessões roteirizadas. A interface fica em `entrada/`, só chama casos de uso e traduz as exceções (`ValueError`, arquivo inexistente, coluna ausente) em mensagens. Se trocasse por uma API REST, nada em `dominio/`, `aplicacao/` ou `infraestrutura/` mudaria: só `entrada/` e o `main.py`. A API teria de resolver o que o terminal resolve sozinho (quem é o usuário, como serializar a resposta, exceção em status HTTP, uma conexão por requisição).

**Se o sistema passasse a usar mensageria de verdade (uma fila externa), quais arquivos mudariam? Quais não?**

Mudaria a infraestrutura: um novo adaptador da porta `BarramentoEventos` no lugar de `infraestrutura/barramento_em_memoria.py`, e uma linha em `composicao.py`. Não mudariam o domínio, os casos de uso, a porta e a entrada. Os manipuladores precisariam virar idempotentes, porque uma fila pode entregar o mesmo evento duas vezes; hoje a auditoria registraria duas linhas.

**O que eu mudaria se começasse de novo?**

Ligaria a `Conta` aos lançamentos desde a primeira entrega: o feedback do professor apontou justamente isso, e eu só percebi o bug da conciliação ao ligar as peças. Usaria `date` para a data do lançamento e `Decimal` (ou centavos inteiros) para dinheiro, em vez de texto e `float`. Persistiria também a conta e o saldo inicial, em vez de reconstruí-la com uma constante. E modelaria as metas de gasto de verdade, em vez do limite fixo do alerta.

## Limitações conhecidas

- O dinheiro usa `float` e a data é um texto, sem validação. Um sistema real usaria `Decimal` e `date`.
- Só o lançamento é persistido. A conta é reconstruída com um saldo inicial fixo mais os lançamentos guardados.
- As estratégias (rendimento, juros e correção) e a `Aplicacao` existem e são testadas, mas o menu não as usa. A `Conciliacao` também não faz parte do fluxo do menu.
- O relatório mensal soma todos os lançamentos guardados: o período é só um rótulo do extrato.
- O alerta de gasto alto usa um limite fixo, e não uma meta modelada.
- A importação de extrato não é atômica, e a falha de uma reação fica só registrada, sem avisar ninguém.
- `CorrecaoIpca` ignora o parâmetro `meses`, o que mostra que a interface de correção é um pouco forçada para o IPCA.

## Padrões usados, e para qual problema

| Padrão | Onde | Dor antes dele |
| --- | --- | --- |
| Strategy | `estrategia_rendimento`, `estrategia_juros`, `estrategia_correcao` | Um `if/elif` por tipo de investimento, juros ou correção, crescendo a cada regra nova |
| Simple Factory | `CriadorLeitor`, `CriadorImportador` | A decisão de qual leitor e qual importador criar espalhada em quem os usa |
| Factory Method / Template Method | `ExportadorRelatorio` | Cada formato monta o documento de um jeito, com o mesmo fluxo de relatório |
| Injeção de dependências e raiz de composição | `composicao.py` | Classes que criavam as próprias dependências e eram impossíveis de testar com dublês |
| Repository e Data Mapper | `RepositorioLancamento` e suas implementações | Lançamentos presos à memória, e o domínio sem saber onde os dados ficam |
| Ports and Adapters / inversão de dependências | contratos em `aplicacao/` e `dominio/` | A aplicação e o domínio dependendo de detalhes técnicos |
| Publish/Subscribe e eventos de domínio | `BarramentoEventos`, `LancamentoRegistrado` | Um caso de uso que precisaria conhecer cada reação a um lançamento |
| Decorator (bônus) | `aplicacao/decoradores.py` | Log e tempo da importação sem editar o caso de uso |

## Padrões considerados e recusados

- **State:** `Conta` e `Lancamento` não têm um ciclo de vida com comportamento diferente por estado. Não há dor.
- **Composite:** as categorias são planas, não existem subcategorias. Se houver (Alimentação com Restaurantes e Mercado), ele passa a fazer sentido.
- **Adapter:** meus leitores já seguem um contrato próprio. Um formato externo com interface imposta (um OFX, uma API de banco) pediria um Adapter, mas hoje não existe.
- **Chain of Responsibility:** não há uma sequência de critérios que cresce. Uma regra de categorização automática seria o caso.
- **Builder:** em Python, argumentos nomeados resolvem, e meus testes montam poucos objetos.
- **Command com handler:** sem fila, histórico nem desfazer, seria só mais uma classe por operação.
- **Singleton:** é um alerta no curso; a raiz de composição entrega o que ele prometia.

## Padrão do bônus: Decorator

**A dor.** Eu queria registrar no log o início, o fim, as falhas e o tempo do `ImportarExtrato`, e poder fazer o mesmo com outros casos de uso depois. Um evento não serve: ele só enxerga o que acontece depois de um fato, não o início, a falha nem a duração. Colocar o log dentro do caso de uso misturaria uma preocupação técnica na regra do sistema e seria repetido em cada caso de uso.

**Como ficou.** `ComLog` e `ComTempo` (em `aplicacao/decoradores.py`) têm o mesmo método `executar(*args, **kwargs)` do caso de uso que embrulham, fazem algo antes e depois e delegam. Elas se empilham, e a raiz de composição monta `ComTempo(ComLog(ImportarExtrato(...)))`. O `ImportarExtrato` não mudou, e a entrada continua chamando `sistema.importar_extrato.executar(...)` sem saber que existem capas. O relógio e a função de registro são injetados.

**Testes.** `tests/aplicacao/test_decoradores.py` testa início e fim, falha (o erro sobe e é registrado), o tempo com um relógio falso, o empilhamento, e `tests/test_composicao.py` confere que a importação real passa pelas capas.

**O custo.** Duas classes a mais e uma camada de indireção na montagem. Os decoradores usam `*args, **kwargs`, então perdem a assinatura do caso de uso. Quem lê o erro vê uma pilha mais funda. E um decorador mal escrito poderia engolir exceções ou não devolver o resultado, por isso os testes cobrem os dois pontos.

**Por que ele e não outro.** Considerei a Chain of Responsibility, mas não há uma sequência de critérios para encadear. O Command com handler também não resolveria, porque o problema é o que acontece em volta da execução, não tratar a intenção como dado.

**Fontes de referência indicadas no curso:** o livro Design Patterns (Gamma, Helm, Johnson e Vlissides), o site Refactoring.Guru e a documentação do Python sobre decoradores.

## Repositório

https://github.com/gxjosue7/projetofinanceiro-poo2/tree/entrega-2-e-3
