# Controle de Reversas: do Excel ao Power BI

Projeto de portfólio em análise de dados. Um controle de logística reversa, construído primeiro em Excel e refeito em seguida com SQL, Python, Power BI e uma página web. **Todos os dados são sintéticos.**

> **Status:** capítulos 1 (Excel), 2 (SQL), 3 (Python) e 4 (Power BI) concluídos. O capítulo 5 está em andamento.


## O problema

Um cliente envia todo dia um relatório com as ordens de coleta (OMs) de equipamentos (POS) que estão em unidades espalhadas pelo país. O equipamento é coletado, volta para São Paulo e é entregue na base. O relatório repete cada OM até ela ser coletada e informada, então acompanhar à mão significa:

- descobrir quais OMs são novas e quais já estavam cadastradas;
- calcular o prazo de coleta e a previsão de entrega de cada uma, em dias úteis e com feriados;
- saber se a coleta, o embarque e a entrega saíram no prazo, e em qual polo estão os atrasos;
- encontrar datas digitadas errado, cidades fora da base e quantidades vazias antes que virem número errado no relatório.

## A solução em Excel (capítulo 1)

```
Relatório do cliente  →  ENTRADA  →  CONTROLE  →  PAINEL · SIMULADOR · QUALIDADE
```

| Aba | O que faz |
|---|---|
| ENTRADA | Power Query: limpa o relatório, separa UF e cidade, marca cada OM como NOVA ou JÁ CADASTRADA e gera avisos |
| CONTROLE | Uma linha por OM. 29 colunas de fórmula calculam prazos, previsões, status e alertas |
| PAINEL | Cartões, segmentações por polo e UF, linha do tempo e gráficos, ligados a tabelas dinâmicas |
| SIMULADOR | Testa o efeito de mudar prazos de coleta e acréscimos de entrega, sem alterar o controle |
| QUALIDADE | 21 verificações automáticas, com o "legado conhecido" separado dos problemas novos |
| PARÂMETROS | Prazos de coleta especiais, feriados, ocorrências e exceções documentadas |

![Painel](docs/imagens/01_painel.png)

![Painel filtrado por um polo](docs/imagens/02_painel_polo12.png)

![Entrada diária](docs/imagens/03_entrada.png)

![Qualidade dos dados](docs/imagens/04_qualidade.png)

![Simulador](docs/imagens/05_simulador.png)

## Dados sintéticos e privacidade

Nenhum dado real é publicado. Os dados são gerados por um script em Python, com semente fixa (42):

- 2.000 OMs entre 05/01/2026 e 17/09/2026, numeradas de 9000001 a 9002000;
- 14 polos, 10 representantes e 12 UFs fictícios, sobre municípios reais (geografia pública);
- um polo com coleta boa e entrega ruim, para o painel ter uma história;
- **falhas de qualidade injetadas de propósito**, para a aba QUALIDADE ter o que mostrar:

| Código | Falha | Linhas |
|---|---|---|
| Q03 | Data de embarque absurda (ano distante ou texto) | 5 |
| Q05 | Coleta anterior à solicitação | 66 |
| Q06 | Embarque anterior à coleta | 3 |
| Q07 | Entrega anterior ao embarque | 5 |
| Q08 | Entrega anterior à solicitação | 2 |
| Q09 | Entrega sem data de embarque | 88 |
| Q10 | Disponibilização posterior à solicitação | 7 |
| Q11 | UF com espaço sobrando | 24 |
| Q13 | OMs de cidades sem prazo cadastrado | 4 |
| Q15 | QTD vazia | 11 |
| Q16 | QTD igual a zero | 422 |
| Q17 | Entrega com DACTE vazio | 21 |
| Q18 | Origens fora da base de municípios (documentadas como exceção) | 5 |

**Prova cruzada:** a aba QUALIDADE do Excel e a medição feita em Python (`python/gerador/falhas.py`) dão o **mesmo número nas 21 verificações**.

## Modelo de dados (capítulo 2)

```mermaid
erDiagram
    POLO ||--|{ CIDADE_ATENDIDA : agrupa
    CIDADE_ATENDIDA ||--o| LEADTIME : "tem prazo de transito"
    CIDADE_ATENDIDA ||--o| PRAZO_COLETA_ESPECIAL : "pode ter prazo especial"
    CIDADE_ATENDIDA ||--o| EXCECAO_ORIGEM : "pode ser excecao documentada"
    CIDADE_ATENDIDA ||--o{ OM : origina
    OCORRENCIA |o--o{ OM : "e registrada em"
    POLO |o--o{ OM : "polo manual"
    OM {
        int om PK
        string chave FK
        date data_solicitacao
        date data_efetiva_coleta
        date data_embarque
        date data_efetiva_entrega
    }
    CIDADE_ATENDIDA {
        string chave PK
        string sigla FK
        string representante
        string modal
    }
    CALENDARIO {
        date data PK
        int eh_util
        int seq_util
    }
```

Os scripts estão na pasta `sql/`. As tabelas `stg_` guardam os dados crus; o modelo limpo tem tipos corretos, chaves primárias e estrangeiras, e um calendário de dias úteis.

## Capítulo 2: SQL (MySQL)

O mesmo controle, agora em um banco relacional. Os dados sintéticos do capítulo 1 são carregados em tabelas de "staging" (texto cru), limpos para um modelo com tipos, chaves primárias e estrangeiras, e consultados por views que refazem as colunas calculadas do Excel.

| Ordem | Script | O que faz |
|---|---|---|
| 1 | `01_criar_banco.sql` | Cria o banco `logistica_reversa` |
| 2 | `02_tabelas_stg.sql` | Tabelas de staging (cópia fiel dos CSVs) |
| 3 | `03_carga.sql` | Dados (gerado por `python python\gerar_sql.py`) |
| 4 | `05_criar_modelo.sql` e `06_carregar_modelo.sql` | Modelo limpo, calendário de dias úteis e limpeza das datas |
| 5 | `08_parametros.sql` e `09_views_controle.sql` | Parâmetros e views com previsões e status |
| 6 | `11_qualidade.sql` | As 21 verificações de qualidade |
| 7 | `13_perguntas_de_negocio.sql` | Ranking de polos, evolução mensal, aging das pendências e concentração dos atrasos |

Os scripts `04`, `07`, `10` e `12` conferem cada etapa com os números esperados.

**Excel, Python e SQL concordam:** as 21 verificações de qualidade dão o mesmo número no Excel e no SQL, e as 13 que o Python mede também batem. A comparação linha a linha das colunas calculadas (2.000 OMs, 8 colunas) é idêntica, com uma exceção explicada: quatro OMs com data de embarque absurda, que o Excel trata como data válida e o SQL trata como dado ausente.

O que as consultas mostram nos dados sintéticos:

- quatro polos entregam 22 pontos ou mais abaixo da média geral;
- das 43 coletas pendentes, 20 têm mais de 30 dias úteis de atraso;
- cinco cidades concentram 48,2% das entregas fora do prazo.

![Verificações de qualidade em SQL](docs/imagens/sql_01_qualidade.png)

![Ranking de polos](docs/imagens/sql_02_ranking_polos.png)

![Concentração dos atrasos de entrega](docs/imagens/sql_03_concentracao.png)

![Coletas pendentes mais críticas](docs/imagens/sql_04_pendentes_criticas.png)

Testado no MySQL 8 com o MySQL Workbench.

## Capítulo 3: Python (pandas)

O mesmo controle, agora como pipeline de código: ler, limpar, calcular, verificar e analisar, tudo com testes automáticos.

| Etapa | Arquivos | O que faz |
|---|---|---|
| Ler e limpar | `pipeline/leitura.py`, `pipeline/limpeza.py` | Lê os CSVs como texto e converte tipos com as mesmas regras do SQL: data fora da janela de anos ou em texto vira "ausente" |
| Calcular | `pipeline/apoio.py`, `pipeline/calculos.py`, `pipeline/indicadores.py` | Previsões de coleta e entrega (com calendário de dias úteis), status e os indicadores do painel |
| Verificar | `pipeline/qualidade.py` | As 21 verificações de qualidade (Q01 a Q21), com o legado conhecido |
| Analisar | `pipeline/estatistica.py`, `gerar_graficos.py` | Distribuição do tempo em trânsito, intervalos de confiança, testes entre polos e cobertura por mês |

Para rodar, com o ambiente ativo:

```
python python\executar_pipeline.py
python python\executar_calculos.py
python python\executar_qualidade.py
python python\executar_estatistica.py
python python\gerar_graficos.py
```

**Excel, SQL e Python concordam:** as 21 verificações de qualidade dão o mesmo número nas três ferramentas, e a limpeza e os cálculos em Python são idênticos às tabelas e views do SQL (2.000 OMs, zero diferenças).

![Excel, SQL e Python](docs/imagens/py_04_excel_sql_python.png)

Os testes criam problemas de propósito (uma coleta antes da solicitação, uma OM duplicada, uma cidade inexistente) e conferem que a verificação certa dispara. Ao todo, 96 testes automáticos.

## Capítulo 4: Power BI

O mesmo controle em um relatório interativo, construído sobre um **modelo estrela**: uma tabela de fatos (as OMs) ligada por chaves a quatro dimensões (calendário, cidade, polo e ocorrência). Os dados saem do pipeline em Python (`python/exportar_powerbi.py`).

| Página | O que mostra |
|---|---|
| Visão geral | Cartões do painel, entrega no prazo e cobertura por mês, entrega no prazo por polo |
| Polos e cidades | Tabela por polo e as 10 cidades com mais entregas fora do prazo |
| Qualidade | As 21 verificações de qualidade, coloridas por situação |
| Simulador | Dois controles ("e se o prazo de coleta mudasse?" e "e se a entrega ganhasse dias?") que recalculam o painel na hora |

![Visão geral](docs/imagens/pb_01_visao_geral.png)

![Simulador](docs/imagens/pb_04_simulador.png)

**As medidas (DAX):** 31 medidas em uma tabela própria, com `CALCULATE`, `DIVIDE`, `DATEADD`, `SUMX` e variáveis. Os cartões do relatório dão os mesmos números do Excel, do SQL e do Python (2.000 OMs, 87,7% de coletas e 64,0% de entregas no prazo).

**O simulador** usa parâmetros hipotéticos e duas colunas do modelo, `dias_uteis_ate_coleta` e `dias_uteis_ate_entrega`, que reproduzem os status originais sem nenhuma exceção. Com prazo de coleta 3 e acréscimo de entrega 2, o relatório mostra o mesmo resultado que a aba SIMULADOR do Excel: coletas no prazo de 92,1% (79 coletas a mais) e entregas de 79,9% (276 entregas a mais).

![Efeito do prazo por polo](docs/imagens/py_05_acrescimo_por_polo.png)

O POLO_12, o pior polo, precisaria de **5 dias úteis a mais** só para alcançar a média atual: o problema dele não é prazo apertado.

### Como abrir o relatório

O arquivo `powerbi/Controle_Reversa.pbix` lê os CSV de uma pasta chamada `C:\dados_logistica`. Duas opções:

1. Crie um atalho de pasta e abra o arquivo: `cmd /c mklink /J C:\dados_logistica "CAMINHO\do\repositorio\data\powerbi"`.
2. Ou, no Power BI Desktop, abra **Transformar dados > Gerenciar parâmetros** e troque o valor de `CaminhoDados` pela pasta `data/powerbi` do seu computador.

Os dados já estão dentro do arquivo: dá para abrir e navegar sem atualizar.

### O que a estatística mostra nos dados sintéticos

- O tempo em trânsito típico é de 8 dias úteis; 9 em cada 10 OMs chegam em até 13.
- Quatro polos entregam pior que os demais e quatro entregam melhor, com significância estatística (teste exato de Fisher, com correção de Holm para vários testes). O pior, o POLO_12, tem 25,8% de entrega no prazo (intervalo de confiança de 95%: de 20,5% a 31,9%), e quando atrasa, atrasa mais: mediana de 5 dias úteis contra 2 nos demais.
- A melhora aparente de setembro (81,4%) não é comparável: só 43,4% das OMs do mês já têm entrega registrada, e as que já terminaram são as rápidas.
- "Sem diferença comprovada" não significa "igual": polos com poucas entregas, como o POLO_05 (23 entregas avaliadas), têm intervalos largos demais para concluir.

![Entrega no prazo por polo](docs/imagens/py_02_polos_intervalos.png)

![Cobertura mensal](docs/imagens/py_03_cobertura_mensal.png)

## Como reproduzir

Requisitos: Windows, Python 3.14 e Excel 365 desktop (o arquivo usa Power Query e funções recentes).

```
git clone <endereço do repositório>
cd projeto-logistica-reversa
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python python\gerar_dados.py
python python\montar_excel.py
pytest
```

- `gerar_dados.py` cria os CSVs em `data/synthetic`.
- `montar_excel.py` cria um **esqueleto** do Excel (tabelas e fórmulas) e o relatório de exemplo. O arquivo final em `excel/Controle_Reversa_Portfolio.xlsx` recebeu, à mão, o Power Query, as tabelas dinâmicas, o painel e a proteção.
- O pytest roda 117 testes. Rodar o gerador de novo produz arquivos idênticos.

Para atualizar a aba ENTRADA no seu computador, ajuste o caminho da célula K7 para o arquivo `relatorio_cliente.xlsx` (um exemplo está em `data/synthetic/relatorio_cliente_exemplo.xlsx`). A senha das proteções de planilha é `portfolio`.

## Estrutura do repositório

```
config/              parâmetros do gerador (config.yaml)
data/reference/      lista pública de municípios
data/synthetic/      CSVs e relatório de exemplo gerados pelo script
docs/                dicionário de dados e imagens do README
excel/               arquivo final do capítulo 1
python/gerador/      código do gerador, das falhas e do esqueleto do Excel
python/tests/        testes automáticos
```

O dicionário completo (47 colunas, tabelas, verificações Q01 a Q21 e regras) está em [`docs/Dicionario_Controle_Reversa.xlsx`](docs/Dicionario_Controle_Reversa.xlsx).

## Decisões de projeto

- **Sem macros.** O arquivo é `.xlsx`: Power Query, fórmulas e validação de dados.
- **Regras nos parâmetros.** Prazos, feriados e ocorrências ficam na aba PARÂMETROS, não dentro das fórmulas.
- **Legado separado do novo.** A QUALIDADE aceita o problema já conhecido e dispara só quando aparece algo novo.
- **Dados reproduzíveis.** Semente fixa, configuração em arquivo e testes automáticos.

## Próximos capítulos

- [x] Capítulo 1: Excel (ENTRADA, CONTROLE, PAINEL, SIMULADOR, QUALIDADE)
- [x] Gerador de dados sintéticos em Python, com testes
- [x] Capítulo 2: SQL
- [x] Capítulo 3: Python (ETL, qualidade e estatística)
- [x] Capítulo 4: Power BI
- [ ] Capítulo 5: página web com o painel (GitHub Pages)

## Autor

**Rodrigo Oliveira** · [LinkedIn](https://www.linkedin.com/in/rodrigooliveira89)
