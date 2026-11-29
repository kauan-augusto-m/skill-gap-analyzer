import io
import json
from pathlib import Path

from analisador.cli import main


def test_cli_com_skills_inline_e_saida_textual(tmp_path: Path, capsys):
    vaga = tmp_path / "vaga.txt"
    vaga.write_text(
        "Buscamos dev Python com experiência em PostgreSQL, Docker e AWS.",
        encoding="utf-8",
    )

    codigo = main(
        [
            "--vaga",
            str(vaga),
            "--skills",
            "Python, postgres, Git",
        ]
    )

    capturado = capsys.readouterr()
    assert codigo == 0
    assert "50.0%" in capturado.out
    assert "Python" in capturado.out
    assert "PostgreSQL" in capturado.out
    assert "Docker" in capturado.out
    assert "Amazon Web Services" in capturado.out
    assert "Git" in capturado.out


def test_cli_com_perfil_json_e_saida_json(tmp_path: Path, capsys):
    vaga = tmp_path / "vaga.txt"
    vaga.write_text("Requisitos: Python, Docker e CI/CD.", encoding="utf-8")

    perfil = tmp_path / "perfil.json"
    perfil.write_text(
        json.dumps({"habilidades": ["python", "docker", "Elixir"]}),
        encoding="utf-8",
    )

    codigo = main(
        [
            "--vaga",
            str(vaga),
            "--perfil",
            str(perfil),
            "--json",
        ]
    )

    capturado = capsys.readouterr()
    payload = json.loads(capturado.out)

    assert codigo == 0
    assert payload["requeridas"] == ["Python", "Docker", "CI/CD"]
    assert payload["em_comum"] == ["Python", "Docker"]
    assert payload["faltantes"] == ["CI/CD"]
    assert payload["nao_reconhecidas"] == ["Elixir"]
    assert payload["aderencia"] == 66.7


def test_cli_com_perfil_txt_e_stdin(tmp_path: Path, monkeypatch, capsys):
    perfil = tmp_path / "perfil.txt"
    perfil.write_text("py\ndocker\n", encoding="utf-8")
    monkeypatch.setattr("sys.stdin", io.StringIO("Vaga para Python e Docker."))

    codigo = main(["--vaga", "-", "--perfil", str(perfil), "--json"])

    capturado = capsys.readouterr()
    payload = json.loads(capturado.out)

    assert codigo == 0
    assert payload["aderencia"] == 100.0
    assert payload["faltantes"] == []


def test_cli_retorna_erro_quando_arquivo_vaga_nao_existe(tmp_path: Path, capsys):
    codigo = main(
        [
            "--vaga",
            str(tmp_path / "inexistente.txt"),
            "--skills",
            "Python",
        ]
    )

    capturado = capsys.readouterr()
    assert codigo == 1
    assert "Erro:" in capturado.err


def test_cli_retorna_erro_de_uso_sem_perfil_nem_skills(tmp_path: Path):
    vaga = tmp_path / "vaga.txt"
    vaga.write_text("Python", encoding="utf-8")

    try:
        main(["--vaga", str(vaga)])
        assert False, "Era esperado SystemExit quando faltam --perfil e --skills"
    except SystemExit as erro:
        assert erro.code == 2


def test_cli_com_curriculo_pdf_e_secoes(tmp_path: Path, monkeypatch, capsys):
    vaga = tmp_path / "vaga.txt"
    vaga.write_text(
        "Requisitos obrigatórios\n- Java\n- SQL\nDiferenciais\n- Docker\n",
        encoding="utf-8",
    )
    curriculo = tmp_path / "curriculo.pdf"
    curriculo.write_bytes(b"%PDF-1.4 fake")

    monkeypatch.setattr(
        "analisador.cli.extrair_texto_pdf",
        lambda _: "Desenvolvedor com experiência prática em Java, PostgreSQL e SQL.",
    )

    codigo = main(
        ["--vaga", str(vaga), "--curriculo", str(curriculo), "--json"]
    )

    payload = json.loads(capsys.readouterr().out)
    assert codigo == 0
    assert payload["aderencia_obrigatorias"] == 100.0
    assert payload["faltantes_diferenciais"] == ["Docker"]


def test_cli_modo_lote_exportando_markdown(tmp_path: Path, capsys):
    pasta_vagas = tmp_path / "vagas"
    pasta_vagas.mkdir()
    (pasta_vagas / "vaga1.txt").write_text(
        "Requisitos obrigatórios\n- Java\n- Spring Boot",
        encoding="utf-8",
    )
    (pasta_vagas / "vaga2.txt").write_text(
        "Requisitos obrigatórios\n- Java\n- Spring Boot\nDiferenciais\n- Docker",
        encoding="utf-8",
    )
    saida = tmp_path / "plano.md"

    codigo = main(
        [
            "--vagas",
            str(pasta_vagas),
            "--skills",
            "Java",
            "--formato",
            "md",
            "--saida",
            str(saida),
        ]
    )

    capturado = capsys.readouterr()
    assert codigo == 0
    assert saida.is_file()
    conteudo_md = saida.read_text(encoding="utf-8")
    assert "# Análise de Mercado" in conteudo_md
    assert "Spring Boot" in conteudo_md
    assert str(saida) in capturado.out


def test_cli_rejeita_vaga_e_vagas_juntos(tmp_path: Path):
    vaga = tmp_path / "vaga.txt"
    vaga.write_text("Java", encoding="utf-8")
    pasta = tmp_path / "vagas"
    pasta.mkdir()

    try:
        main(["--vaga", str(vaga), "--vagas", str(pasta), "--skills", "Java"])
        assert False, "Era esperado SystemExit para argumentos mutuamente exclusivos"
    except SystemExit as erro:
        assert erro.code == 2
