from extrator.dicionario import DicionarioHabilidades
from extrator.extrator import ExtratorHabilidades
from extrator.normalizador import Normalizador


def _criar_extrator(dados: dict[str, list[str]]) -> ExtratorHabilidades:
    normalizador = Normalizador()
    dicionario = DicionarioHabilidades(dados, normalizador)
    return ExtratorHabilidades(dicionario, normalizador)


def test_extrai_multiplas_habilidades_em_ordem_sem_duplicar():
    extrator = _criar_extrator(
        {
            "Python": ["py"],
            "PostgreSQL": ["postgres", "psql"],
            "Docker": [],
        }
    )
    texto = (
        "Buscamos dev Python com experiência em Postgres, Docker e "
        "boas práticas com PostgreSQL."
    )

    assert extrator.extrair(texto) == ["Python", "PostgreSQL", "Docker"]


def test_prioriza_maior_janela_sem_duplicar_subtermo():
    extrator = _criar_extrator(
        {
            "Spring": [],
            "Spring Boot": [],
            "Amazon Web Services": ["aws"],
        }
    )
    texto = "Experiência com Spring Boot, Amazon Web Services e Spring."

    assert extrator.extrair(texto) == [
        "Spring Boot",
        "Amazon Web Services",
        "Spring",
    ]


def test_maior_janela_nao_gera_falso_positivo_quando_subtermo_nao_aparece_sozinho():
    extrator = _criar_extrator(
        {
            "Spring": [],
            "Spring Boot": [],
        }
    )

    assert extrator.extrair("Experiência sólida com Spring Boot.") == ["Spring Boot"]


def test_preserva_termo_com_barra_e_faz_fallback_quando_nao_esta_no_dicionario():
    extrator = _criar_extrator(
        {
            "CI/CD": [],
            "Docker": [],
            "Kubernetes": ["k8s"],
            "Python": [],
            "Go": [],
        }
    )
    texto = "Desejável Docker/Kubernetes, Python/Go e pipelines de CI/CD."

    assert extrator.extrair(texto) == [
        "Docker",
        "Kubernetes",
        "Python",
        "Go",
        "CI/CD",
    ]


def test_extrair_retorna_lista_vazia_para_texto_sem_matches_ou_vazio():
    extrator = _criar_extrator({"Python": []})

    assert extrator.extrair("") == []
    assert extrator.extrair("... , !?") == []
    assert extrator.extrair("Experiência com gestão de projetos ágeis.") == []


def test_extrair_com_dicionario_vazio_retorna_lista_vazia():
    extrator = _criar_extrator({})

    assert extrator.extrair("Python Docker AWS") == []
