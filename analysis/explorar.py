from pathlib import Path
import duckdb
import matplotlib.pyplot as plt

RAIZ = Path(__file__).resolve().parent.parent
PARQUET = (RAIZ / 'data' / 'processed' / 'voos_selecionados.parquet').as_posix()
FIGURAS = RAIZ / 'docs' / 'figuras'
DIAS = {1: 'Seg', 2: 'Ter', 3: 'Qua', 4: 'Qui', 5: 'Sex', 6: 'Sab', 7: 'Dom'}

# Calcula a porcentagem de atrasados separando por variável (hora_prevista, dia_semana, etc.)
# Considera apenas as contagens maiores ou iguais a 1000 para fins de relevância estatística
def taxa_por(coluna: str):
    return duckdb.sql(f"""
        SELECT {coluna} AS grupo, count(*) AS voos,
               round(avg(atrasado) * 100, 1) AS pct_atrasados
        FROM '{PARQUET}'
        WHERE conjunto = 'treino'
        GROUP BY {coluna} 
        HAVING count(*) >= 1000
        ORDER BY {coluna}
    """).df()

# Elabora o gráfico a partir da tabela gerada por taxa_por 
def grafico_barras(df, titulo: str, arquivo: str, media: float) -> None:
    FIGURAS.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(df['grupo'].astype(str), df['pct_atrasados'])
    ax.axhline(media, linestyle='--', color='gray', label=f'Média do treino ({media:.1f}%)')

    ax.set_title(titulo)
    ax.set_xlabel('Grupo')
    ax.set_ylabel('Porcentagem de voos atrasados (> 15 min)')
    ax.legend()
    ax.tick_params(axis='x', rotation=45)

    fig.tight_layout()
    fig.savefig(FIGURAS / arquivo, dpi=150)
    plt.close(fig)

if __name__ == '__main__':
    # Calcula a média para ser inserida nos gráficos
    media = duckdb.sql(f"""
        SELECT avg(atrasado) * 100 FROM '{PARQUET}' WHERE conjunto = 'treino'
        """).fetchall()[0][0]
    # Gera as tabelas e respectivos gráficos
    for coluna in ['hora_prevista', 'dia_semana', 'mes', 'empresa', 'origem']:
        df = taxa_por(coluna)
        if coluna == 'dia_semana': # transforma dias da semana de números para nomes
            df['grupo'] = df['grupo'].map(DIAS)
        print(df.to_string(index=False))
        grafico_barras(df, f'Taxa de atraso por {coluna} (treino, 2023)',
                       f'taxa_{coluna}.png', media)