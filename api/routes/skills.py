from fastapi import APIRouter, Request

from api.schemas.skills import SkillsResponse

router = APIRouter(tags=["Habilidades"])


@router.get(
    "/skills",
    response_model=SkillsResponse,
    summary="Listar habilidades cadastradas",
    description="Retorna o catálogo existente de habilidades agrupadas por categoria.",
)
def listar_skills(request: Request) -> SkillsResponse:
    """Expõe as habilidades do catálogo carregado na inicialização da API."""
    dicionario = request.app.state.dicionario
    return SkillsResponse(categorias=dicionario.habilidades_por_categoria())
