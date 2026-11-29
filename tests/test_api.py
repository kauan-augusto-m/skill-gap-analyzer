import asyncio
import json

import httpx

from api.main import app


class SyncASGIClient:
    """Cliente síncrono de teste sem dependência de Starlette TestClient."""

    def __init__(self, application):
        self._application = application

    def get(self, url, **kwargs):
        return asyncio.run(self._request("GET", url, **kwargs))

    def post(self, url, **kwargs):
        return asyncio.run(self._request("POST", url, **kwargs))

    async def _request(self, method, url, **kwargs):
        transport = httpx.ASGITransport(app=self._application)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://testserver",
        ) as client:
            return await client.request(method, url, **kwargs)


client = SyncASGIClient(app)


def test_health_endpoint_reports_api_status():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_skills_endpoint_exposes_catalog_by_category():
    response = client.get("/skills")

    assert response.status_code == 200
    skills = response.json()["categorias"]
    assert "Python" in skills["Linguagens"]
    assert "PostgreSQL" in skills["Bancos de Dados"]


def test_analisar_vaga_com_habilidades_manualmente_informadas():
    response = client.post(
        "/analisar",
        data={
            "descricao_vaga": "Vaga exige Python e PostgreSQL.",
            "habilidades_json": '["Python"]',
        },
    )

    assert response.status_code == 200
    resultado = response.json()
    assert resultado["aderencia_geral"] == 50.0
    assert resultado["aderencia_obrigatoria"] == 50.0
    assert resultado["habilidades_identificadas"] == ["Python"]
    assert resultado["habilidades_ausentes"] == ["PostgreSQL"]
    assert "PostgreSQL" in resultado["markdown"]


def test_analisar_rejeita_requisicao_sem_pdf_nem_habilidades():
    response = client.post(
        "/analisar",
        data={"descricao_vaga": "Requisitos: Python"},
    )

    assert response.status_code == 422
    assert "currículo" in response.json()["detail"].lower()


def test_analisar_rejeita_json_de_habilidades_invalido():
    response = client.post(
        "/analisar",
        data={
            "descricao_vaga": "Vaga para Python.",
            "habilidades_json": "python",
        },
    )

    assert response.status_code == 422
    assert "array json" in response.json()["detail"].lower()


def test_analisar_rejeita_descricao_apenas_com_espacos():
    response = client.post(
        "/analisar",
        data={
            "descricao_vaga": "   ",
            "habilidades_json": '["Python"]',
        },
    )

    assert response.status_code == 422


def test_analisar_lote_retorna_ranking_e_lacunas_de_mercado():
    response = client.post(
        "/analisar-lote",
        data={
            "vagas_json": (
                '[{"titulo":"Backend Java","descricao":"Java e PostgreSQL"},'
                '{"titulo":"Backend Python","descricao":"Python"}]'
            ),
            "habilidades_json": '["Python"]',
        },
    )

    assert response.status_code == 200
    resultado = response.json()
    assert resultado["total_vagas"] == 2
    assert [vaga["titulo"] for vaga in resultado["ranking"]] == [
        "Backend Python",
        "Backend Java",
    ]
    assert "PostgreSQL" in [
        item["habilidade"] for item in resultado["plano_estudo_priorizado"]
    ]
    assert "Backend Java" in resultado["markdown"]


def test_analisar_lote_rejeita_lista_de_vagas_vazia():
    response = client.post(
        "/analisar-lote",
        data={"vagas_json": "[]", "habilidades_json": '["Python"]'},
    )

    assert response.status_code == 422


def test_analisar_lote_limita_quantidade_de_descricoes():
    vagas = [{"titulo": f"Vaga {i}", "descricao": "Python"} for i in range(16)]
    response = client.post(
        "/analisar-lote",
        data={
            "vagas_json": json.dumps(vagas),
            "habilidades_json": '["Python"]',
        },
    )

    assert response.status_code == 422


def test_homepage_serves_web_interface():
    response = client.get("/")

    assert response.status_code == 200
    assert "Skill Gap Analyzer" in response.text
    assert "/static/app.js" in response.text


def test_static_javascript_is_served():
    response = client.get("/static/app.js")

    assert response.status_code == 200
    assert "analisar-lote" in response.text


def test_analisar_pdf_usa_conteudo_em_memoria(monkeypatch):
    pdf_recebido = []

    def extrair_texto(conteudo: bytes) -> str:
        pdf_recebido.append(conteudo)
        return "Experiência profissional com Python."

    monkeypatch.setattr(
        "api.services.analise_service.extrair_texto_pdf",
        extrair_texto,
    )
    pdf = b"%PDF-1.4 fake"
    response = client.post(
        "/analisar",
        data={"descricao_vaga": "Vaga para Python."},
        files={"curriculo": ("curriculo.pdf", pdf, "application/pdf")},
    )

    assert response.status_code == 200
    assert response.json()["habilidades_identificadas"] == ["Python"]
    assert pdf_recebido == [pdf]


def test_analisar_rejeita_upload_com_extensao_invalida():
    response = client.post(
        "/analisar",
        data={"descricao_vaga": "Vaga para Python."},
        files={"curriculo": ("curriculo.txt", b"Python", "text/plain")},
    )

    assert response.status_code == 422


def test_analisar_rejeita_pdf_invalido_com_erro_claro():
    response = client.post(
        "/analisar",
        data={"descricao_vaga": "Vaga para Python."},
        files={"curriculo": ("curriculo.pdf", b"not a PDF", "application/pdf")},
    )

    assert response.status_code == 422
    assert "pdf" in response.json()["detail"].lower()


def test_analisar_rejeita_perfil_informado_duas_vezes():
    response = client.post(
        "/analisar",
        data={
            "descricao_vaga": "Vaga para Python.",
            "habilidades_json": '["Python"]',
        },
        files={"curriculo": ("curriculo.pdf", b"%PDF-1.4", "application/pdf")},
    )

    assert response.status_code == 422
    assert "exatamente uma fonte" in response.json()["detail"]


def test_swagger_disponibiliza_os_endpoints():
    response = client.get("/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/analisar" in paths
    assert "/analisar-lote" in paths


def test_upload_pdf_maior_que_limite_padrao_permanece_em_memoria(monkeypatch):
    from api.routes.analysis import _ler_pdf as ler_pdf_original

    estados_rolled = []

    async def observar_upload(upload):
        estados_rolled.append(upload.file._rolled)
        return await ler_pdf_original(upload)

    monkeypatch.setattr("api.routes.analysis._ler_pdf", observar_upload)
    monkeypatch.setattr(
        "api.services.analise_service.extrair_texto_pdf",
        lambda _: "Experiência com Python.",
    )
    response = client.post(
        "/analisar",
        data={"descricao_vaga": "Vaga para Python."},
        files={
            "curriculo": (
                "curriculo.pdf",
                b"%PDF-1.4 " + b"x" * (2 * 1024 * 1024),
                "application/pdf",
            )
        },
    )

    assert response.status_code == 200
    assert estados_rolled == [False]


def test_corpo_acima_do_limite_e_rejeitado_antes_do_parseamento():
    response = client.post(
        "/analisar",
        content=b"x" * (16 * 1024 * 1024 + 1),
        headers={"content-type": "application/octet-stream"},
    )

    assert response.status_code == 413
    assert "16 MB" in response.json()["detail"]
