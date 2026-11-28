import json
from pathlib import Path

from extrator.dicionario import DicionarioHabilidades
from extrator.normalizador import Normalizador

CAMINHO_CATALOGO_PADRAO = (
    Path(__file__).resolve().parent.parent / "dados" / "skills.json"
)


def carregar_dicionario(
    caminho: Path | str = CAMINHO_CATALOGO_PADRAO,
    normalizador: Normalizador | None = None,
) -> DicionarioHabilidades:
    """Carrega um catálogo JSON de habilidades e constrói um DicionarioHabilidades."""
    caminho_arquivo = Path(caminho)
    if not caminho_arquivo.is_file():
        raise FileNotFoundError(
            f"Arquivo de catálogo não encontrado: {caminho_arquivo}"
        )

    try:
        dados = json.loads(caminho_arquivo.read_text(encoding="utf-8"))
    except json.JSONDecodeError as erro:
        raise ValueError(
            f"JSON inválido no catálogo '{caminho_arquivo}': {erro.msg}"
        ) from erro

    _validar_estrutura_catalogo(dados)
    norm = normalizador if normalizador is not None else Normalizador()
    return DicionarioHabilidades(dados, norm)


def _validar_estrutura_catalogo(dados: object) -> None:
    if not isinstance(dados, dict):
        raise ValueError(
            "O catálogo de habilidades deve ser um objeto JSON (chave -> lista de apelidos)."
        )

    for nome_canonico, apelidos in dados.items():
        if not isinstance(nome_canonico, str) or not isinstance(apelidos, list):
            raise ValueError(
                f"Entrada inválida para '{nome_canonico}': esperado lista de apelidos."
            )
        if not all(isinstance(apelido, str) for apelido in apelidos):
            raise ValueError(
                f"Todos os apelidos de '{nome_canonico}' devem ser strings."
            )
