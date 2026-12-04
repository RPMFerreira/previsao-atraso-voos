from fastapi.testclient import TestClient

from src.api import app

cliente = TestClient(app)

VALIDA = {'origem': 'SBBE', 'destino': 'SBBR', 'empresa': 'GLO',
          'data_hora': '2026-12-02T09:00:00'}


def test_saude():
    r = cliente.get('/saude')
    assert r.status_code == 200
    assert r.json() == {'status': 'ok'}

# Testa se a previsão e a taxa histórica são fracionários entre 0 e 1, e se a rota é válida.
def test_previsao_valida():
    r = cliente.post('/previsao', json=VALIDA)
    assert r.status_code == 200
    p = r.json()['probabilidade_atraso']
    assert 0 <= p <= 1
    assert 0 <= r.json()['taxa_historica_rota'] <= 1

# Testa se retorna 404 para uma rota inexistente.
def test_rota_inexistente():
    r = cliente.post('/previsao', json={**VALIDA, 'origem': 'SBXX'})
    assert r.status_code == 404

# Testa se retorna 422 para uma companhia aérea inválida para a rota.
def test_companhia_invalida():
    r = cliente.post('/previsao', json={**VALIDA, 'empresa': 'XX'})
    assert r.status_code == 422

# Testa se a API é case insensitive para origem, destino e empresa.
def test_minusculo():
    r1 = cliente.post('/previsao', json=VALIDA)
    r2 = cliente.post('/previsao', json={**VALIDA, 'origem': 'sbbe',
                                          'destino': 'sbbr', 'empresa': 'glo'})
    assert r2.status_code == 200
    assert r2.json()['probabilidade_atraso'] == r1.json()['probabilidade_atraso']

# Testa se a API retorna uma previsão maior para 18h do que para 6h,
# dado que a taxa histórica de atraso é maior no período da tarde.
def test_horarios_diferentes():
    r1 = cliente.post('/previsao', json={**VALIDA, 'data_hora': '2026-12-02T06:00:00'})
    r2 = cliente.post('/previsao', json={**VALIDA, 'data_hora': '2026-12-02T18:00:00'})
    assert r1.status_code == 200
    assert r2.status_code == 200
    p1 = r1.json()['probabilidade_atraso']
    p2 = r2.json()['probabilidade_atraso']
    assert p1 < p2

# Testa o retorno das estatísticas de uma rota válida.
def test_estatisticas_rota_valida():
    r = cliente.get('/rotas/SBBE/SBBR/estatisticas')
    assert r.status_code == 200
    j = r.json()
    assert j['rota'] == 'SBBE-SBBR'
    assert 'taxa_historica' in j
    assert 'companhias' in j
    assert 'aviso' in j
    assert 0 <= j['taxa_historica'] <= 1

# Testa o retorno de 404 para uma rota inexistente.
def test_estatisticas_rota_inexistente():
    r = cliente.get('/rotas/SBXX/SBBR/estatisticas')
    assert r.status_code == 404

# Testa se a API retorna 422 para uma data/hora sem histórico de voos.
def test_horario_sem_historico():
    r = cliente.post('/previsao', json={**VALIDA, 'data_hora': '2026-12-02T03:00:00'})
    assert r.status_code == 422

# Testa se a API retorna 503 quando não há banco de dados configurado.
def test_historico_sem_banco():
    r = cliente.get('/previsoes')
    assert r.status_code == 503