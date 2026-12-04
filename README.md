# Previsão de atraso de voos no Brasil
[![Testes](https://github.com/RPMFerreira/previsao-atraso-voos/actions/workflows/testes.yml/badge.svg)](https://github.com/RPMFerreira/previsao-atraso-voos/actions/workflows/testes.yml)

Estimativa da probabilidade de atraso de voos domésticos a partir de dados públicos da ANAC, com avaliação rigorosa do modelo, API REST e, futuramente, um agente que explica o resultado em linguagem simples.

> **Status: em desenvolvimento.** Este README é atualizado a cada etapa.

## Qual decisão este projeto ajuda

Quem vai comprar uma passagem ou escolher o tempo de espera entre dois voos precisa saber qual é o risco de atraso. O projeto estima essa probabilidade usando **apenas informações que existem antes do voo** (rota, companhia, horário, dia da semana e época do ano).

## Dados

- **Fonte:** base VRA (Voo Regular Ativo), da ANAC, com horários previstos e realizados dos voos.
- **Período baixado:** janeiro de 2023 a dezembro de 2025 (36 arquivos mensais em CSV), obtido em 22 de novembro de 2026.
- **Divisão por data:**
  - Treino: 2023
  - Validação (ajuste do modelo): 2024
  - Teste final: 2025
- **Tamanho:** cerca de 421 MB no total, com 2.972.195 registros brutos e 2.273.140 voos domésticos realizados após a limpeza.
- **Exclusão:** 2020 a 2022, por causa dos efeitos da pandemia e da retomada do setor aéreo. *(Hipótese a confirmar nos dados.)*
- **Seleção de aeroportos e rotas** (regra definida antes de modelar, usando só o treino de 2023):
  1. Os **16 aeroportos** com mais saídas no treino. O corte fica logo antes de uma queda de volume na lista (de cerca de 12,8 mil para cerca de 11 mil saídas).
  2. Rotas (origem-destino) entre esses aeroportos com pelo menos **500 voos no treino**: **148 rotas**.
  3. A mesma lista de rotas vale para validação e teste. Voos de rotas que não estão na lista saem desses conjuntos.

  Aeroportos selecionados (código ICAO): SBSP, SBGR, SBRJ, SBKP, SBBR, SBCF, SBRF, SBPA, SBSV, SBCT, SBFZ, SBGL, SBBE, SBFL, SBGO, SBVT.

  | Conjunto | Voos nas rotas selecionadas | Voos realizados do ano | Parte mantida |
  |---|---|---|---|
  | Treino (2023) | 413.252 | 752.437 | 54,9% |
  | Validação (2024) | 373.367 | 750.585 | 49,7% |
  | Teste (2025) | 403.594 | 770.118 | 52,4% |
  | **Total** | **1.190.213** | **2.273.140** | **52,4%** |

  O modelo só opina sobre essas 148 rotas. Voos fora delas não são avaliados, e essa é uma limitação do projeto.

### Dicionário de dados

Colunas da base VRA utilizadas no projeto:

| Coluna | Significado | Tipo | Fuso/formato | Uso no projeto |
|---|---|---|---|---|
| ICAO Empresa Aérea | Sigla ICAO (International Civil Aviation Organization) para empresas aéreas | Texto | - | Variável |
| Número Voo | Numeração do voo | Texto | - | Identificador |
| Código Autorização (DI) | Caractere usado para identificar o Dígito Identificador (DI) para cada etapa de voo | Texto | - | Filtro |
| Código Tipo Linha | Caractere usado para identificar o Tipo de Linha realizada para cada etapa de voo | Texto | - | Filtro |
| ICAO Aeródromo Origem | Sigla ICAO do aeroporto de origem | Texto | - | Variável |
| ICAO Aeródromo Destino | Sigla ICAO do aeroporto de destino | Texto | - | Variável |
| Partida Prevista | Data e horário da partida prevista informada pela empresa aérea | Data | Brasília | Variável |
| Partida Real | Data e horário da partida realizada informada pela empresa aérea | Data | Brasília | Auxiliar (calcula o alvo) |
| Chegada Prevista | Data e horário da chegada prevista informada pela empresa aérea | Data | Brasília | Descartada na v1 |
| Chegada Real | Data e horário da chegada realizada informada pela empresa aérea | Data | Brasília | Descartada na v1 |
| Situação Voo | Campo informando a situação do voo: realizado, cancelado ou não informado | Texto | - | Filtro |
| Código Justificativa | Este campo deixou de ser exigido a partir de abril de 2020, com a revogação da Instrução de Aviação Civil (IAC) 1504 | Texto | - | Descartada |

#### Regras adotadas

- **Fuso Horário:** todos os horários da base estão no horário de Brasília [fonte: metadados do VRA da ANAC - https://www.gov.br/anac/pt-br/acesso-a-informacao/dados-abertos/areas-de-atuacao/voos-e-operacoes-aereas/voo-regular-ativo-vra/62-voo-regular-ativo-vra]. Nenhuma conversão foi necessária.
- **Definição de atraso:** a ANAC não fixa oficialmente um tempo de diferença entre horário de partida prevista e horário de partida real como atraso. Contudo, o limite usado por referências internacionais (DOT, EUROCONTROL) é de 15 minutos. A Seção § 234.2 (Definitions) do Title 14 CFR Part 234 (Departamento de Transportes dos EUA — DOT) define textualmente o termo Late or late flight (voo atrasado) como qualquer voo que chegue ao portão 15 minutos ou mais após o horário de chegada publicado. O indicador OTP15 da EUROCONTROL / Cirium / OAG classifica como pontual o voo que chega ou parte em até 15 minutos após o horário programado (sendo considerado atrasado a partir de 15 minutos e 1 segundo). Portanto, adaptando-se as referências para partida, alvo `atrasado` vale 1 quando o tempo de diferença entre horário de partida prevista e horário de partida real é maior que 15 minutos e 0 caso contrário.
- **Voos cancelados:** excluídos e tratados a parte, visto que o alvo não existe para eles, não possuem partida real, portanto o atraso não pode ser medido.
- **Voos sem horário previsto:** excluídos, porque sem ele não é possível medir atraso.
- **Número do voo:** tratado como texto, pois há valores com letras. Não é usado como variável na primeira versão.
- **Duplicados:** removidos pela combinação companhia, número do voo, origem e partida prevista.
- **Formato do arquivo:** a primeira linha contém a data de atualização e é ignorada na leitura. Separador `;`, valores ausentes como `null`.

#### Códigos usados

- **Código Tipo Linha:** 'N' = Doméstica Mista.
- **Código Autorização (DI):** '0' = Etapa Regular, '2' = Etapa Extra, '4' = Inclusão de Etapa.

## Limpeza dos dados

Executada por `python -m src.prepare_data`. Cada regra remove linhas, e o script registra a contagem depois de cada passo:

| Passo | Regra | Linhas restantes | Removidas |
|---|---|---|---|
| 0 | Registros brutos (36 arquivos) | 2.972.195 | – |
| 1 | Tipo de linha `N` (doméstica) | 2.401.163 | 571.032 |
| 2 | Considera Etapa Regular (DI = 0), Etapa Extra (DI = 2) e Inclusão de Etapa (DI = 4) | 2.357.369 | 43.794 |
| 3 | Mantém só voos com partida prevista | 2.335.182 | 22.187 |
| 4 | Remove duplicados (empresa, voo, origem, partida prevista) | 2.335.165 | 17 |
| 5 | Separa cancelados (62.024) e realizados | 2.273.141 | - |
| 6 | Partida prevista entre 2023 e 2025 | 2.273.140 | 1 |
| 7 | Mantém as 148 rotas selecionadas | 1.190.213 | 1.082.927 |

Divisão final:

| Grupo | Linhas |
|---|---|
| Voos realizados (com alvo) | 2.273.140 |
| Voos cancelados (fora do alvo) | 62.024 (2,66%) |


## Taxa de atraso por conjunto

Considerando atraso como partida real mais de 15 minutos depois da prevista:

| Conjunto | Ano | Voos | % atrasados |
|---|---|---|---|
| Treino | 2023 | 752.437 | 16,3% |
| Validação | 2024 | 750.585 | 15,7% |
| Teste | 2025 | 770.118 | 14,9% |

Reprodução: `python analysis/taxa_por_conjunto.py`.

Um modelo que sempre responde "não atrasa" acertaria 84,3% dos voos no conjunto de validação. Por isso, a acurácia sozinha não é usada como métrica.

## Exploração

Análise feita **somente com o treino (2023)**, restrito às 148 rotas selecionadas (413.252 voos, taxa média de atraso de **17,3%**). Esta média é maior que a de todo o treino (16,3%) porque as rotas selecionadas concentram os aeroportos mais movimentados. Script: `analysis/explorar.py`. Gráficos em `docs/figuras/`.

### Principais achados

1. **A hora de partida é a variável mais informativa.** A taxa de atraso cresce ao longo do dia, sendo 4,4% às 5h e 4,8% às 4h, contra 23,9% às 18h e 23,7% às 19h. Voos entre 17h e 23h ficam acima de 20%.
2. **Há sazonalidade e efeito do dia da semana.**
   - Por mês: o menor valor é maio (10,5%) e o maior é outubro (24,6%), seguido de novembro (22,1%) e dezembro (21,0%).
   - Por dia da semana: quinta (20,5%) e sexta (20,9%) têm mais atrasos, e sábado (12,7%) tem menos.
3. **Aeroporto e companhia também diferem.**
   - Entre os aeroportos de origem, Guarulhos (SBGR, 22,1%) e Congonhas (SBSP, 20,0%) ficam acima da média, e Brasília (SBBR, 11,8%) fica bem abaixo.
   - Entre as companhias, GLO tem 20,3%, TAM 17,2% e AZU 14,4%.

![Taxa de atraso por hora prevista](docs/figuras/taxa_hora_prevista.png)

![Taxa de atraso por mês](docs/figuras/taxa_mes.png)

### Como ler estes resultados

- Cada gráfico mostra uma variável **isolada**. Hora, aeroporto, companhia e dia da semana estão relacionados entre si (por exemplo, o perfil de voos por hora muda de um aeroporto para outro), então não dá para dizer quanto cada uma pesa. É o modelo que separa essas contribuições.
- Diferenças entre grupos **não provam causa**. O aumento do atraso ao longo do dia é compatível com o acúmulo de atrasos (um voo atrasado de manhã atrasa os seguintes), mas isso não foi testado aqui.
- Os grupos das 2h e 3h têm poucos voos (3.289 e 3.913) e taxas menos confiáveis. Os demais têm volume mais sólido, e todos os aeroportos e companhias do gráfico têm mais de 6 mil voos.
- O padrão mensal vem de **um único ano** (2023). A validação (2024) e o teste (2025) mostram se ele se repete.

## Principais decisões de modelagem

- **Divisão por data, e não aleatória:** o modelo treina com o passado e é testado com o futuro, como seria na prática.
- **Sem vazamento de dados:** nenhuma informação obtida depois do voo entra como variável.
- **Comparação com uma linha de base** (taxa histórica de atraso por hora): um modelo só vale se superá-la.
- **Calibração das probabilidades:** quando o modelo diz 30%, cerca de 30% dos voos devem atrasar.

## Resultados

Avaliação na validação (2024) com modelos treinados em 2023 nas 148 rotas.
| Modelo | ROC-AUC | Brier score |
|---|---|---|
| Linha de base: taxa global | 0,500 | 0,13787 |
| Linha de base: taxa por rota | 0,544 | 0,13788 |
| Linha de base: taxa por hora | 0,616 | 0,13460 |
| Regressão logística | 0,660 | 0,13175 |
| Gradient boosting (padrão, 200 árvores) | 0,669 | 0,13124 |

### Escolha do modelo

O gradient boosting obteve AUC de 0,733 no treino e 0,669 na validação, contra 0,683 e 0,660 da regressão logística. A diferença entre treino e validação é quase três vezes maior, o que indica sobreajuste aos dados de 2023. O ganho na validação (+0,009 de AUC) ficou abaixo do critério de +0,01 que adotei para trocar de modelo, e esse critério foi definido depois de ver o primeiro resultado do gradient boosting. A regressão logística foi mantida por ser mais simples, explicável e bem calibrada. Nenhuma configuração alternativa do gradient boosting foi testada.

### Calibração

![Curva de calibração da regressão logística](docs/figuras/calibracao_regressao.png)

Na validação (2024), as probabilidades previstas ficam próximas das frequências observadas. Até cerca de 13% de risco previsto, a diferença é de menos de 1 ponto percentual. Acima de 15%, o modelo **superestima** o risco em 1 a 2,5 pontos percentuais (por exemplo, previsto 35,8%, observado 33,5%). A taxa geral de atraso é menor em 2024 do que em 2023 e a diferença é compatível com esse efeito, que não foi testado diretamente. No grupo de menor risco (4,1% previsto), o modelo **subestima** levemente (6,0% observado).

Script: `python analysis/calibracao.py`.

### Como ler as métricas

- **ROC-AUC:** probabilidade de o modelo atribuir risco maior a um voo que atrasou do que a um que não atrasou, escolhidos ao acaso. Vale 0,5 para um palpite sem informação e 1,0 para uma previsão perfeita.
- **Brier score:** erro quadrático médio das probabilidades previstas. Quanto menor, melhor. Como o atraso de um voo individual tem muito de aleatório, as diferenças entre os modelos aparecem na terceira casa decimal.

A acurácia não é usada, porque um modelo que sempre responde "não atrasa" já acertaria cerca de 83,5% dos voos.

### O que os resultados mostram

- A regressão logística supera a melhor linha de base (taxa de atraso por hora) nas duas métricas, o AUC sobe de 0,616 para 0,660, e o Brier cai de 0,13460 para 0,13175 (cerca de 2,1%).
- A taxa de atraso por rota sozinha praticamente não melhora o erro das probabilidades (Brier 0,13788 contra 0,13787 da constante).
- **Treino e validação ficam próximos** (AUC 0,683 e 0,660), o que indica que o modelo generaliza para o ano seguinte e não apenas decora 2023.
- O ganho de Brier é modesto e isso é esperado, grande parte do atraso de um voo individual não é explicada por rota, horário e companhia (clima, cadeia de voos da aeronave e congestionamento não entram no modelo).
- A comparação de Brier entre o treino e a validação não é válida porque a taxa de atraso muda de um ano para o outro. A comparação válida é entre modelos avaliados no mesmo conjunto.

### O que a regressão logística aprendeu

Os pesos do modelo confirmam a exploração (a hora de partida é a variável mais forte):

- **Associados a menos atraso:** partidas entre 4h e 7h, maio, o aeroporto de Brasília (SBBR) e a companhia AZU.
- **Associados a mais atraso:** partidas entre 14h e 19h e às 22h, e o mês de outubro.

Os pesos indicam **associação**, e não causa, e não devem ser lidos como pontos percentuais.

### Reprodução

```bash
python -m src.treinar
```
Treina o modelo com os dados de 2023, avalia na validação (2024) e salva em `models/` (pasta não versionada). O conjunto de teste (2025) **não foi usado** até esta etapa.

### Avaliação final (teste, 2025)

Executada **uma única vez** com o modelo escolhido na validação (regressão logística treinada em 2023). O resultado está registrado em `docs/resultado_teste.json`. O gradient boosting não foi avaliado no teste.

| Previsão | ROC-AUC | Brier score |
|---|---|---|
| Linha de base: taxa global | 0,500 | 0,12942 |
| Linha de base: taxa por rota | 0,569 | 0,12858 |
| Linha de base: taxa por hora | 0,613 | 0,12674 |
| **Regressão logística** | **0,655** | **0,12495** |

Dois anos depois do treino, o modelo ainda supera a melhor previsão simples (AUC +0,042 e Brier cerca de 1,4% menor). O AUC caiu apenas 0,005 em relação à validação. O Brier do teste não é comparável ao da validação porque a taxa de atraso é diferente em cada ano, as comparações válidas são entre as linhas da mesma tabela.

O script recusa a execução se `docs/resultado_teste.json` já existir (garantia de que o teste final foi feito uma única vez). Para reproduzir, apague esse arquivo e execute `python analysis/avaliar_teste.py` com `CONJUNTO = 'teste'`.

## Tecnologias

- Em uso: Python · DuckDB · pytest · pandas · matplotlib · pyarrow · scikit-learn · FastAPI · httpx · PostgreSQL · GitHub Actions
- Planejadas: agente conversacional (LLM)

## Roadmap

- [x] Download automatizado dos dados (com validação e testes)
- [x] Limpeza dos dados e criação do alvo
- [x] Análise exploratória e linha de base
- [x] Modelagem e avaliação
- [x] Banco de dados PostgreSQL
- [x] API REST (FastAPI)
- [x] Testes automatizados e CI
- [ ] Agente conversacional (opcional)

## Como rodar

Requisitos: Python 3.12 ou superior e Git. Desenvolvido e testado no Windows com Python 3.14.

### 0. Preparar o ambiente

```bash
git clone https://github.com/RPMFerreira/previsao-atraso-voos.git
cd previsao-atraso-voos
python -m venv .venv
```

Ativar o ambiente virtual:

```bash
# Windows (PowerShell)
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate
```

Instalar as dependências:

```bash
pip install -r requirements.txt
```

> No PowerShell, se a ativação for bloqueada, execute uma vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

Todos os comandos abaixo devem ser executados **na raiz do projeto**, com o ambiente ativado.

### 1. Baixar os dados

```bash
python -m src.download_data
```

Baixa os 36 arquivos mensais (janeiro de 2023 a dezembro de 2025) da ANAC para `data/raw/`, cerca de 420 MB no total. A pasta `data/` é ignorada pelo Git. O script pula arquivos que já existem e valida cada download, então pode ser executado de novo sem repetir o trabalho. Para mudar o período, edite a chamada de `baixar_intervalo` no final do arquivo `src/download_data.py`.

### 2. Limpar os dados e criar o alvo

```bash
python -m src.prepare_data
```

Lê os CSVs, aplica as regras descritas em "Limpeza dos dados", seleciona os 16 aeroportos e as 148 rotas e grava em `data/processed/`:

| Arquivo | Conteúdo |
|---|---|
| `voos.parquet` | Todos os voos domésticos realizados, com o alvo `atrasado` e o conjunto (treino, validação ou teste) |
| `voos_selecionados.parquet` | Os voos das 148 rotas selecionadas (base da modelagem) |
| `cancelados.parquet` | Voos cancelados, fora do alvo |

A execução mostra no terminal a contagem de linhas depois de cada regra. O primeiro número deve ser 2.972.195.

### 3. Análises

```bash
python analysis/taxa_por_conjunto.py   # taxa de atraso por conjunto
python analysis/explorar.py            # tabelas e gráficos (salvos em docs/figuras/)
python analysis/linha_de_base.py       # linha de base: ROC-AUC e Brier Score
python analysis/calibracao.py          # gera o gráfico de calibração
python analysis/avaliar_teste.py       # conjunto treino-teste: ROC-AUC e Brier Score
```

### 4. API

Serviço em FastAPI que carrega o modelo (regressão logística treinada com dados de 2023) e devolve a probabilidade de atraso de um voo.

```bash
python -m src.treinar              # gera models/regressao_logistica.joblib
python -m src.gerar_referencias    # gera models/referencias.json
uvicorn src.api:app --reload       # sobe a API em http://127.0.0.1:8000
```
A documentação interativa fica em `http://127.0.0.1:8000/docs`.

| Endpoint | O que faz |
|---|---|
| `GET /saude` | Verifica se a API está no ar |
| `POST /previsao` | Recebe origem, destino, companhia e data/hora de partida e devolve a probabilidade de atraso |
| `GET /rotas/{origem}/{destino}/estatisticas` | Devolve a taxa histórica de atraso e as companhias da rota |
| `GET /previsoes?limite=20` | Lista as últimas previsões registradas (máximo de 100). Responde `503` se o banco não estiver configurado ou estiver indisponível |

Exemplo de pedido (`POST /previsao`):
```json
{"origem": "SBBE", "destino": "SBBR", "empresa": "GLO", "data_hora": "2026-12-02T09:00:00"}
```
Exemplo de resposta (os valores dependem do modelo):
```json
{"probabilidade_atraso": 0.1926, "taxa_historica_rota": 0.1392, "voos_na_hora_usado": 1, "aviso": "..."}
```

Respostas de erro: `404` para rota fora das 148 selecionadas, `422` para companhia que não opera a rota, data inválida ou horário sem histórico no aeroporto.

### 5. Banco de dados

A API registra cada previsão numa tabela PostgreSQL (`previsoes`) hospedada no plano gratuito do Neon. O registro é **opcional**: sem a variável `DATABASE_URL`, a API funciona normalmente e apenas não grava nada.

| Coluna | Tipo | Conteúdo |
|---|---|---|
| `id` | BIGSERIAL (chave primária) | Identificador gerado pelo banco |
| `criado_em` | TIMESTAMPTZ | Momento da consulta (UTC) gerado pelo banco |
| `origem`, `destino`, `empresa` | TEXT | Dados da consulta |
| `data_hora_partida` | TIMESTAMP | Horário informado, sem fuso |
| `probabilidade` | NUMERIC(5,4) | Probabilidade devolvida (o banco recusa valores fora de 0 a 1) |
| `taxa_historica_rota` | NUMERIC(5,4) | Taxa histórica da rota devolvida na resposta |
| `voos_na_hora_usado` | NUMERIC(8,2) | Valor típico de voos na hora usado pelo modelo |
| `versao_modelo` | TEXT | Nome do modelo que respondeu |

Índices: por rota (`origem`, `destino`) e por `criado_em`.

**Decisões de projeto**
- A gravação acontece **depois** da resposta (tarefa em segundo plano). Se o banco falhar, a previsão é entregue mesmo assim e o erro é registrado no log da aplicação. O log de uso é secundário e não pode derrubar o serviço.
- As consultas ao banco usam parâmetros (`%s`), nunca texto montado à mão, para evitar injeção de SQL.
- A tabela **não guarda dados pessoais**: só os parâmetros do voo consultado.
- Os limites (`CHECK`) do banco funcionam como segunda barreira contra probabilidades impossíveis.

**Configuração**

Crie um arquivo `.env` na raiz (ele está no `.gitignore` e **nunca** deve ser versionado):
```
DATABASE_URL=postgresql://usuario:senha@servidor/banco?sslmode=require
```
Depois, crie a tabela uma vez:
```bash
python -m src.db
```

### 6. Testes

```bash
pytest
```

### Estrutura do repositório

```
src/                 pipeline de dados, treino, API e acesso ao banco
analysis/            exploração, linha de base, calibração, avaliação final
tests/               testes automáticos (pytest)
docs/figuras/        gráficos usados neste README
.github/workflows/   integração contínua
data/, models/       dados e artefatos (não versionados)
```

## Limitações

### Escopo
- **O modelo cobre só 148 rotas entre 16 aeroportos** (cerca de 52% dos voos domésticos regulares de 2023 a 2025). Voos de outras rotas não são avaliados, e o sistema não deve ser usado para elas.
- **Estima atraso, e não cancelamento.** Os 62.024 voos cancelados (2,66% do total) ficam fora do alvo. Quem escolhe uma passagem também se importa com cancelamento, e isso não está coberto.
- **Voos internacionais e de outros tipos de linha foram excluídos** (só o tipo `N`, doméstica).

### Definição do alvo
- **O limite de 15 minutos é uma escolha.** A ANAC não fixa um limite oficial e adaptei referências internacionais que medem a chegada para a **partida**. Outro limite (por exemplo 30 minutos) daria outros resultados.
- **O atraso é medido na partida.** Para quem viaja, o atraso na chegada também importa, e não foi modelado.

### Dados
- **Voos com código de autorização (DI) fora de 0, 2 e 4 foram excluídos**.
- **O volume de 2024 nas rotas selecionadas é menor** (373.367 voos, contra 413.252 em 2023 e 403.594 em 2025), embora o volume total do ano seja parecido. A causa não foi investigada.
- **`voos_na_hora` conta apenas voos domésticos regulares** que permaneceram na base. Não inclui voos internacionais nem de outros tipos, então não representa o movimento total do aeroporto.
- **Os horários vêm informados pelas empresas aéreas** e não foram verificados de forma independente.
- **A base não traz o motivo dos atrasos.** O campo de justificativa deixou de ser exigido em 2020, então causas como clima ou manutenção não são conhecidas.

### Modelagem e avaliação
- **A taxa de atraso diminui de um ano para o outro** (16,3% em 2023, 15,7% em 2024 e 14,9% em 2025, em todos os voos do treino, da validação e do teste). Um modelo treinado em 2023 tende a superestimar o atraso depois, o que prejudica o Brier Score e a calibração.
- **O padrão mensal vem de um único ano de treino.** Se a sazonalidade mudar, o modelo não acompanha.
- **O atraso de um voo individual tem muito de aleatório.** Por isso, espera-se que os ganhos de Brier Score sejam pequenos em qualquer modelo, e o AUC é o melhor indicador do que foi aprendido.
- **Não entram variáveis de clima, feriados, congestionamento em tempo real nem a cadeia de voos** (um atraso anterior da mesma aeronave), que provavelmente explicam boa parte dos atrasos.

### Banco e API
- Só cobre as 148 rotas entre os 16 aeroportos selecionados.
- A variável `voos_na_hora` não é conhecida por quem consulta, então a API usa o **valor típico** (mediana de 2023) do aeroporto, dia da semana e hora. Horários sem histórico são recusados.
- Envie o **horário local de partida, sem fuso**. A API usa a hora como escrita.
- O modelo usa só hora, dia da semana e mês, e não o ano, então datas passadas são aceitas, mas não têm significado histórico.
- **Os testes automáticos da API usam um modelo e referências fictícios** (fixture em `tests/conftest.py`): no CI eles verificam a lógica (validações, códigos de status, normalização), e não a qualidade do modelo real. A verificação com os artefatos reais roda só localmente.
- **`GET /previsoes` não tem autenticação** e expõe o histórico de todas as consultas. Como a tabela não guarda dados pessoais o risco é pequeno, mas o endpoint deve ser protegido ou removido antes de publicar a API na internet.
- **O registro é "melhor esforço":** se o banco estiver indisponível, a previsão é entregue e a gravação é perdida (sem nova tentativa).
- **Sem controle de versões do esquema** (migrações): a tabela é criada por um único comando.
- **Os testes automáticos do CI não usam o banco.** A integração com o PostgreSQL só é verificada localmente.
- **No plano gratuito, o banco desliga após um período sem uso**, então a primeira gravação ou leitura depois de uma pausa pode demorar mais. *(Comportamento descrito na documentação do provedor, não medido neste projeto.)*

## Aviso

As previsões são **estimativas estatísticas** baseadas em dados históricos. Não são garantia nem aconselhamento sobre compra de passagens.

## Autor

Rafael Pires de Melo Ferreira · [LinkedIn](https://www.linkedin.com/in/rafaelpmferreira/)
