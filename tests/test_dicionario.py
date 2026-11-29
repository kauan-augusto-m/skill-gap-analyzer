import pytest

from extrator.dicionario import DicionarioHabilidades
from extrator.normalizador import Normalizador


def test_resolver_apelido():
    dados = {
        "PostgreSQL": ["postgres", "psql"],
    }
    dicionario = DicionarioHabilidades(dados, Normalizador())

    assert dicionario.resolver("postgres") == "PostgreSQL"


def test_tamanho_maximo_janela_conta_canonico():
    dados = {
        "Amazon Web Services": ["aws"],
        "Java": [],
    }
    dicionario = DicionarioHabilidades(dados, Normalizador())

    assert dicionario.tamanho_maximo_janela == 3


def test_conflito_entre_habilidades_levanta_value_error():
    dados = {
        "A": ["x"],
        "B": ["x"],
    }

    with pytest.raises(ValueError):
        DicionarioHabilidades(dados, Normalizador())


def test_resolver_normaliza_termo_por_padrao():
    dados = {
        "PostgreSQL": ["postgres", "psql"],
    }
    dicionario = DicionarioHabilidades(dados, Normalizador())

    assert dicionario.resolver("Postgres") == "PostgreSQL"
    assert dicionario.resolver("PostgreSQL,") == "PostgreSQL"
    assert dicionario.resolver("  PSQL ") == "PostgreSQL"


def test_resolver_sem_normalizar_exige_termo_normalizado():
    dados = {
        "PostgreSQL": ["postgres"],
    }
    dicionario = DicionarioHabilidades(dados, Normalizador())

    assert dicionario.resolver("Postgres", normalizar=False) is None
    assert dicionario.resolver("postgres", normalizar=False) == "PostgreSQL"


def test_resolver_termo_inexistente_ou_vazio_retorna_none():
    dicionario = DicionarioHabilidades({"Python": ["py"]}, Normalizador())

    assert dicionario.resolver("Ruby") is None
    assert dicionario.resolver("...") is None
    assert dicionario.resolver("") is None


def test_apelidos_equivalentes_na_mesma_habilidade_nao_geram_conflito():
    dados = {
        "PostgreSQL": ["postgres", "Postgres", "POSTGRES"],
    }
    dicionario = DicionarioHabilidades(dados, Normalizador())

    assert dicionario.resolver("postgres") == "PostgreSQL"


@pytest.mark.parametrize("dados_invalidos", [{"": ["x"]}, {"...": ["x"]}])
def test_nome_canonico_invalido_levanta_value_error(dados_invalidos):
    with pytest.raises(ValueError):
        DicionarioHabilidades(dados_invalidos, Normalizador())


def test_dicionario_vazio_tem_janela_zero():
    dicionario = DicionarioHabilidades({}, Normalizador())

    assert dicionario.tamanho_maximo_janela == 0


def test_categoria_de_retorna_categoria_quando_informada():
    dicionario = DicionarioHabilidades(
        {"Python": ["py"], "Docker": []},
        Normalizador(),
        categorias={"Python": "Linguagens"},
    )

    assert dicionario.categoria_de("Python") == "Linguagens"
    assert dicionario.categoria_de("Docker") is None
    assert dicionario.categoria_de("Inexistente") is None


def test_habilidades_por_categoria_agrupa_canonicos():
    dicionario = DicionarioHabilidades(
        {"Python": ["py"], "Java": [], "Docker": []},
        Normalizador(),
        categorias={"Python": "Linguagens", "Java": "Linguagens"},
    )

    agrupado = dicionario.habilidades_por_categoria()

    assert agrupado == {
        "Linguagens": ["Python", "Java"],
        "Geral": ["Docker"],
    }
