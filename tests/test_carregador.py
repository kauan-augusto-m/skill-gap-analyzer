import json
from pathlib import Path

import pytest

from extrator.carregador import CAMINHO_CATALOGO_PADRAO, carregar_dicionario


def test_carregar_dicionario_de_json_valido(tmp_path: Path):
    arquivo = tmp_path / "skills.json"
    arquivo.write_text(
        json.dumps({"PostgreSQL": ["postgres", "psql"], "Python": ["py"]}),
        encoding="utf-8",
    )

    dicionario = carregar_dicionario(arquivo)

    assert dicionario.resolver("Postgres") == "PostgreSQL"
    assert dicionario.resolver("py") == "Python"


def test_carregar_dicionario_arquivo_inexistente_levanta_file_not_found(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        carregar_dicionario(tmp_path / "nao_existe.json")


def test_carregar_dicionario_json_invalido_levanta_value_error(tmp_path: Path):
    arquivo = tmp_path / "invalido.json"
    arquivo.write_text("{invalido", encoding="utf-8")

    with pytest.raises(ValueError):
        carregar_dicionario(arquivo)


@pytest.mark.parametrize(
    "conteudo",
    [
        '["Python", "Docker"]',
        '{"Python": "py"}',
        '{"Python": [123]}',
        '{"Linguagens": {"Python": "py"}}',
        '{"Linguagens": {"Python": [123]}}',
        '{"": {"Python": []}}',
    ],
)
def test_carregar_dicionario_estrutura_invalida_levanta_value_error(
    tmp_path: Path, conteudo: str
):
    arquivo = tmp_path / "estrutura_invalida.json"
    arquivo.write_text(conteudo, encoding="utf-8")

    with pytest.raises(ValueError):
        carregar_dicionario(arquivo)


def test_carregar_dicionario_de_json_categorizado(tmp_path: Path):
    arquivo = tmp_path / "skills_cat.json"
    arquivo.write_text(
        json.dumps(
            {
                "Linguagens": {"Python": ["py"]},
                "Bancos de Dados": {"PostgreSQL": ["postgres"]},
            }
        ),
        encoding="utf-8",
    )

    dicionario = carregar_dicionario(arquivo)

    assert dicionario.resolver("py") == "Python"
    assert dicionario.resolver("postgres") == "PostgreSQL"
    assert dicionario.categoria_de("Python") == "Linguagens"
    assert dicionario.categoria_de("PostgreSQL") == "Bancos de Dados"


def test_carregar_dicionario_categorizado_duplicado_levanta_value_error(tmp_path: Path):
    arquivo = tmp_path / "skills_duplicadas.json"
    arquivo.write_text(
        json.dumps(
            {
                "Linguagens": {"Python": []},
                "Outros": {"Python": ["py"]},
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        carregar_dicionario(arquivo)


def test_catalogo_padrao_carrega_sem_conflitos():
    dicionario = carregar_dicionario(CAMINHO_CATALOGO_PADRAO)

    assert dicionario.tamanho_maximo_janela >= 3
    assert dicionario.resolver("aws") == "Amazon Web Services"
    assert dicionario.resolver("postgres") == "PostgreSQL"
    assert dicionario.resolver("k8s") == "Kubernetes"
    assert dicionario.categoria_de("Python") == "Linguagens"
    assert dicionario.categoria_de("Spring Boot") == "Frameworks e Bibliotecas"
    assert dicionario.categoria_de("OOP") == "Conceitos e Arquitetura"
