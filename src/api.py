import json
import sys
import os
from datetime import datetime
from pathlib import Path
from functools import lru_cache
import logging

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from src import db

log = logging.getLogger(__name__)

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

def gravar_log(origem, destino, empresa, data_hora, p, taxa, voos, versao) -> None:
    if not os.environ.get('DATABASE_URL'):
        return 
    try:
        db.registrar_previsao(origem, destino, empresa, data_hora, p, taxa, voos, versao)
    except Exception:
        log.exception('Falha ao registrar a previsão no banco')

@app.post('/previsao', response_model=Previsao)
def prever(consulta: Consulta, tarefas: BackgroundTasks):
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
    data_hora = consulta.data_hora.replace(tzinfo=None) # Remove o fuso horário para evitar problemas com o banco de dados.
    dia = data_hora.isoweekday()
    hora = data_hora.hour
    mes = data_hora.month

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

    p_arredondada = round(float(p), 4)
    referencia_taxa_da_rota = referencias()['taxa_por_rota'][rota]

    tarefas.add_task(gravar_log, origem, destino, empresa, data_hora,
                     p_arredondada, referencia_taxa_da_rota, voos_na_hora, 'regressao_logistica')

    return Previsao(
        probabilidade_atraso=p_arredondada,
        taxa_historica_rota=referencia_taxa_da_rota,
        voos_na_hora_usado=voos_na_hora,
        aviso='Estimativa estatística baseada em dados históricos de 2023. Não é garantia. ' \
        'O modelo usa só hora, dia da semana e mês, e não distingue o ano, então datas passadas são aceitas, mas não têm significado histórico.'
    )

@app.get('/previsoes')
def historico(limite: int = 20):
    limite = max(1, min(limite, 100))
    if not os.environ.get('DATABASE_URL'):
        raise HTTPException(status_code=503, detail='Banco de dados não configurado.')
    try:
        return db.listar_previsoes(limite)
    except Exception:
        log.exception('Falha ao ler o histórico')
        raise HTTPException(status_code=503, detail='Banco de dados indisponível.')