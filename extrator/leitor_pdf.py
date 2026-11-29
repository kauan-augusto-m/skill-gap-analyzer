import io
from pathlib import Path
from typing import BinaryIO

from pypdf import PdfReader
from pypdf.errors import PyPdfError


def extrair_texto_pdf(entrada: Path | str | bytes | BinaryIO) -> str:
    """Extrai o texto de um PDF em disco ou recebido como bytes/stream."""
    if isinstance(entrada, bytes):
        if not entrada:
            raise ValueError("O PDF recebido em bytes está vazio.")
        return _ler_paginas_pdf(io.BytesIO(entrada), "upload.pdf")

    if isinstance(entrada, (str, Path)):
        caminho_pdf = Path(entrada)
        if not caminho_pdf.is_file():
            raise FileNotFoundError(f"Arquivo PDF não encontrado: {caminho_pdf}")

        if caminho_pdf.suffix.lower() != ".pdf":
            raise ValueError(
                f"Formato inválido para leitura de PDF: '{caminho_pdf.name}'"
            )

        return _ler_paginas_pdf(str(caminho_pdf), str(caminho_pdf))

    if entrada.seekable():
        entrada.seek(0)
    rotulo = getattr(entrada, "name", "upload.pdf")
    return _ler_paginas_pdf(entrada, str(rotulo))


def extrair_texto_pdf_bytes(conteudo: bytes, nome: str = "upload.pdf") -> str:
    """Mantém a API de extração de bytes usada por chamadores existentes."""
    if not conteudo:
        raise ValueError(f"O PDF '{nome}' está vazio.")
    return _ler_paginas_pdf(io.BytesIO(conteudo), nome)


def _ler_paginas_pdf(origem: str | BinaryIO, rotulo: str) -> str:
    try:
        leitor = PdfReader(origem)
        paginas = [pagina.extract_text() or "" for pagina in leitor.pages]
    except (PyPdfError, OSError) as erro:
        raise ValueError(
            f"Não foi possível ler o PDF '{rotulo}': {erro}"
        ) from erro

    texto = "\n".join(parte.strip() for parte in paginas if parte.strip())
    if not texto:
        raise ValueError(
            f"O PDF '{rotulo}' não contém texto extraível (pode estar escaneado como imagem)."
        )

    return texto
