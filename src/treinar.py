import logging
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.ensemble import HistGradientBoostingClassifier

log = logging.getLogger(__name__)

RAIZ = Path(__file__).resolve().parent.parent
PARQUET = RAIZ / 'data' / 'processed' / 'voos_selecionados.parquet'
MODELOS = RAIZ / 'models'

# hora_prevista, dia_semana e mes classificadas como categóricas visto que não possuem
# propriedades numéricas para a análise. Ex: fevereiro não é a média entre janeiro e
# março.
CATEGORICAS = ['empresa', 'origem', 'destino', 'hora_prevista', 'dia_semana', 'mes']
NUMERICAS = ['voos_na_hora']
ALVO = 'atrasado'

# Separa os dataframes de treino e validação a partir do parquet.
def carregar() -> tuple[pd.DataFrame, pd.DataFrame]:
    df = pd.read_parquet(PARQUET)
    treino = df[df['conjunto'] == 'treino']
    validacao = df[df['conjunto'] == 'validacao']
    return treino, validacao

# Prepara o Pipeline de regressão logística para o fit posterior.
def montar_modelo_rl() -> Pipeline:
    preparo = ColumnTransformer([
        ('cat', OneHotEncoder(handle_unknown='ignore'), CATEGORICAS), # Deixa as colunas categóricas em formato legível para a análise.
        ('num', StandardScaler(), NUMERICAS), # Escaloniza os voos por hora
    ])
    return Pipeline([
        ('preparo', preparo),
        ('clf', LogisticRegression(max_iter=1000)),
    ])

# Prepara o Pipeline de gradient boosting para o fit posterior.
def montar_modelo_gb() -> Pipeline:
    preparo = ColumnTransformer([
        ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), CATEGORICAS),
        ('num', StandardScaler(), NUMERICAS),
    ])
    return Pipeline([
        ('preparo', preparo),
        ('clf', HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, random_state=42)),
    ])

# Calcula e retorna AUC e Brier de treino e validação para comparação.
def avaliar(modelo: Pipeline, dados: pd.DataFrame, nome: str) -> tuple[float, float]:
    X = dados[CATEGORICAS + NUMERICAS]
    y = dados[ALVO]
    p = modelo.predict_proba(X)[:, 1]
    auc = roc_auc_score(y, p)
    brier = brier_score_loss(y, p)
    log.info('%-10s AUC=%.3f  Brier=%.5f', nome, auc, brier)
    return auc, brier

def treinar_e_avaliar(nome: str, modelo: Pipeline, treino, validacao) -> None:
    modelo.fit(treino[CATEGORICAS + NUMERICAS], treino[ALVO])
    avaliar(modelo, treino, f'{nome} (treino)')
    avaliar(modelo, validacao, f'{nome} (valid.)')

    MODELOS.mkdir(exist_ok=True)
    caminho = MODELOS / f'{nome}.joblib'
    joblib.dump(modelo, caminho)
    log.info('Modelo salvo em %s', caminho)

# Traz algumas informações a respeito dos cálculos do modelo.
def maiores_efeitos(modelo: Pipeline, n: int = 8) -> None:
    nomes = modelo.named_steps['preparo'].get_feature_names_out()
    pesos = modelo.named_steps['clf'].coef_[0]
    efeitos = pd.Series(pesos, index=nomes).sort_values()
    log.info('Efeitos que mais reduzem o risco:\n%s', efeitos.head(n))
    log.info('Efeitos que mais aumentam o risco:\n%s', efeitos.tail(n))

def main() -> None:
    treino, validacao = carregar()
    log.info('Treino: %s linhas | Validação: %s linhas', f'{len(treino):,}', f'{len(validacao):,}')

    log.info('Referência (taxa por hora): AUC=0.616  Brier=0.13460')

    treinar_e_avaliar('regressao_logistica', montar_modelo_rl(), treino, validacao)
    treinar_e_avaliar('gradient_boosting', montar_modelo_gb(), treino, validacao)

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    main()