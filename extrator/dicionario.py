from collections.abc import Iterable, Mapping

from extrator.normalizador import Normalizador


class DicionarioHabilidades:
    """Índice invertido de habilidades que mapeia termos normalizados para nomes canônicos."""

    def __init__(
        self,
        dados: Mapping[str, Iterable[str]],
        normalizador: Normalizador,
        categorias: Mapping[str, str] | None = None,
    ) -> None:
        self._normalizador = normalizador
        self._indice: dict[str, str] = {}
        self._categorias: dict[str, str] = dict(categorias) if categorias else {}
        self._canonicos: list[str] = []
        self._tamanho_maximo_janela = 0

        for nome_canonico, apelidos in dados.items():
            if not isinstance(nome_canonico, str) or not normalizador.normalizar(
                nome_canonico
            ):
                raise ValueError(
                    f"Nome canônico inválido ou vazio: {nome_canonico!r}"
                )
            self._canonicos.append(nome_canonico)

            termos = [nome_canonico, *apelidos]
            for termo in termos:
                termo_norm = normalizador.normalizar(termo)
                if not termo_norm:
                    continue

                canonico_existente = self._indice.get(termo_norm)
                if (
                    canonico_existente is not None
                    and canonico_existente != nome_canonico
                ):
                    raise ValueError(
                        f"Conflito no termo '{termo_norm}': "
                        f"'{canonico_existente}' e '{nome_canonico}'"
                    )

                qtd_palavras = len(termo_norm.split())
                self._tamanho_maximo_janela = max(
                    self._tamanho_maximo_janela, qtd_palavras
                )
                self._indice[termo_norm] = nome_canonico

    def resolver(self, termo: str, normalizar: bool = True) -> str | None:
        """Retorna o nome canônico associado ao termo, ou None se não existir.

        Por padrão normaliza o termo antes da consulta; passe normalizar=False
        quando o chamador já fornecer o termo normalizado.
        """
        chave = self._normalizador.normalizar(termo) if normalizar else termo
        if not chave:
            return None
        return self._indice.get(chave)

    def categoria_de(self, nome_canonico: str) -> str | None:
        """Retorna a categoria cadastrada para o nome canônico, ou None."""
        return self._categorias.get(nome_canonico)

    def habilidades_por_categoria(self) -> dict[str, list[str]]:
        """Retorna os nomes canônicos agrupados por categoria na ordem de cadastro."""
        agrupado: dict[str, list[str]] = {}
        for nome_canonico in self._canonicos:
            categoria = self._categorias.get(nome_canonico) or "Geral"
            agrupado.setdefault(categoria, []).append(nome_canonico)
        return agrupado

    @property
    def tamanho_maximo_janela(self) -> int:
        """Maior quantidade de palavras entre todos os termos indexados."""
        return self._tamanho_maximo_janela
