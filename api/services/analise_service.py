from collections.abc import Iterable, Sequence

from analisador.comparador import AnalisadorGap, ResultadoAnalise
from analisador.lote import AnalisadorMercado, ResultadoMercado, VagaEntrada
from extrator.extrator import ExtratorHabilidades
from extrator.leitor_pdf import extrair_texto_pdf


class AnaliseService:
    """Orquestra extrator e analisadores existentes para os endpoints REST."""

    def __init__(
        self,
        analisador_gap: AnalisadorGap,
        analisador_mercado: AnalisadorMercado,
        extrator: ExtratorHabilidades,
    ) -> None:
        self._analisador_gap = analisador_gap
        self._analisador_mercado = analisador_mercado
        self._extrator = extrator

    def analisar_vaga(
        self,
        descricao_vaga: str,
        habilidades: Iterable[str] | None = None,
        curriculo_pdf: bytes | None = None,
    ) -> ResultadoAnalise:
        """Analisa uma vaga usando exatamente uma fonte de perfil."""
        perfil = self._resolver_perfil(habilidades, curriculo_pdf)
        return self._analisador_gap.analisar(descricao_vaga, perfil)

    def analisar_lote(
        self,
        vagas: Sequence[VagaEntrada],
        habilidades: Iterable[str] | None = None,
        curriculo_pdf: bytes | None = None,
    ) -> ResultadoMercado:
        """Analisa vagas em lote reutilizando AnalisadorMercado."""
        perfil = self._resolver_perfil(habilidades, curriculo_pdf)
        return self._analisador_mercado.analisar_lote(vagas, perfil)

    def _resolver_perfil(
        self,
        habilidades: Iterable[str] | None,
        curriculo_pdf: bytes | None,
    ) -> tuple[str, ...]:
        if (habilidades is None) == (curriculo_pdf is None):
            raise ValueError(
                "Informe exatamente uma fonte de currículo: PDF ou habilidades."
            )

        if curriculo_pdf is not None:
            texto_curriculo = extrair_texto_pdf(curriculo_pdf)
            return tuple(self._extrator.extrair(texto_curriculo))

        perfil = tuple(
            habilidade.strip()
            for habilidade in habilidades or ()
            if habilidade.strip()
        )
        if not perfil:
            raise ValueError("Informe ao menos uma habilidade não vazia.")
        return perfil
