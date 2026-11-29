import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from analisador.comparador import AnalisadorGap, ResultadoAnalise
from analisador.lote import (
    AnalisadorMercado,
    ResultadoMercado,
    carregar_vagas_diretorio,
)
from analisador.relatorios import (
    formatar_analise_markdown,
    formatar_analise_texto,
    formatar_mercado_markdown,
    formatar_mercado_texto,
)
from extrator.carregador import CAMINHO_CATALOGO_PADRAO, carregar_dicionario
from extrator.extrator import ExtratorHabilidades
from extrator.leitor_pdf import extrair_texto_pdf
from extrator.normalizador import Normalizador


def main(argv: Sequence[str] | None = None) -> int:
    """Ponto de entrada da CLI do skill-gap-analyzer."""
    parser = _criar_parser()
    args = parser.parse_args(argv)

    if args.curriculo is None and args.perfil is None and args.skills is None:
        parser.error("Informe --curriculo, --perfil ou --skills com suas habilidades.")

    formato = "json" if args.json else args.formato

    try:
        normalizador = Normalizador()
        dicionario = carregar_dicionario(args.dicionario, normalizador)
        extrator = ExtratorHabilidades(dicionario, normalizador)
        habilidades_candidato = _coletar_habilidades_candidato(
            args.curriculo, args.perfil, args.skills, extrator
        )
        analisador = AnalisadorGap(extrator, dicionario)

        if args.vagas is not None:
            vagas = carregar_vagas_diretorio(args.vagas)
            mercado = AnalisadorMercado(analisador, dicionario)
            resultado_mercado = mercado.analisar_lote(vagas, habilidades_candidato)
            conteudo_saida = _renderizar_mercado(resultado_mercado, formato)
        else:
            texto_vaga = _ler_texto_vaga(args.vaga)
            resultado = analisador.analisar(texto_vaga, habilidades_candidato)
            conteudo_saida = _renderizar_vaga(resultado, formato)

        if args.saida is not None:
            args.saida.parent.mkdir(parents=True, exist_ok=True)
            args.saida.write_text(conteudo_saida, encoding="utf-8")
            print(f"Relatório salvo em: {args.saida}")
        else:
            print(conteudo_saida)
    except (FileNotFoundError, ValueError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1

    return 0


def _criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="skill-gap",
        description="Compara vagas com as suas habilidades e gera plano de estudo priorizado.",
    )
    grupo_vagas = parser.add_mutually_exclusive_group(required=True)
    grupo_vagas.add_argument(
        "--vaga",
        help="Caminho para o arquivo da vaga (.txt/.md) ou '-' para ler da entrada padrão.",
    )
    grupo_vagas.add_argument(
        "--vagas",
        type=Path,
        help="Pasta contendo arquivos de vagas (.txt/.md) para análise de mercado em lote.",
    )

    parser.add_argument(
        "--curriculo",
        type=Path,
        default=None,
        help="Arquivo de currículo (.pdf, .txt ou .md) para extrair habilidades automaticamente.",
    )
    parser.add_argument(
        "--perfil",
        type=Path,
        default=None,
        help="Arquivo .json ou .txt com a lista explícita das suas habilidades.",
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
        "--formato",
        choices=("texto", "md", "json"),
        default="texto",
        help="Formato de saída do relatório (padrão: texto).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Atalho para --formato json.",
    )
    parser.add_argument(
        "--saida",
        type=Path,
        default=None,
        help="Caminho de arquivo para salvar o relatório gerado.",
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
    caminho_curriculo: Path | None,
    caminho_perfil: Path | None,
    skills_inline: str | None,
    extrator: ExtratorHabilidades,
) -> list[str]:
    habilidades: list[str] = []
    if caminho_curriculo is not None:
        habilidades.extend(_extrair_habilidades_curriculo(caminho_curriculo, extrator))
    if caminho_perfil is not None:
        habilidades.extend(_carregar_habilidades_perfil(caminho_perfil))
    if skills_inline is not None:
        habilidades.extend(_quebrar_lista_skills(skills_inline))
    return habilidades


def _extrair_habilidades_curriculo(
    caminho: Path, extrator: ExtratorHabilidades
) -> list[str]:
    if not caminho.is_file():
        raise FileNotFoundError(f"Arquivo de currículo não encontrado: {caminho}")

    extensao = caminho.suffix.lower()
    if extensao == ".pdf":
        texto = extrair_texto_pdf(caminho)
    elif extensao in {".txt", ".md"}:
        texto = caminho.read_text(encoding="utf-8")
    else:
        raise ValueError(
            f"Formato de currículo não suportado: '{caminho.name}'. Use .pdf, .txt ou .md."
        )
    return extrator.extrair(texto)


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


def _renderizar_vaga(resultado: ResultadoAnalise, formato: str) -> str:
    if formato == "json":
        return json.dumps(asdict(resultado), ensure_ascii=False, indent=2)
    if formato == "md":
        return formatar_analise_markdown(resultado)
    return formatar_analise_texto(resultado)


def _renderizar_mercado(mercado: ResultadoMercado, formato: str) -> str:
    if formato == "json":
        return json.dumps(asdict(mercado), ensure_ascii=False, indent=2)
    if formato == "md":
        return formatar_mercado_markdown(mercado)
    return formatar_mercado_texto(mercado)


if __name__ == "__main__":
    raise SystemExit(main())
