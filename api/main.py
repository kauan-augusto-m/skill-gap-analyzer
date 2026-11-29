from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.formparsers import MultiPartParser

from api.middleware import MAX_REQUEST_BODY_BYTES, RequestBodyLimitMiddleware

from api.routes.analysis import router as analysis_router
from api.routes.health import router as health_router
from api.routes.skills import router as skills_router
from api.services.analise_service import AnaliseService
from analisador.comparador import AnalisadorGap
from analisador.lote import AnalisadorMercado
from extrator.carregador import carregar_dicionario
from extrator.extrator import ExtratorHabilidades
from extrator.normalizador import Normalizador


def create_app() -> FastAPI:
    """Cria a aplicação e carrega o catálogo do núcleo uma única vez."""
    application = FastAPI(
        title="Skill Gap Analyzer API",
        description="Analisa compatibilidade entre perfis e vagas de tecnologia.",
        version="3.1.0",
    )
    # Keep Starlette's multipart file buffers in memory up to the bounded body size.
    for attribute in ("spool_max_size", "max_file_size"):
        if hasattr(MultiPartParser, attribute):
            setattr(MultiPartParser, attribute, MAX_REQUEST_BODY_BYTES)
    application.add_middleware(
        RequestBodyLimitMiddleware,
        max_body_bytes=MAX_REQUEST_BODY_BYTES,
    )
    normalizador = Normalizador()
    dicionario = carregar_dicionario(normalizador=normalizador)
    extrator = ExtratorHabilidades(dicionario, normalizador)
    application.state.dicionario = dicionario
    application.state.analisador_gap = AnalisadorGap(extrator, dicionario)
    application.state.analisador_mercado = AnalisadorMercado(
        application.state.analisador_gap, dicionario
    )
    application.state.analise_service = AnaliseService(
        application.state.analisador_gap,
        application.state.analisador_mercado,
        extrator,
    )
    application.include_router(health_router)
    application.include_router(skills_router)
    application.include_router(analysis_router)

    static_dir = Path(__file__).resolve().parent / "static"

    @application.get("/", include_in_schema=False)
    def homepage() -> FileResponse:
        return FileResponse(static_dir / "index.html")

    application.mount(
        "/static",
        StaticFiles(directory=static_dir),
        name="static",
    )
    return application


app = create_app()
