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
    """Carrega um catálogo JSON (plano ou categorizado) e constrói um DicionarioHabilidades."""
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

    habilidades, categorias = _extrair_estrutura_catalogo(dados)
    norm = normalizador if normalizador is not None else Normalizador()
    return DicionarioHabilidades(habilidades, norm, categorias=categorias)


def _extrair_estrutura_catalogo(
    dados: object,
) -> tuple[dict[str, list[str]], dict[str, str]]:
    if not isinstance(dados, dict):
        raise ValueError(
            "O catálogo de habilidades deve ser um objeto JSON."
        )

    if not dados:
        return {}, {}

    valores = list(dados.values())
    if all(isinstance(v, list) for v in valores):
        _validar_bloco_habilidades(dados)
        return dict(dados), {}

    if all(isinstance(v, dict) for v in valores):
        return _achatar_catalogo_categorizado(dados)

    raise ValueError(
        "Formato de catálogo inválido: use 'skill -> apelidos' ou 'categoria -> {skill -> apelidos}'."
    )


def _achatar_catalogo_categorizado(
    dados: dict[object, object],
) -> tuple[dict[str, list[str]], dict[str, str]]:
    habilidades: dict[str, list[str]] = {}
    categorias: dict[str, str] = {}

    for categoria, bloco in dados.items():
        if not isinstance(categoria, str) or not categoria.strip():
            raise ValueError(f"Nome de categoria inválido: {categoria!r}")
        if not isinstance(bloco, dict):
            raise ValueError(
                f"A categoria '{categoria}' deve mapear habilidades para listas de apelidos."
            )
        _validar_bloco_habilidades(bloco)

        for nome_canonico, apelidos in bloco.items():
            if nome_canonico in habilidades:
                raise ValueError(
                    f"Habilidade '{nome_canonico}' duplicada entre as categorias "
                    f"'{categorias[nome_canonico]}' e '{categoria}'."
                )
            habilidades[nome_canonico] = apelidos
            categorias[nome_canonico] = categoria

    return habilidades, categorias


def _validar_bloco_habilidades(bloco: dict[object, object]) -> None:
    for nome_canonico, apelidos in bloco.items():
        if not isinstance(nome_canonico, str) or not isinstance(apelidos, list):
            raise ValueError(
                f"Entrada inválida para '{nome_canonico}': esperado lista de apelidos."
            )
        if not all(isinstance(apelido, str) for apelido in apelidos):
            raise ValueError(
                f"Todos os apelidos de '{nome_canonico}' devem ser strings."
            )
