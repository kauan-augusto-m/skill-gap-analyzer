from pathlib import Path

import pytest

from extrator.leitor_pdf import extrair_texto_pdf


class _PaginaFake:
    def __init__(self, texto: str) -> None:
        self._texto = texto

    def extract_text(self) -> str:
        return self._texto


class _ReaderFake:
    def __init__(self, paginas: list[str]) -> None:
        self.pages = [_PaginaFake(texto) for texto in paginas]


def test_extrair_texto_pdf_concatena_paginas(tmp_path: Path, monkeypatch):
    arquivo = tmp_path / "curriculo.pdf"
    arquivo.write_bytes(b"%PDF-1.4 fake")

    monkeypatch.setattr(
        "extrator.leitor_pdf.PdfReader",
        lambda _: _ReaderFake(["Página 1: Java e SQL", "Página 2: Git e Docker"]),
    )

    texto = extrair_texto_pdf(arquivo)

    assert "Java e SQL" in texto
    assert "Git e Docker" in texto


def test_extrair_texto_pdf_arquivo_inexistente(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        extrair_texto_pdf(tmp_path / "nao_existe.pdf")


def test_extrair_texto_pdf_extensao_invalida(tmp_path: Path):
    arquivo = tmp_path / "curriculo.txt"
    arquivo.write_text("Java", encoding="utf-8")

    with pytest.raises(ValueError):
        extrair_texto_pdf(arquivo)


def test_extrair_texto_pdf_sem_texto_extraivel_levanta_value_error(
    tmp_path: Path, monkeypatch
):
    arquivo = tmp_path / "escaneado.pdf"
    arquivo.write_bytes(b"%PDF-1.4 fake")

    monkeypatch.setattr(
        "extrator.leitor_pdf.PdfReader",
        lambda _: _ReaderFake(["", "   "]),
    )

    with pytest.raises(ValueError):
        extrair_texto_pdf(arquivo)
