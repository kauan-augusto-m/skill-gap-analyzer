from pydantic import BaseModel, ConfigDict, Field


class SkillsResponse(BaseModel):
    """Catálogo de habilidades agrupado por categoria."""

    model_config = ConfigDict(extra="forbid")
    categorias: dict[str, list[str]] = Field(description="Habilidades por categoria")
