from pydantic import BaseModel, ConfigDict, Field, field_validator


class HabilidadesRequest(BaseModel):
    """Lista de habilidades informadas manualmente pelo candidato."""

    model_config = ConfigDict(extra="forbid")
    habilidades: list[str] = Field(min_length=1, max_length=200)

    @field_validator("habilidades")
    @classmethod
    def limpar_habilidades(cls, habilidades: list[str]) -> list[str]:
        limpas = [habilidade.strip() for habilidade in habilidades]
        if any(not habilidade for habilidade in limpas):
            raise ValueError("As habilidades não podem estar vazias.")
        return limpas


class AnaliseRequest(BaseModel):
    """Dados da vaga e, opcionalmente, habilidades manuais do candidato."""

    model_config = ConfigDict(extra="forbid")
    descricao_vaga: str = Field(min_length=1, max_length=50_000)
    habilidades: list[str] | None = None

    @field_validator("descricao_vaga")
    @classmethod
    def validar_descricao(cls, descricao: str) -> str:
        descricao = descricao.strip()
        if not descricao:
            raise ValueError("A descrição da vaga não pode estar vazia.")
        return descricao


class VagaRequest(BaseModel):
    """Vaga incluída em uma análise de mercado em lote."""

    model_config = ConfigDict(extra="forbid")
    titulo: str = Field(min_length=1, max_length=200)
    descricao: str = Field(min_length=1, max_length=50_000)

    @field_validator("titulo", "descricao")
    @classmethod
    def validar_texto(cls, valor: str) -> str:
        valor = valor.strip()
        if not valor:
            raise ValueError("Título e descrição da vaga não podem estar vazios.")
        return valor


class AnaliseLoteRequest(BaseModel):
    """Vagas agrupadas para análise e comparação de mercado."""

    model_config = ConfigDict(extra="forbid")
    vagas: list[VagaRequest] = Field(min_length=1, max_length=15)
    habilidades: list[str] | None = None


class ItemDemandaResponse(BaseModel):
    habilidade: str
    categoria: str
    ocorrencias_total: int
    ocorrencias_obrigatoria: int
    ocorrencias_diferencial: int
    percentual_vagas: float
    candidato_possui: bool


class ResultadoVagaResponse(BaseModel):
    identificador: str
    titulo: str
    aderencia_geral: float
    aderencia_obrigatoria: float
    habilidades_identificadas: list[str]
    habilidades_ausentes: list[str]


class AnaliseResponse(BaseModel):
    """Compatibilidade de um perfil com uma descrição de vaga."""

    aderencia_geral: float
    aderencia_obrigatoria: float
    aderencia_diferencial: float
    habilidades_identificadas: list[str]
    habilidades_ausentes: list[str]
    habilidades_ausentes_obrigatorias: list[str]
    habilidades_ausentes_diferenciais: list[str]
    habilidades_nao_reconhecidas: list[str]
    sugestoes_estudo: list[str]
    markdown: str


class AnaliseLoteResponse(BaseModel):
    """Ranking, demanda do mercado e plano de estudos para várias vagas."""

    total_vagas: int
    aderencia_media_geral: float
    aderencia_media_obrigatoria: float
    ranking: list[ResultadoVagaResponse]
    habilidades_mais_exigidas: list[ItemDemandaResponse]
    principais_lacunas: list[ItemDemandaResponse]
    plano_estudo_priorizado: list[ItemDemandaResponse]
    markdown: str
