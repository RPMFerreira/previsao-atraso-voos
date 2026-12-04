import logging
import os

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()
log = logging.getLogger(__name__)

SQL_CRIAR = """
CREATE TABLE IF NOT EXISTS previsoes (
    id                  BIGSERIAL PRIMARY KEY,
    criado_em           TIMESTAMPTZ NOT NULL DEFAULT now(),
    origem              TEXT NOT NULL,
    destino             TEXT NOT NULL,
    empresa             TEXT NOT NULL,
    data_hora_partida   TIMESTAMP NOT NULL,
    probabilidade       NUMERIC(5,4) NOT NULL CHECK (probabilidade BETWEEN 0 AND 1),
    taxa_historica_rota NUMERIC(5,4) NOT NULL CHECK (taxa_historica_rota BETWEEN 0 AND 1),
    voos_na_hora_usado  NUMERIC(8,2) NOT NULL,
    versao_modelo       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_previsoes_rota ON previsoes (origem, destino);
CREATE INDEX IF NOT EXISTS idx_previsoes_criado_em ON previsoes (criado_em);
"""


def conectar() -> psycopg.Connection:
    url = os.environ.get('DATABASE_URL')
    if not url:
        raise RuntimeError('DATABASE_URL não definida')
    return psycopg.connect(url, row_factory=dict_row, connect_timeout=10)


def criar_tabelas() -> None:
    with conectar() as con:
        con.execute(SQL_CRIAR)
    log.info('Tabelas verificadas/criadas')


def registrar_previsao(origem, destino, empresa, data_hora, probabilidade,
                       taxa_rota, voos_na_hora, versao) -> None:
    with conectar() as con:
        con.execute(
            """
            INSERT INTO previsoes (
                origem, destino, empresa, data_hora_partida, probabilidade,
                taxa_historica_rota, voos_na_hora_usado, versao_modelo
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (origem, destino, empresa, data_hora, probabilidade, taxa_rota, voos_na_hora, versao)
        )


def listar_previsoes(limite: int = 20) -> list[dict]:
    with conectar() as con:
        return con.execute(
            "SELECT * FROM previsoes ORDER BY criado_em DESC LIMIT %s",
            (limite,)
        ).fetchall()


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    criar_tabelas()