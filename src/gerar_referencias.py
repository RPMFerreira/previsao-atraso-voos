import json
import logging
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)

RAIZ = Path(__file__).resolve().parent.parent
PARQUET = RAIZ / 'data' / 'processed' / 'voos_selecionados.parquet'
SAIDA = RAIZ / 'models' / 'referencias.json'

# Gera referências a partir do conjunto de treino para consulta da API de previsão de atrasos. 
# As referências são gravadas em um arquivo JSON para uso posterior.
def main() -> None:
    df = pd.read_parquet(PARQUET)
    treino = df[df['conjunto'] == 'treino']

    # Mapeia as rotas possíveis
    rotas_validas = sorted(treino['rota'].unique().tolist())

    # Mapeia as companhias aéreas por rota
    companhias_por_rota = {rota: sorted(grupo['empresa'].unique()) for rota, grupo in treino.groupby('rota')}

    # Calcula a mediana de voos por hora para cada origem, dia da semana e hora prevista
    mediana_dia_hora = treino.groupby(['origem', 'dia_semana', 'hora_prevista'])['voos_na_hora'].median()
    voos_na_hora = {
        f'{origem}|{dia}|{hora}': float(valor)
        for (origem, dia, hora), valor in mediana_dia_hora.items()
    }

    # Calcula a mediana de voos por hora para cada origem para os casos em que
    # não há combinações de dia da semana e hora prevista disponíveis, servindo como reserva
    mediana_hora = treino.groupby(['origem', 'hora_prevista'])['voos_na_hora'].median()
    voos_na_hora_reserva = {
        f'{origem}|{hora}': float(valor)
        for (origem, hora), valor in mediana_hora.items()
    }

    # Calcula a taxa de atraso por rota
    taxa_por_rota = {
        rota: round(float(taxa), 4)
        for rota, taxa in treino.groupby('rota')['voos_na_hora'].mean().items()
    }

    # Calcula a taxa global de atraso e grava todas as referências em um arquivo JSON
    referencias = {
        'rotas_validas': rotas_validas,
        'companhias_por_rota': companhias_por_rota,
        'voos_na_hora': voos_na_hora,
        'voos_na_hora_reserva': voos_na_hora_reserva,
        'taxa_por_rota': taxa_por_rota,
        'taxa_global': round(float(treino['atrasado'].mean()), 4)
    }
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    with open(SAIDA, 'w', encoding='utf-8') as f:
        json.dump(referencias, f, ensure_ascii=False, indent=2)

    # Relatório das referências geradas
    log.info('Rotas válidas: %d', len(rotas_validas))
    log.info('Aeroportos de origem: %d', treino['origem'].nunique())
    log.info('Entradas de voos_na_hora (origem, dia, hora): %d', len(voos_na_hora))
    log.info('Entradas da reserva (origem, hora): %d', len(voos_na_hora_reserva))
    log.info('Taxa global do treino: %.4f', referencias['taxa_global'])
    log.info('Referências gravadas em %s', SAIDA)


if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    main()