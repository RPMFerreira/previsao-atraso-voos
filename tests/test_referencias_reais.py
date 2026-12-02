import json
from pathlib import Path

import pytest

REF_REAL = Path(__file__).resolve().parent.parent / 'models' / 'referencias.json'


@pytest.mark.skipif(not REF_REAL.exists(),
                    reason='referências reais não existem (ambiente sem os dados)')
def test_taxas_reais_entre_0_e_1():
    with open(REF_REAL, encoding='utf-8') as f:
        ref = json.load(f)
    assert all(0 <= t <= 1 for t in ref['taxa_por_rota'].values())
    assert len(ref['rotas_validas']) == 148