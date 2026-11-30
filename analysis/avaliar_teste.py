import json
import logging
import sys
from datetime import date
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import brier_score_loss, roc_auc_score

RAIZ = Path(__file__).resolve().parent.parent
sys.path.append(str(RAIZ))

from src.treinar import ALVO, CATEGORICAS, NUMERICAS  # noqa: E402

PARQUET = RAIZ / 'data' / 'processed' / 'voos_selecionados.parquet'
SAIDA = RAIZ / 'docs' / 'resultado_teste.json'
MODELOS = RAIZ / 'models'

log = logging.getLogger(__name__)

# Cálculo do AUC e Brier
def metricas(y, p) -> dict:
    return {'auc': round(roc_auc_score(y, p), 4),
            'brier': round(brier_score_loss(y, p), 5)}

# Avalia o conjunto treino e teste e retorna as métricas
def avaliar_conjunto(treino: pd.DataFrame, alvo_df: pd.DataFrame, modelo) -> dict:
    y = alvo_df[ALVO]
    taxa_global = treino[ALVO].mean()
    taxa_rota = treino.groupby('rota')[ALVO].mean()
    taxa_hora = treino.groupby('hora_prevista')[ALVO].mean()

    previsoes = {
        'constante': pd.Series(taxa_global, index=alvo_df.index),
        'taxa_por_rota': alvo_df['rota'].map(taxa_rota).fillna(taxa_global),
        'taxa_por_hora': alvo_df['hora_prevista'].map(taxa_hora).fillna(taxa_global),
        'regressao_logistica': modelo.predict_proba(
            alvo_df[CATEGORICAS + NUMERICAS])[:, 1],
    }
    return {nome: metricas(y, p) for nome, p in previsoes.items()}


def main() -> None:
    df = pd.read_parquet(PARQUET)
    treino = df[df['conjunto'] == 'treino']
    alvo_df = df[df['conjunto'] == 'teste']
    modelo = joblib.load(MODELOS / 'regressao_logistica.joblib')

    resultado = avaliar_conjunto(treino, alvo_df, modelo)
    log.info('Conjunto: %s (%s voos)', 'teste', f'{len(alvo_df):,}')
    for nome, m in resultado.items():
        log.info('%-22s AUC=%.3f  Brier=%.5f', nome, m['auc'], m['brier'])

    SAIDA.parent.mkdir(exist_ok=True)
    with open(SAIDA, 'w', encoding='utf-8') as f:
        json.dump({'data': date.today().isoformat(), 'voos': len(alvo_df),
                       'resultados': resultado}, f, ensure_ascii=False, indent=2)
    log.info('Resultado gravado em %s', SAIDA)


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    main()