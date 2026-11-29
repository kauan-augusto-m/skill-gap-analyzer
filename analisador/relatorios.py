from collections.abc import Sequence

from analisador.comparador import ResultadoAnalise
from analisador.lote import ResultadoMercado


def formatar_analise_texto(resultado: ResultadoAnalise) -> str:
    """Formata o resultado de uma vaga única para leitura em terminal."""
    linhas = [
        f"Aderência geral à vaga: {resultado.aderencia:.1f}%",
        f"Aderência nos requisitos obrigatórios: {resultado.aderencia_obrigatorias:.1f}%",
    ]
    if resultado.diferenciais:
        linhas.append(
            f"Aderência nos diferenciais: {resultado.aderencia_diferenciais:.1f}%"
        )

    linhas.extend(
        [
            "",
            f"Exigidas pela vaga ({len(resultado.requeridas)}): {_formatar_lista(resultado.requeridas)}",
            f"Em comum ({len(resultado.em_comum)}): {_formatar_lista(resultado.em_comum)}",
            f"Falta aprender - Obrigatórias ({len(resultado.faltantes_obrigatorias)}): "
            f"{_formatar_lista(resultado.faltantes_obrigatorias)}",
            f"Falta aprender - Diferenciais ({len(resultado.faltantes_diferenciais)}): "
            f"{_formatar_lista(resultado.faltantes_diferenciais)}",
            f"Extras do seu perfil ({len(resultado.extras)}): {_formatar_lista(resultado.extras)}",
        ]
    )
    if resultado.nao_reconhecidas:
        linhas.append(
            f"Não reconhecidas no catálogo ({len(resultado.nao_reconhecidas)}): "
            f"{_formatar_lista(resultado.nao_reconhecidas)}"
        )
    return "\n".join(linhas)


def formatar_analise_markdown(resultado: ResultadoAnalise) -> str:
    """Formata o resultado de uma vaga única em Markdown."""
    linhas = [
        "# Relatório de Análise de Vaga",
        "",
        f"- **Aderência geral:** {resultado.aderencia:.1f}%",
        f"- **Aderência obrigatória:** {resultado.aderencia_obrigatorias:.1f}%",
        f"- **Aderência em diferenciais:** {resultado.aderencia_diferenciais:.1f}%",
        "",
        "## Em comum",
        *_formatar_bullets(resultado.em_comum),
        "",
        "## Plano de ação (o que falta aprender)",
        "### Prioridade alta (obrigatórias)",
        *_formatar_checklist(resultado.faltantes_obrigatorias),
        "",
        "### Prioridade média (diferenciais)",
        *_formatar_checklist(resultado.faltantes_diferenciais),
        "",
        "## Extras do seu perfil",
        *_formatar_bullets(resultado.extras),
    ]
    if resultado.nao_reconhecidas:
        linhas.extend(
            [
                "",
                "## Não reconhecidas no catálogo",
                *_formatar_bullets(resultado.nao_reconhecidas),
            ]
        )
    return "\n".join(linhas)


def formatar_mercado_texto(mercado: ResultadoMercado) -> str:
    """Formata o relatório consolidado de análise em lote para terminal."""
    linhas = [
        f"Vagas analisadas: {mercado.total_vagas}",
        f"Aderência média geral: {mercado.aderencia_media_geral:.1f}%",
        f"Aderência média nos obrigatórios: {mercado.aderencia_media_obrigatoria:.1f}%",
        f"Habilidades do perfil ({len(mercado.habilidades_candidato)}): "
        f"{_formatar_lista(mercado.habilidades_candidato)}",
        "",
        "Plano de estudo priorizado (lacunas de mercado):",
    ]
    if not mercado.plano_estudo:
        linhas.append("- Nenhuma lacuna encontrada nas vagas analisadas.")
    else:
        for indice, item in enumerate(mercado.plano_estudo, start=1):
            linhas.append(
                f"{indice}. {item.habilidade} [{item.categoria}] — "
                f"{item.ocorrencias_total}/{mercado.total_vagas} vagas "
                f"({item.percentual_vagas:.1f}% | {item.ocorrencias_obrigatoria} obrigatórias)"
            )

    linhas.extend(["", "Resumo por vaga:"])
    for vaga in mercado.resultados_vagas:
        linhas.append(
            f"- {vaga.titulo}: {vaga.resultado.aderencia:.1f}% geral "
            f"({vaga.resultado.aderencia_obrigatorias:.1f}% obrigatórios)"
        )
    return "\n".join(linhas)


def formatar_mercado_markdown(mercado: ResultadoMercado) -> str:
    """Formata o relatório consolidado de análise em lote em Markdown."""
    linhas = [
        "# Análise de Mercado e Plano de Estudos",
        "",
        f"- **Vagas analisadas:** {mercado.total_vagas}",
        f"- **Aderência média geral:** {mercado.aderencia_media_geral:.1f}%",
        f"- **Aderência média obrigatória:** {mercado.aderencia_media_obrigatoria:.1f}%",
        f"- **Habilidades reconhecidas no perfil:** {_formatar_lista(mercado.habilidades_candidato)}",
        "",
        "## Plano de estudos priorizado",
    ]
    if not mercado.plano_estudo:
        linhas.append("- Nenhuma lacuna encontrada nas vagas analisadas.")
    else:
        for item in mercado.plano_estudo:
            linhas.append(
                f"- [ ] **{item.habilidade}** ({item.categoria}) — "
                f"pedida em {item.ocorrencias_total}/{mercado.total_vagas} vagas "
                f"({item.ocorrencias_obrigatoria} obrigatória(s), {item.ocorrencias_diferencial} diferencial(is))"
            )

    linhas.extend(
        [
            "",
            "## Demanda completa do mercado",
            "",
            "| Habilidade | Categoria | Vagas | % Vagas | Obrigatórias | Diferenciais | Você já tem |",
            "|---|---|---:|---:|---:|---:|:---:|",
        ]
    )
    for item in mercado.demanda_mercado:
        possui = "Sim" if item.candidato_possui else "Não"
        linhas.append(
            f"| {item.habilidade} | {item.categoria} | "
            f"{item.ocorrencias_total}/{mercado.total_vagas} | "
            f"{item.percentual_vagas:.1f}% | "
            f"{item.ocorrencias_obrigatoria} | "
            f"{item.ocorrencias_diferencial} | {possui} |"
        )

    linhas.extend(["", "## Resumo por vaga"])
    for vaga in mercado.resultados_vagas:
        linhas.append(
            f"- **{vaga.titulo}**: {vaga.resultado.aderencia:.1f}% geral "
            f"({vaga.resultado.aderencia_obrigatorias:.1f}% obrigatória)"
        )

    return "\n".join(linhas)


def _formatar_lista(itens: Sequence[str]) -> str:
    return ", ".join(itens) if itens else "nenhuma"


def _formatar_bullets(itens: Sequence[str]) -> list[str]:
    if not itens:
        return ["- nenhuma"]
    return [f"- {item}" for item in itens]


def _formatar_checklist(itens: Sequence[str]) -> list[str]:
    if not itens:
        return ["- nenhuma"]
    return [f"- [ ] {item}" for item in itens]
