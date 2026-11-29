from analisador.secoes import SecoesVaga, separar_secoes_vaga


def test_separa_obrigatorios_diferenciais_e_beneficios():
    texto = """
    Sobre a vaga
    Desenvolvimento de APIs em Java.

    Requisitos obrigatórios
    - Java e SQL
    - Git

    Diferenciais
    - Docker
    - AWS

    Benefícios
    - Vale refeição
    """

    secoes = separar_secoes_vaga(texto)

    assert isinstance(secoes, SecoesVaga)
    assert "Java e SQL" in secoes.obrigatorias
    assert "Docker" in secoes.diferenciais
    assert "AWS" in secoes.diferenciais
    assert "Docker" not in secoes.obrigatorias
    assert "Vale refeição" in secoes.ignoradas
    assert "Vale refeição" not in secoes.diferenciais


def test_separa_cabecalho_markdown_e_conteudo_inline_com_dois_pontos():
    texto = """
    ## Requisitos: Python e PostgreSQL
    ### Diferenciais: Redis e CI/CD
    """

    secoes = separar_secoes_vaga(texto)

    assert "Python e PostgreSQL" in secoes.obrigatorias
    assert "Redis e CI/CD" in secoes.diferenciais


def test_texto_sem_cabecalhos_vai_para_obrigatorias():
    texto = "Buscamos dev Python com Docker e PostgreSQL."

    secoes = separar_secoes_vaga(texto)

    assert secoes.obrigatorias.strip() == texto
    assert secoes.diferenciais == ""
    assert secoes.ignoradas == ""
