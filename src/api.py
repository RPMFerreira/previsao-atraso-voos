import json
import sys
import os
from datetime import datetime
from pathlib import Path
from functools import lru_cache

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

RAIZ = Path(__file__).resolve().parent.parent
sys.path.append(str(RAIZ))

from src.treinar import CATEGORICAS, NUMERICAS  # noqa: E402

def pasta_modelos() -> Path:
    return Path(os.environ.get('MODELOS_DIR', RAIZ / 'models'))

app = FastAPI(title='Previsão de atraso de voos')

@lru_cache(maxsize=1)
def modelo():
    return joblib.load(pasta_modelos() / 'regressao_logistica.joblib')

@lru_cache(maxsize=1)
def referencias():
    with open(pasta_modelos() / 'referencias.json', encoding='utf-8') as f:
        return json.load(f)


class Consulta(BaseModel):
    origem: str
    destino: str
    empresa: str
    data_hora: datetime


class Previsao(BaseModel):
    probabilidade_atraso: float
    taxa_historica_rota: float
    voos_na_hora_usado: float
    aviso: str



@app.get('/saude')
def saude():
    return {'status': 'ok'}

@app.get('/rotas/{origem}/{destino}/estatisticas')
def estatisticas_rota(origem: str, destino: str):
    rota = f'{origem.strip().upper()}-{destino.strip().upper()}'
    if rota not in referencias()['rotas_validas']:
        raise HTTPException(status_code=404, detail='Rota inválida.')
    return {
        'rota': rota,
        'taxa_historica': referencias()['taxa_por_rota'][rota],
        'companhias': referencias()['companhias_por_rota'][rota],
        'aviso': 'Estatísticas baseadas em dados históricos de 2023, não é garantia.',
    }


# Busca a mediana da combinação nas referências, ou a mediana de reserva caso não encontre com dia da semana.
def buscar_voos_na_hora(origem: str, dia: int, hora: int) -> float | None:
    valor = referencias()['voos_na_hora'].get(f'{origem}|{dia}|{hora}')
    if valor is None:
        valor = referencias()['voos_na_hora_reserva'].get(f'{origem}|{hora}')
    return valor


@app.post('/previsao', response_model=Previsao)
def prever(consulta: Consulta):
    origem = consulta.origem.strip().upper()
    destino = consulta.destino.strip().upper()
    empresa = consulta.empresa.strip().upper()
    # Passa para o formato usado nas referências.
    rota = f'{origem}-{destino}'
    if rota not in referencias()['rotas_validas']:
        raise HTTPException(status_code=404, detail='Rota inválida.')

    if empresa not in referencias()['companhias_por_rota'][rota]:
        raise HTTPException(status_code=422, detail='Companhia aérea inválida para a rota.')

    # Extrai dia da semana, hora e mês da data/hora fornecida.
    dia = consulta.data_hora.isoweekday()
    hora = consulta.data_hora.hour
    mes = consulta.data_hora.month

    voos_na_hora = buscar_voos_na_hora(origem, dia, hora)
    if voos_na_hora is None:
        raise HTTPException(status_code=422, detail='Não há dados de voos para a origem e hora fornecidas.')

    linha = pd.DataFrame([{
        'origem': origem,
        'destino': destino,
        'empresa': empresa,
        'dia_semana': dia,
        'hora_prevista': hora,
        'mes': mes,
        'voos_na_hora': voos_na_hora
    }])

    p = modelo().predict_proba(linha[CATEGORICAS + NUMERICAS])[0, 1]

    return Previsao(
        probabilidade_atraso=round(float(p), 4),
        taxa_historica_rota=referencias()['taxa_por_rota'][rota],
        voos_na_hora_usado=voos_na_hora,
        aviso='Estimativa estatística baseada em dados históricos de 2023. Não é garantia. ' \
        'O modelo usa só hora, dia da semana e mês, e não distingue o ano, então datas passadas são aceitas, mas não têm significado histórico.'
    )