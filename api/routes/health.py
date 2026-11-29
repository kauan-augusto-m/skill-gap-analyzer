from fastapi import APIRouter

router = APIRouter(tags=["Saúde"])


@router.get("/health", summary="Verificar estado da API")
def health() -> dict[str, str]:
    """Indica que o serviço está disponível para receber requisições."""
    return {"status": "ok"}
