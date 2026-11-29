import unicodedata
from dataclasses import dataclass

CABECALHOS_OBRIGATORIOS = frozenset(
    {
        "requisitos",
        "requisitos obrigatorios",
        "requisitos minimos",
        "requisitos basicos",
        "qualificacoes",
        "qualificacoes obrigatorias",
        "qualificacoes necessarias",
        "o que esperamos",
        "o que voce precisa ter",
        "voce precisa ter",
        "conhecimentos necessarios",
        "responsabilidades",
        "atividades",
        "sobre a vaga",
        "descricao da vaga",
    }
)

CABECALHOS_DIFERENCIAIS = frozenset(
    {
        "diferenciais",
        "diferencial",
        "desejavel",
        "desejaveis",
        "requisitos desejaveis",
        "qualificacoes desejaveis",
        "sera um diferencial",
        "sera considerado diferencial",
        "pontos extras",
        "plus",
        "nice to have",
        "bonus",
        "o que seria legal",
    }
)

CABECALHOS_IGNORADOS = frozenset(
    {
        "beneficios",
        "o que oferecemos",
        "sobre a empresa",
        "quem somos",
        "etapas do processo",
        "processo seletivo",
        "como se candidatar",
        "remuneracao",
        "salario",
    }
)


@dataclass(frozen=True)
class SecoesVaga:
    """Segmentos classificados de uma descrição de vaga."""

    obrigatorias: str
    diferenciais: str
    ignoradas: str


def separar_secoes_vaga(texto: str) -> SecoesVaga:
    """Separa o texto da vaga em obrigatórias, diferenciais e seções ignoradas."""
    blocos: dict[str, list[str]] = {
        "obrigatorias": [],
        "diferenciais": [],
        "ignoradas": [],
    }
    secao_atual = "obrigatorias"

    for linha in texto.splitlines():
        nova_secao, restante = _identificar_cabecalho(linha)
        if nova_secao is not None:
            secao_atual = nova_secao
            if restante:
                blocos[secao_atual].append(restante)
            continue

        if linha.strip():
            blocos[secao_atual].append(linha)

    return SecoesVaga(
        obrigatorias="\n".join(blocos["obrigatorias"]),
        diferenciais="\n".join(blocos["diferenciais"]),
        ignoradas="\n".join(blocos["ignoradas"]),
    )


def _identificar_cabecalho(linha: str) -> tuple[str | None, str]:
    limpa = linha.strip().lstrip("#*-_•▪ ").rstrip()
    if not limpa:
        return None, ""

    if ":" in limpa:
        possivel_titulo, restante = limpa.split(":", 1)
        secao = _classificar_titulo(_normalizar_titulo(possivel_titulo))
        if secao is not None:
            return secao, restante.strip()

    secao = _classificar_titulo(_normalizar_titulo(limpa))
    return secao, ""


def _classificar_titulo(titulo_normalizado: str) -> str | None:
    if titulo_normalizado in CABECALHOS_DIFERENCIAIS:
        return "diferenciais"
    if titulo_normalizado in CABECALHOS_OBRIGATORIOS:
        return "obrigatorias"
    if titulo_normalizado in CABECALHOS_IGNORADOS:
        return "ignoradas"
    return None


def _normalizar_titulo(titulo: str) -> str:
    nfd = unicodedata.normalize("NFD", titulo)
    sem_acentos = "".join(c for c in nfd if unicodedata.combining(c) == 0)
    limpo = sem_acentos.lower().strip(" .:-*_#")
    return " ".join(limpo.split())
