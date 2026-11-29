from pathlib import Path
import pandas as pd
from sklearn.metrics import roc_auc_score, brier_score_loss

RAIZ = Path(__file__).resolve().parent.parent
PARQUET = RAIZ / 'data' / 'processed' / 'voos_selecionados.parquet'

# Separa os dataframes de treino e validação a partir do parquet.
df = pd.read_parquet(PARQUET)
treino = df[df['conjunto'] == 'treino']
validacao = df[df['conjunto'] == 'validacao']
y = validacao['atrasado'] # gabarito 

taxa_global = treino['atrasado'].mean()

# Associa as taxas de atraso por rota e por hora do treino com 
# as rotas e horas previstas de validação.
previsoes = {
    'Constante (taxa global)': pd.Series(taxa_global, index=validacao.index),
    'Taxa por rota': validacao['rota'].map(treino.groupby('rota')['atrasado'].mean()),
    'Taxa por hora': validacao['hora_prevista'].map(treino.groupby('hora_prevista')['atrasado'].mean()).fillna(taxa_global),
}

# Calcula e apresenta AUC Score e Brier Score por rota e por hora.
for nome, p in previsoes.items():
    print(f'{nome:28s} nulos={p.isna().sum()}  '
          f'AUC={roc_auc_score(y, p):.3f}  Brier={brier_score_loss(y, p):.5f}')