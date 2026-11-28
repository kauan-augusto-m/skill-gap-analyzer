from collections.abc import Iterable
from dataclasses import dataclass

from extrator.dicionario import DicionarioHabilidades
from extrator.extrator import ExtratorHabilidades


@dataclass(frozen=True)
class ResultadoAnalise:
    """Resultado estruturado da comparação entre uma vaga e um perfil."""

    requeridas: tuple[str, ...]
    candidato: tuple[str, ...]
    em_comum: tuple[str, ...]
    faltantes: tuple[str, ...]
    extras: tuple[str, ...]
    nao_reconhecidas: tuple[str, ...]
    aderencia: float


class AnalisadorGap:
    """Compara habilidades extraídas de uma vaga com as habilidades do candidato."""

    def __init__(
        self,
        extrator: ExtratorHabilidades,
        dicionario: DicionarioHabilidades,
    ) -> None:
        self._extrator = extrator
        self._dicionario = dicionario

    def analisar(
        self, texto_vaga: str, habilidades_candidato: Iterable[str]
    ) -> ResultadoAnalise:
        """Calcula compatibilidade e lacunas entre a vaga e o perfil informado."""
        requeridas = tuple(self._extrator.extrair(texto_vaga))
        candidato, nao_reconhecidas = self._resolver_habilidades_candidato(
            habilidades_candidato
        )

        conjunto_candidato = set(candidato)
        conjunto_requeridas = set(requeridas)

        em_comum = tuple(
            skill for skill in requeridas if skill in conjunto_candidato
        )
        faltantes = tuple(
            skill for skill in requeridas if skill not in conjunto_candidato
        )
        extras = tuple(
            skill for skill in candidato if skill not in conjunto_requeridas
        )
        aderencia = (
            round((len(em_comum) / len(requeridas)) * 100, 1)
            if requeridas
            else 0.0
        )

        return ResultadoAnalise(
            requeridas=requeridas,
            candidato=candidato,
            em_comum=em_comum,
            faltantes=faltantes,
            extras=extras,
            nao_reconhecidas=nao_reconhecidas,
            aderencia=aderencia,
        )

    def _resolver_habilidades_candidato(
        self, habilidades: Iterable[str]
    ) -> tuple[tuple[str, ...], tuple[str, ...]]:
        reconhecidas: list[str] = []
        vistas_reconhecidas: set[str] = set()
        nao_reconhecidas: list[str] = []
        vistas_nao_reconhecidas: set[str] = set()

        for item in habilidades:
            termo = item.strip()
            if not termo:
                continue

            canonico = self._dicionario.resolver(termo)
            if canonico is not None:
                if canonico not in vistas_reconhecidas:
                    vistas_reconhecidas.add(canonico)
                    reconhecidas.append(canonico)
                continue

            chave_desconhecida = termo.casefold()
            if chave_desconhecida not in vistas_nao_reconhecidas:
                vistas_nao_reconhecidas.add(chave_desconhecida)
                nao_reconhecidas.append(termo)

        return tuple(reconhecidas), tuple(nao_reconhecidas)
