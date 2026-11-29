import logging
import sys
from pathlib import Path
import joblib
import matplotlib.pyplot as plt
from sklearn.calibration import calibration_curve
from sklearn.pipeline import Pipeline
import pandas as pd
import numpy as np

log = logging.getLogger(__name__)

RAIZ = Path(__file__).resolve().parent.parent
MODELOS = RAIZ / 'models'
FIGURAS = RAIZ / 'docs' / 'figuras'
sys.path.append(str(RAIZ))

from src.treinar import carregar

CATEGORICAS = ['empresa', 'origem', 'destino', 'hora_prevista', 'dia_semana', 'mes']
NUMERICAS = ['voos_na_hora']
ALVO = 'atrasado'

# Calibra o modelo
def calibrar(modelo: Pipeline, dados:pd.DataFrame) -> tuple[float, float]:
    X = dados[CATEGORICAS + NUMERICAS]
    y = dados[ALVO]
    p = modelo.predict_proba(X)[:, 1]
    frac_real, prob_media = calibration_curve(y, p, n_bins=10, strategy='quantile')
    return frac_real, prob_media

# Gera o gráfico a partir de calibrar
def plotar_calibracao(frac_real: np.ndarray, prob_media: np.ndarray) -> None:
    FIGURAS.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.plot([0, 1], [0, 1], linestyle='--', color='gray', label='Calibração perfeita')
    ax.plot(prob_media, frac_real, marker='o', label='Regressão logística (validação)')

    ax.set_title('Curva de Calibração (validação, 2024)')
    ax.set_xlabel('Probabilidade média prevista')
    ax.set_ylabel('Fração real de voos atrasados')
    ax.set_xlim(0, 0.5)
    ax.set_ylim(0, 0.5)
    ax.legend()

    fig.tight_layout()
    fig.savefig(FIGURAS / 'calibracao_regressao.png', dpi=150)
    plt.close(fig)

def main() -> None:
    modelo = joblib.load(MODELOS / 'regressao_logistica.joblib')
    _, validacao = carregar()
    frac_real, prob_media = calibrar(modelo, validacao)
    for p, f in zip(prob_media, frac_real):
        log.info('previsto=%.3f  real=%.3f', p, f)
    plotar_calibracao(frac_real, prob_media)

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    main()