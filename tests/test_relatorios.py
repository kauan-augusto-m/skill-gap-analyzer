from analisador.comparador import ResultadoAnalise
from analisador.lote import ItemDemandaSkill, ResultadoMercado, ResultadoVagaLote
from analisador.relatorios import (
    formatar_analise_markdown,
    formatar_analise_texto,
    formatar_mercado_markdown,
    formatar_mercado_texto,
)


def _resultado_exemplo() -> ResultadoAnalise:
    return ResultadoAnalise(
        requeridas=("Java", "PostgreSQL", "Spring Boot", "Docker"),
        candidato=("Java", "PostgreSQL", "Git"),
        em_comum=("Java", "PostgreSQL"),
        faltantes=("Spring Boot", "Docker"),
        extras=("Git",),
        nao_reconhecidas=(),
        aderencia=50.0,
        obrigatorias=("Java", "PostgreSQL", "Spring Boot"),
        diferenciais=("Docker",),
        faltantes_obrigatorias=("Spring Boot",),
        faltantes_diferenciais=("Docker",),
        aderencia_obrigatorias=66.7,
        aderencia_diferenciais=0.0,
    )


def test_formatar_analise_texto_e_markdown_destacam_obrigatorias_e_diferenciais():
    resultado = _resultado_exemplo()

    texto = formatar_analise_texto(resultado)
    md = formatar_analise_markdown(resultado)

    assert "50.0%" in texto
    assert "66.7%" in texto
    assert "Spring Boot" in texto
    assert "Docker" in texto

    assert "# Relatório de Análise de Vaga" in md
    assert "**Aderência obrigatória:** 66.7%" in md
    assert "- [ ] Spring Boot" in md


def test_formatar_mercado_texto_e_markdown_geram_plano_estudos():
    resultado_vaga = ResultadoVagaLote("v1.txt", "Vaga 1", _resultado_exemplo())
    demanda_java = ItemDemandaSkill("Java", "Linguagens", 1, 1, 0, 100.0, True)
    gap_spring = ItemDemandaSkill(
        "Spring Boot", "Frameworks e Bibliotecas", 1, 1, 0, 100.0, False
    )
    mercado = ResultadoMercado(
        total_vagas=1,
        habilidades_candidato=("Java", "PostgreSQL", "Git"),
        aderencia_media_geral=50.0,
        aderencia_media_obrigatoria=66.7,
        resultados_vagas=(resultado_vaga,),
        demanda_mercado=(demanda_java, gap_spring),
        plano_estudo=(gap_spring,),
    )

    texto = formatar_mercado_texto(mercado)
    md = formatar_mercado_markdown(mercado)

    assert "Vagas analisadas: 1" in texto
    assert "Spring Boot" in texto
    assert "# Análise de Mercado" in md
    assert "| Spring Boot | Frameworks e Bibliotecas |" in md
    assert "- [ ] **Spring Boot**" in md
