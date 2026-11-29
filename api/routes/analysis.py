import json
from dataclasses import asdict
from json import JSONDecodeError
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from pydantic import ValidationError

from analisador.lote import VagaEntrada
from analisador.relatorios import formatar_analise_markdown, formatar_mercado_markdown
from api.schemas.analysis import (
    AnaliseLoteRequest,
    AnaliseLoteResponse,
    AnaliseRequest,
    AnaliseResponse,
    HabilidadesRequest,
    ItemDemandaResponse,
    ResultadoVagaResponse,
)

router = APIRouter(tags=["Análises"])
MAX_PDF_BYTES = 10 * 1024 * 1024


def _parse_habilidades(conteudo: str | None) -> list[str] | None:
    if conteudo is None:
        return None
    try:
        dados = json.loads(conteudo)
        return HabilidadesRequest.model_validate({"habilidades": dados}).habilidades
    except (JSONDecodeError, ValidationError) as erro:
        raise HTTPException(
            status_code=422,
            detail="habilidades_json deve conter um array JSON de textos não vazios.",
        ) from erro


async def _ler_pdf(upload: UploadFile | None) -> bytes | None:
    if upload is None:
        return None
    if not upload.filename or not upload.filename.casefold().endswith(".pdf"):
        raise HTTPException(status_code=422, detail="Envie um arquivo com extensão .pdf.")
    conteudo = await upload.read(MAX_PDF_BYTES + 1)
    await upload.close()
    if not conteudo:
        raise HTTPException(status_code=422, detail="O arquivo PDF está vazio.")
    if len(conteudo) > MAX_PDF_BYTES:
        raise HTTPException(
            status_code=413,
            detail="O PDF excede o limite de 10 MB.",
        )
    return conteudo


def _validar_analise(descricao: str, habilidades: list[str] | None) -> AnaliseRequest:
    try:
        return AnaliseRequest.model_validate(
            {"descricao_vaga": descricao, "habilidades": habilidades}
        )
    except ValidationError as erro:
        detalhes = "; ".join(item["msg"] for item in erro.errors())
        raise HTTPException(status_code=422, detail=detalhes) from erro


def _erro_analise(erro: ValueError) -> HTTPException:
    return HTTPException(status_code=422, detail=str(erro))


@router.post(
    "/analisar",
    response_model=AnaliseResponse,
    summary="Analisar compatibilidade com uma vaga",
    description=(
        "Recebe a descrição da vaga e exatamente um perfil: PDF (processado "
        "em memória) ou habilidades em JSON, por exemplo [\"Python\", \"SQL\"]."
    ),
)
async def analisar_vaga(
    request: Request,
    descricao_vaga: Annotated[str, Form(min_length=1, max_length=50_000)],
    habilidades_json: Annotated[
        str | None,
        Form(description="Array JSON de habilidades, caso não envie PDF."),
    ] = None,
    curriculo: Annotated[
        UploadFile | None,
        File(description="Currículo PDF opcional; não é gravado no servidor."),
    ] = None,
) -> AnaliseResponse:
    """Calcula aderência, habilidades ausentes e recomendações de estudo."""
    habilidades = _parse_habilidades(habilidades_json)
    pdf = await _ler_pdf(curriculo)
    entrada = _validar_analise(descricao_vaga, habilidades)
    try:
        resultado = request.app.state.analise_service.analisar_vaga(
            entrada.descricao_vaga,
            habilidades=entrada.habilidades,
            curriculo_pdf=pdf,
        )
    except ValueError as erro:
        raise _erro_analise(erro) from erro

    return AnaliseResponse(
        aderencia_geral=resultado.aderencia,
        aderencia_obrigatoria=resultado.aderencia_obrigatorias,
        aderencia_diferencial=resultado.aderencia_diferenciais,
        habilidades_identificadas=list(resultado.candidato),
        habilidades_ausentes=list(resultado.faltantes),
        habilidades_ausentes_obrigatorias=list(resultado.faltantes_obrigatorias),
        habilidades_ausentes_diferenciais=list(resultado.faltantes_diferenciais),
        habilidades_nao_reconhecidas=list(resultado.nao_reconhecidas),
        sugestoes_estudo=list(resultado.faltantes),
        markdown=formatar_analise_markdown(resultado),
    )


@router.post(
    "/analisar-lote",
    response_model=AnaliseLoteResponse,
    summary="Comparar várias vagas e priorizar lacunas",
    description=(
        "Recebe um array JSON de vagas em vagas_json e exatamente um perfil: "
        "currículo PDF ou habilidades_json com um array JSON de textos."
    ),
)
async def analisar_lote(
    request: Request,
    vagas_json: Annotated[
        str,
        Form(
            min_length=2,
            description="Array JSON de objetos com titulo e descricao.",
        ),
    ],
    habilidades_json: Annotated[
        str | None,
        Form(description="Array JSON de habilidades, caso não envie PDF."),
    ] = None,
    curriculo: Annotated[
        UploadFile | None,
        File(description="Currículo PDF opcional; não é gravado no servidor."),
    ] = None,
) -> AnaliseLoteResponse:
    """Ranqueia vagas e agrega habilidades mais pedidas e lacunas."""
    habilidades = _parse_habilidades(habilidades_json)
    try:
        vagas_dados = json.loads(vagas_json)
        entrada = AnaliseLoteRequest.model_validate(
            {"vagas": vagas_dados, "habilidades": habilidades}
        )
    except (JSONDecodeError, ValidationError) as erro:
        raise HTTPException(
            status_code=422,
            detail="vagas_json deve ser um array de vagas válidas com titulo e descricao.",
        ) from erro

    pdf = await _ler_pdf(curriculo)
    vagas = [
        VagaEntrada(
            identificador=f"api-{indice}",
            titulo=vaga.titulo,
            texto=vaga.descricao,
            origem="api",
        )
        for indice, vaga in enumerate(entrada.vagas, start=1)
    ]
    try:
        mercado = request.app.state.analise_service.analisar_lote(
            vagas,
            habilidades=entrada.habilidades,
            curriculo_pdf=pdf,
        )
    except ValueError as erro:
        raise _erro_analise(erro) from erro

    ranking = sorted(
        mercado.resultados_vagas,
        key=lambda item: (
            -item.resultado.aderencia,
            -item.resultado.aderencia_obrigatorias,
            item.titulo.casefold(),
        ),
    )
    return AnaliseLoteResponse(
        total_vagas=mercado.total_vagas,
        aderencia_media_geral=mercado.aderencia_media_geral,
        aderencia_media_obrigatoria=mercado.aderencia_media_obrigatoria,
        ranking=[
            ResultadoVagaResponse(
                identificador=resultado.identificador,
                titulo=resultado.titulo,
                aderencia_geral=resultado.resultado.aderencia,
                aderencia_obrigatoria=resultado.resultado.aderencia_obrigatorias,
                habilidades_identificadas=list(resultado.resultado.em_comum),
                habilidades_ausentes=list(resultado.resultado.faltantes),
            )
            for resultado in ranking
        ],
        habilidades_mais_exigidas=[
            ItemDemandaResponse.model_validate(asdict(item))
            for item in mercado.demanda_mercado
        ],
        principais_lacunas=[
            ItemDemandaResponse.model_validate(asdict(item))
            for item in mercado.plano_estudo
        ],
        plano_estudo_priorizado=[
            ItemDemandaResponse.model_validate(asdict(item))
            for item in mercado.plano_estudo
        ],
        markdown=formatar_mercado_markdown(mercado),
    )
