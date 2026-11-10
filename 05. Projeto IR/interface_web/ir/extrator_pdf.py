from __future__ import annotations

import io
from pathlib import Path

import pdfplumber


def extrair_texto_pdf_bytes(conteudo_pdf: bytes) -> str:
    if not conteudo_pdf:
        raise ValueError("O arquivo está vazio.")

    if not conteudo_pdf.startswith(b"%PDF"):
        raise ValueError("O arquivo enviado não parece ser um PDF válido.")

    paginas: list[str] = []

    with pdfplumber.open(io.BytesIO(conteudo_pdf)) as pdf:
        if not pdf.pages:
            raise ValueError("O PDF não contém páginas.")

        for pagina in pdf.pages:
            texto = pagina.extract_text(
                x_tolerance=2,
                y_tolerance=3,
            ) or ""
            paginas.append(texto)

    texto_completo = "\n".join(paginas).strip()

    if not texto_completo:
        raise ValueError(
            "O documento não possui texto extraível. "
            "Ele pode ser um PDF digitalizado e exigir OCR."
        )

    return texto_completo


def extrair_texto_pdf_arquivo(caminho: str | Path) -> str:
    caminho = Path(caminho)

    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho}")

    return extrair_texto_pdf_bytes(caminho.read_bytes())
