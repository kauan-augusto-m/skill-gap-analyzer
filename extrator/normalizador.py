import unicodedata


class Normalizador:
    """Normaliza textos de vagas e termos técnicos preservando símbolos relevantes."""

    SEPARADORES_INTERNOS = ",;()[]{}"
    SIMBOLOS_INICIO = "-'\"“‘([{•*▪◦–—+#"
    SIMBOLOS_FIM = ".,;:!?'”’\")}]*–—"

    def normalizar(self, entrada: str) -> str:
        """Remove acentos, padroniza caixa e limpa pontuações preservando termos técnicos."""
        if not isinstance(entrada, str):
            raise TypeError("A entrada para normalização deve ser uma string.")

        # Passo 1 & 2: Remove marcas de acentuação (NFD) e converte para minúsculas
        texto_nfd = unicodedata.normalize("NFD", entrada)
        caracteres_filtrados = [
            letra for letra in texto_nfd if unicodedata.combining(letra) == 0
        ]
        texto_limpo = "".join(caracteres_filtrados).lower()

        # Passo 3: Converte separadores de lista/agrupamento colados em espaços
        for separador in self.SEPARADORES_INTERNOS:
            texto_limpo = texto_limpo.replace(separador, " ")

        # Passo 4: Divide em palavras e limpa pontuação das extremidades
        palavras_tratadas: list[str] = []
        for palavra in texto_limpo.split():
            palavra_limpa = palavra.lstrip(self.SIMBOLOS_INICIO).rstrip(
                self.SIMBOLOS_FIM
            )
            if palavra_limpa:
                palavras_tratadas.append(palavra_limpa)

        # Passo 5: Junta tudo de volta com um espaço único
        return " ".join(palavras_tratadas)
