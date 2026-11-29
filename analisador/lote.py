from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from analisador.comparador import AnalisadorGap, ResultadoAnalise
from extrator.dicionario import DicionarioHabilidades

EXTENSOES_VAGA_SUPORTADAS = frozenset({".txt", ".md"})


@dataclass(frozen=True)
class VagaEntrada:
    """Representa uma vaga carregada de arquivo ou fonte externa futura."""

    identificador: str
    titulo: str
    texto: str
    origem: str = "arquivo"


@dataclass(frozen=True)
class ItemDemandaSkill:
    """Estatística de demanda de uma habilidade no conjunto de vagas analisadas."""

    habilidade: str
    categoria: str
    ocorrencias_total: int
    ocorrencias_obrigatoria: int
    ocorrencias_diferencial: int
    percentual_vagas: float
    candidato_possui: bool


@dataclass(frozen=True)
class ResultadoVagaLote:
    """Resultado individual de uma vaga dentro da análise em lote."""

    identificador: str
    titulo: str
    resultado: ResultadoAnalise


@dataclass(frozen=True)
class ResultadoMercado:
    """Resultado consolidado da análise de mercado em lote."""

    total_vagas: int
    habilidades_candidato: tuple[str, ...]
    aderencia_media_geral: float
    aderencia_media_obrigatoria: float
    resultados_vagas: tuple[ResultadoVagaLote, ...]
    demanda_mercado: tuple[ItemDemandaSkill, ...]
    plano_estudo: tuple[ItemDemandaSkill, ...]


def carregar_vagas_diretorio(diretorio: Path | str) -> list[VagaEntrada]:
    """Lê arquivos .txt e .md de um diretório como objetos VagaEntrada."""
    pasta = Path(diretorio)
    if not pasta.is_dir():
        raise FileNotFoundError(f"Diretório de vagas não encontrado: {pasta}")

    arquivos = sorted(
        caminho
        for caminho in pasta.iterdir()
        if caminho.is_file()
        and caminho.suffix.lower() in EXTENSOES_VAGA_SUPORTADAS
    )
    if not arquivos:
        raise ValueError(
            f"Nenhum arquivo de vaga (.txt ou .md) encontrado em: {pasta}"
        )

    return [
        VagaEntrada(
            identificador=arquivo.name,
            titulo=arquivo.stem,
            texto=arquivo.read_text(encoding="utf-8"),
            origem="arquivo",
        )
        for arquivo in arquivos
    ]


class AnalisadorMercado:
    """Agrega resultados de várias vagas e gera ranking de lacunas prioritárias."""

    def __init__(
        self,
        analisador_gap: AnalisadorGap,
        dicionario: DicionarioHabilidades,
    ) -> None:
        self._analisador_gap = analisador_gap
        self._dicionario = dicionario

    def analisar_lote(
        self,
        vagas: Sequence[VagaEntrada],
        habilidades_candidato: Iterable[str],
    ) -> ResultadoMercado:
        """Compara um perfil contra várias vagas e ranqueia o plano de estudos."""
        if not vagas:
            raise ValueError("Informe ao menos uma vaga para análise em lote.")

        lista_habilidades = list(habilidades_candidato)
        resultados_vagas: list[ResultadoVagaLote] = []
        contagem_obrigatorias: dict[str, int] = {}
        contagem_diferenciais: dict[str, int] = {}

        for vaga in vagas:
            resultado = self._analisador_gap.analisar(
                vaga.texto, lista_habilidades
            )
            resultados_vagas.append(
                ResultadoVagaLote(
                    identificador=vaga.identificador,
                    titulo=vaga.titulo,
                    resultado=resultado,
                )
            )
            for skill in resultado.obrigatorias:
                contagem_obrigatorias[skill] = (
                    contagem_obrigatorias.get(skill, 0) + 1
                )
            for skill in resultado.diferenciais:
                contagem_diferenciais[skill] = (
                    contagem_diferenciais.get(skill, 0) + 1
                )

        candidato_resolvido = resultados_vagas[0].resultado.candidato
        conjunto_candidato = set(candidato_resolvido)
        total_vagas = len(resultados_vagas)

        demanda_mercado = self._construir_ranking_demanda(
            contagem_obrigatorias,
            contagem_diferenciais,
            conjunto_candidato,
            total_vagas,
        )
        plano_estudo = tuple(
            item for item in demanda_mercado if not item.candidato_possui
        )

        media_geral = round(
            sum(item.resultado.aderencia for item in resultados_vagas)
            / total_vagas,
            1,
        )
        media_obrigatoria = round(
            sum(
                item.resultado.aderencia_obrigatorias
                for item in resultados_vagas
            )
            / total_vagas,
            1,
        )

        return ResultadoMercado(
            total_vagas=total_vagas,
            habilidades_candidato=candidato_resolvido,
            aderencia_media_geral=media_geral,
            aderencia_media_obrigatoria=media_obrigatoria,
            resultados_vagas=tuple(resultados_vagas),
            demanda_mercado=demanda_mercado,
            plano_estudo=plano_estudo,
        )

    def _construir_ranking_demanda(
        self,
        contagem_obrigatorias: dict[str, int],
        contagem_diferenciais: dict[str, int],
        conjunto_candidato: set[str],
        total_vagas: int,
    ) -> tuple[ItemDemandaSkill, ...]:
        todas_skills = set(contagem_obrigatorias) | set(contagem_diferenciais)
        itens: list[ItemDemandaSkill] = []

        for skill in todas_skills:
            qtd_obr = contagem_obrigatorias.get(skill, 0)
            qtd_dif = contagem_diferenciais.get(skill, 0)
            qtd_total = qtd_obr + qtd_dif
            itens.append(
                ItemDemandaSkill(
                    habilidade=skill,
                    categoria=self._dicionario.categoria_de(skill) or "Geral",
                    ocorrencias_total=qtd_total,
                    ocorrencias_obrigatoria=qtd_obr,
                    ocorrencias_diferencial=qtd_dif,
                    percentual_vagas=round((qtd_total / total_vagas) * 100, 1),
                    candidato_possui=skill in conjunto_candidato,
                )
            )

        itens.sort(
            key=lambda item: (
                -item.ocorrencias_obrigatoria,
                -item.ocorrencias_total,
                item.habilidade.casefold(),
            )
        )
        return tuple(itens)
