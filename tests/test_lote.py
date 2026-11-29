from pathlib import Path

import pytest

from analisador.comparador import AnalisadorGap
from analisador.lote import (
    AnalisadorMercado,
    ResultadoMercado,
    VagaEntrada,
    carregar_vagas_diretorio,
)
from extrator.dicionario import DicionarioHabilidades
from extrator.extrator import ExtratorHabilidades
from extrator.normalizador import Normalizador


def _criar_analisador_mercado() -> AnalisadorMercado:
    normalizador = Normalizador()
    dicionario = DicionarioHabilidades(
        {
            "Java": [],
            "Spring Boot": [],
            "Docker": [],
            "PostgreSQL": ["postgres"],
            "Amazon Web Services": ["aws"],
        },
        normalizador,
        categorias={
            "Java": "Linguagens",
            "Spring Boot": "Frameworks e Bibliotecas",
            "Docker": "Cloud e DevOps",
            "PostgreSQL": "Bancos de Dados",
            "Amazon Web Services": "Cloud e DevOps",
        },
    )
    extrator = ExtratorHabilidades(dicionario, normalizador)
    analisador_gap = AnalisadorGap(extrator, dicionario)
    return AnalisadorMercado(analisador_gap, dicionario)


def test_carregar_vagas_diretorio_le_txt_e_md_ordenados(tmp_path: Path):
    (tmp_path / "b_vaga.md").write_text("Java e Docker", encoding="utf-8")
    (tmp_path / "a_vaga.txt").write_text("Java e SQL", encoding="utf-8")
    (tmp_path / "ignorar.json").write_text("{}", encoding="utf-8")

    vagas = carregar_vagas_diretorio(tmp_path)

    assert [v.identificador for v in vagas] == ["a_vaga.txt", "b_vaga.md"]
    assert [v.titulo for v in vagas] == ["a_vaga", "b_vaga"]
    assert vagas[0].origem == "arquivo"


def test_carregar_vagas_diretorio_inexistente_ou_vazio(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        carregar_vagas_diretorio(tmp_path / "nao_existe")

    pasta_vazia = tmp_path / "vazia"
    pasta_vazia.mkdir()
    with pytest.raises(ValueError):
        carregar_vagas_diretorio(pasta_vazia)


def test_analisar_lote_calcula_medias_e_prioriza_plano_de_estudo():
    mercado = _criar_analisador_mercado()
    vagas = [
        VagaEntrada(
            "v1",
            "Vaga Java 1",
            "Requisitos obrigatórios\n- Java\n- Spring Boot\nDiferenciais\n- AWS",
        ),
        VagaEntrada(
            "v2",
            "Vaga Java 2",
            "Requisitos obrigatórios\n- Java\n- Spring Boot\n- Docker\nDiferenciais\n- AWS",
        ),
        VagaEntrada(
            "v3",
            "Vaga Java 3",
            "Requisitos obrigatórios\n- Java\n- PostgreSQL\nDiferenciais\n- Docker",
        ),
    ]

    resultado = mercado.analisar_lote(vagas, ["Java", "postgres"])

    assert isinstance(resultado, ResultadoMercado)
    assert resultado.total_vagas == 3
    assert resultado.habilidades_candidato == ("Java", "PostgreSQL")
    assert resultado.aderencia_media_geral == 41.7
    assert resultado.aderencia_media_obrigatoria == 61.1

    plano = [item.habilidade for item in resultado.plano_estudo]
    assert plano == ["Spring Boot", "Docker", "Amazon Web Services"]
    assert resultado.plano_estudo[0].ocorrencias_obrigatoria == 2
    assert resultado.plano_estudo[0].categoria == "Frameworks e Bibliotecas"
    assert resultado.plano_estudo[1].ocorrencias_total == 2
    assert resultado.plano_estudo[1].ocorrencias_obrigatoria == 1


def test_analisar_lote_sem_vagas_levanta_value_error():
    mercado = _criar_analisador_mercado()

    with pytest.raises(ValueError):
        mercado.analisar_lote([], ["Java"])
