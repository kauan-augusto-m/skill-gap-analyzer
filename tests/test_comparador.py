from analisador.comparador import AnalisadorGap, ResultadoAnalise
from extrator.dicionario import DicionarioHabilidades
from extrator.extrator import ExtratorHabilidades
from extrator.normalizador import Normalizador


def _criar_analisador() -> AnalisadorGap:
    normalizador = Normalizador()
    dicionario = DicionarioHabilidades(
        {
            "Python": ["py"],
            "PostgreSQL": ["postgres", "psql"],
            "Docker": [],
            "Amazon Web Services": ["aws"],
            "Git": [],
        },
        normalizador,
    )
    extrator = ExtratorHabilidades(dicionario, normalizador)
    return AnalisadorGap(extrator, dicionario)


def test_analisar_match_parcial_com_apelidos_extras_e_faltantes():
    analisador = _criar_analisador()
    vaga = "Requisitos: Python, PostgreSQL, Docker e AWS."
    candidato = ["py", "postgres", "Git"]

    resultado = analisador.analisar(vaga, candidato)

    assert isinstance(resultado, ResultadoAnalise)
    assert resultado.requeridas == (
        "Python",
        "PostgreSQL",
        "Docker",
        "Amazon Web Services",
    )
    assert resultado.candidato == ("Python", "PostgreSQL", "Git")
    assert resultado.em_comum == ("Python", "PostgreSQL")
    assert resultado.faltantes == ("Docker", "Amazon Web Services")
    assert resultado.extras == ("Git",)
    assert resultado.nao_reconhecidas == ()
    assert resultado.aderencia == 50.0


def test_analisar_aderencia_total():
    analisador = _criar_analisador()

    resultado = analisador.analisar(
        "Buscamos pessoa com Python e Docker.", ["Python", "Docker"]
    )

    assert resultado.em_comum == ("Python", "Docker")
    assert resultado.faltantes == ()
    assert resultado.extras == ()
    assert resultado.aderencia == 100.0


def test_analisar_deduplica_habilidades_e_registra_nao_reconhecidas():
    analisador = _criar_analisador()

    resultado = analisador.analisar(
        "Vaga para Python e Docker.",
        ["postgres", "PostgreSQL", "  ", "Elixir", "elixir"],
    )

    assert resultado.candidato == ("PostgreSQL",)
    assert resultado.extras == ("PostgreSQL",)
    assert resultado.nao_reconhecidas == ("Elixir",)
    assert resultado.faltantes == ("Python", "Docker")
    assert resultado.aderencia == 0.0


def test_analisar_vaga_sem_habilidades_detectadas_retorna_zero():
    analisador = _criar_analisador()

    resultado = analisador.analisar("Buscamos boa comunicação.", ["Python"])

    assert resultado.requeridas == ()
    assert resultado.em_comum == ()
    assert resultado.faltantes == ()
    assert resultado.extras == ("Python",)
    assert resultado.aderencia == 0.0


def test_analisar_separa_obrigatorias_e_diferenciais_com_precedencia():
    analisador = _criar_analisador()
    vaga = """
    Requisitos obrigatórios
    - Python
    - PostgreSQL

    Diferenciais
    - Python
    - Docker
    - AWS
    """

    resultado = analisador.analisar(vaga, ["Python", "PostgreSQL"])

    assert resultado.obrigatorias == ("Python", "PostgreSQL")
    assert resultado.diferenciais == ("Docker", "Amazon Web Services")
    assert resultado.faltantes_obrigatorias == ()
    assert resultado.faltantes_diferenciais == ("Docker", "Amazon Web Services")
    assert resultado.faltantes == ("Docker", "Amazon Web Services")
    assert resultado.aderencia_obrigatorias == 100.0
    assert resultado.aderencia_diferenciais == 0.0
    assert resultado.aderencia == 50.0


def test_analisar_prioriza_faltantes_obrigatorias_antes_de_diferenciais():
    analisador = _criar_analisador()
    vaga = """
    Diferenciais
    - AWS

    Requisitos obrigatórios
    - Python
    - Docker
    """

    resultado = analisador.analisar(vaga, ["Python"])

    assert resultado.faltantes_obrigatorias == ("Docker",)
    assert resultado.faltantes_diferenciais == ("Amazon Web Services",)
    assert resultado.faltantes == ("Docker", "Amazon Web Services")
    assert resultado.aderencia_obrigatorias == 50.0
    assert resultado.aderencia_diferenciais == 0.0
