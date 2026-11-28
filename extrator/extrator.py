from extrator.dicionario import DicionarioHabilidades
from extrator.normalizador import Normalizador


class ExtratorHabilidades:
    """Extrai habilidades canônicas de textos livres usando janela deslizante."""

    def __init__(
        self,
        dicionario: DicionarioHabilidades,
        normalizador: Normalizador,
    ) -> None:
        self._dicionario = dicionario
        self._normalizador = normalizador

    def extrair(self, texto: str) -> list[str]:
        """Retorna habilidades únicas encontradas no texto, na ordem de aparição."""
        texto_normalizado = self._normalizador.normalizar(texto)
        if not texto_normalizado or self._dicionario.tamanho_maximo_janela == 0:
            return []

        tokens = texto_normalizado.split()
        encontradas: list[str] = []
        vistas: set[str] = set()
        indice = 0

        while indice < len(tokens):
            match = self._resolver_maior_janela(tokens, indice)
            if match is not None:
                canonico, tamanho = match
                self._registrar(canonico, encontradas, vistas)
                indice += tamanho
                continue

            self._resolver_composto_barra(tokens[indice], encontradas, vistas)
            indice += 1

        return encontradas

    def _resolver_maior_janela(
        self, tokens: list[str], inicio: int
    ) -> tuple[str, int] | None:
        janela_max = min(
            self._dicionario.tamanho_maximo_janela, len(tokens) - inicio
        )
        for tamanho in range(janela_max, 0, -1):
            trecho = " ".join(tokens[inicio : inicio + tamanho])
            canonico = self._dicionario.resolver(trecho, normalizar=False)
            if canonico is not None:
                return canonico, tamanho
        return None

    def _resolver_composto_barra(
        self, token: str, encontradas: list[str], vistas: set[str]
    ) -> None:
        if "/" not in token:
            return
        for parte in token.split("/"):
            if not parte:
                continue
            canonico = self._dicionario.resolver(parte, normalizar=False)
            if canonico is not None:
                self._registrar(canonico, encontradas, vistas)

    @staticmethod
    def _registrar(
        canonico: str, encontradas: list[str], vistas: set[str]
    ) -> None:
        if canonico not in vistas:
            vistas.add(canonico)
            encontradas.append(canonico)
