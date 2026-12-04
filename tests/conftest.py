import json

import joblib
import pandas as pd
import pytest

from src import api
from src.treinar import ALVO, CATEGORICAS, NUMERICAS, montar_modelo_rl


@pytest.fixture(autouse=True)
def artefatos_de_teste(tmp_path, monkeypatch):
    # Dados fictícios, o risco de atraso cresce com a hora.
    linhas = []
    for origem, destino in [('SBBE', 'SBBR'), ('SBBR', 'SBBE')]:
        for empresa in ['GLO', 'TAM']:
            for hora in range(5, 24):
                for i in range(20):
                    linhas.append({
                        'empresa': empresa, 'origem': origem, 'destino': destino,
                        'hora_prevista': hora, 'dia_semana': 1, 'mes': 1,
                        'voos_na_hora': float(hora),
                        ALVO: int(i < hora // 2),   # mais atrasos nas horas tardias
                    })
    df = pd.DataFrame(linhas)

    # Treina o mesmo tipo de modelo do projeto, só que minúsculo.
    modelo_teste = montar_modelo_rl()
    modelo_teste.fit(df[CATEGORICAS + NUMERICAS], df[ALVO])

    # Referências fictícias
    referencias = {
        'rotas_validas': ['SBBE-SBBR', 'SBBR-SBBE'],
        'companhias_por_rota': {'SBBE-SBBR': ['GLO', 'TAM'], 'SBBR-SBBE': ['GLO', 'TAM']},
        'voos_na_hora': {},   # vazia de propósito: força o uso da tabela de reserva
        'voos_na_hora_reserva': {f'{o}|{h}': float(h)
                                 for o in ['SBBE', 'SBBR'] for h in range(5, 24)},
        'taxa_por_rota': {'SBBE-SBBR': 0.14, 'SBBR-SBBE': 0.13},
        'taxa_global': 0.17,
    }

    # Grava numa pasta temporária e aponta a API para ela.
    pasta = tmp_path / 'models'
    pasta.mkdir()
    joblib.dump(modelo_teste, pasta / 'regressao_logistica.joblib')
    with open(pasta / 'referencias.json', 'w', encoding='utf-8') as f:
        json.dump(referencias, f)

    monkeypatch.setenv('MODELOS_DIR', str(pasta))
    monkeypatch.delenv('DATABASE_URL', raising=False) 
    api.modelo.cache_clear()
    api.referencias.cache_clear()
    yield
    api.modelo.cache_clear()
    api.referencias.cache_clear()