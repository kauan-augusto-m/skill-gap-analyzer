import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from analisador.comparador import AnalisadorGap, ResultadoAnalise
from extrator.carregador import CAMINHO_CATALOGO_PADRAO, carregar_dicionario
from extrator.extrator import ExtratorHabilidades
from extrator.normalizador import Normalizador


def main(argv: Sequence[str] | None = None) -> int:
    """Ponto de entrada da CLI do skill-gap-analyzer."""
    parser = _criar_parser()
    args = parser.parse_args(argv)

    if args.perfil is None and args.skills is None:
        parser.error("Informe --perfil ou --skills com suas habilidades.")

    try:
        texto_vaga = _ler_texto_vaga(args.vaga)
        habilidades_candidato = _coletar_habilidades_candidato(
            args.perfil, args.skills
        )
        normalizador = Normalizador()
        dicionario = carregar_dicionario(args.dicionario, normalizador)
        extrator = ExtratorHabilidades(dicionario, normalizador)
        analisador = AnalisadorGap(extrator, dicionario)
        resultado = analisador.analisar(texto_vaga, habilidades_candidato)
    except (FileNotFoundError, ValueError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(asdict(resultado), ensure_ascii=False, indent=2))
    else:
        print(_formatar_relatorio(resultado))

    return 0


def _criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="skill-gap",
        description="Compara uma vaga com as suas habilidades e mostra o que falta aprender.",
    )
    parser.add_argument(
        "--vaga",
        required=True,
        help="Caminho para o arquivo da vaga (.txt/.md) ou '-' para ler da entrada padrão.",
    )
    parser.add_argument(
        "--perfil",
        type=Path,
        default=None,
        help="Arquivo .json ou .txt com as suas habilidades.",
    )
    parser.add_argument(
        "--skills",
        default=None,
        help="Lista de habilidades separadas por vírgula ou ponto e vírgula.",
    )
    parser.add_argument(
        "--dicionario",
        type=Path,
        default=CAMINHO_CATALOGO_PADRAO,
        help="Caminho para um catálogo JSON de habilidades customizado.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Exibe o resultado em formato JSON.",
    )
    return parser


def _ler_texto_vaga(origem: str) -> str:
    if origem == "-":
        return sys.stdin.read()

    caminho = Path(origem)
    if not caminho.is_file():
        raise FileNotFoundError(f"Arquivo de vaga não encontrado: {caminho}")
    return caminho.read_text(encoding="utf-8")


def _coletar_habilidades_candidato(
    caminho_perfil: Path | None, skills_inline: str | None
) -> list[str]:
    habilidades: list[str] = []
    if caminho_perfil is not None:
        habilidades.extend(_carregar_habilidades_perfil(caminho_perfil))
    if skills_inline is not None:
        habilidades.extend(_quebrar_lista_skills(skills_inline))
    return habilidades


def _carregar_habilidades_perfil(caminho: Path) -> list[str]:
    if not caminho.is_file():
        raise FileNotFoundError(f"Arquivo de perfil não encontrado: {caminho}")

    conteudo = caminho.read_text(encoding="utf-8")
    if caminho.suffix.lower() == ".json":
        try:
            dados = json.loads(conteudo)
        except json.JSONDecodeError as erro:
            raise ValueError(
                f"JSON inválido no perfil '{caminho}': {erro.msg}"
            ) from erro

        if isinstance(dados, dict) and "habilidades" in dados:
            dados = dados["habilidades"]

        if not isinstance(dados, list) or not all(
            isinstance(item, str) for item in dados
        ):
            raise ValueError(
                "O perfil JSON deve ser uma lista de strings ou um objeto com a chave 'habilidades'."
            )
        return dados

    return _quebrar_lista_skills(conteudo)


def _quebrar_lista_skills(texto: str) -> list[str]:
    texto_padronizado = texto.replace(";", "\n").replace(",", "\n")
    return [linha.strip() for linha in texto_padronizado.splitlines() if linha.strip()]


def _formatar_relatorio(resultado: ResultadoAnalise) -> str:
    linhas = [
        f"Aderência à vaga: {resultado.aderencia:.1f}%",
        "",
        f"Exigidas pela vaga ({len(resultado.requeridas)}): {_formatar_lista(resultado.requeridas)}",
        f"Em comum ({len(resultado.em_comum)}): {_formatar_lista(resultado.em_comum)}",
        f"Falta aprender ({len(resultado.faltantes)}): {_formatar_lista(resultado.faltantes)}",
        f"Extras do seu perfil ({len(resultado.extras)}): {_formatar_lista(resultado.extras)}",
    ]
    if resultado.nao_reconhecidas:
        linhas.append(
            f"Não reconhecidas no catálogo ({len(resultado.nao_reconhecidas)}): "
            f"{_formatar_lista(resultado.nao_reconhecidas)}"
        )
    return "\n".join(linhas)


def _formatar_lista(itens: Sequence[str]) -> str:
    return ", ".join(itens) if itens else "nenhuma"


if __name__ == "__main__":
    raise SystemExit(main())
