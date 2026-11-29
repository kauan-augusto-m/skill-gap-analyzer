from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PyPdfError


def extrair_texto_pdf(caminho: Path | str) -> str:
    """Extrai o texto de todas as páginas de um arquivo PDF."""
    caminho_pdf = Path(caminho)
    if not caminho_pdf.is_file():
        raise FileNotFoundError(f"Arquivo PDF não encontrado: {caminho_pdf}")

    if caminho_pdf.suffix.lower() != ".pdf":
        raise ValueError(
            f"Formato inválido para leitura de PDF: '{caminho_pdf.name}'"
        )

    try:
        leitor = PdfReader(str(caminho_pdf))
        paginas = [pagina.extract_text() or "" for pagina in leitor.pages]
    except (PyPdfError, OSError) as erro:
        raise ValueError(
            f"Não foi possível ler o PDF '{caminho_pdf}': {erro}"
        ) from erro

    texto = "\n".join(parte.strip() for parte in paginas if parte.strip())
    if not texto:
        raise ValueError(
            f"O PDF '{caminho_pdf}' não contém texto extraível (pode estar escaneado como imagem)."
        )

    return texto
