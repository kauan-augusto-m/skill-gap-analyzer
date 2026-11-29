# skill-gap-analyzer

Compara a descrição de vagas de tecnologia com as suas habilidades (via currículo em PDF, perfil JSON/TXT ou lista direta), diferencia requisitos **obrigatórios** de **diferenciais** e gera um **plano de estudos priorizado** — tanto para uma vaga única quanto para análise de mercado em lote.

---

## Funcionalidades

* **Normalização preservando termos técnicos:** remove acentos e pontuação de frase sem descaracterizar `.NET`, `Node.js`, `C++`, `C#`, `CI/CD` e `front-end`.
* **Catálogo categorizado com resolução de sinônimos:** organiza habilidades por categoria em `dados/skills.json` (*Linguagens*, *Frameworks e Bibliotecas*, *Bancos de Dados*, *Cloud e DevOps*, *Testes e Qualidade*, *Conceitos e Arquitetura*, *Dados e BI*) e resolve apelidos para nomes canônicos.
* **Extração por janela deslizante (*longest-match first*):** prioriza termos compostos antes de termos menores (ex.: `Spring Boot` antes de `Spring`) e faz fallback em listas separadas por `/` (ex.: `Docker/Kubernetes`), mantendo `CI/CD` e `JPA/Hibernate` intactos.
* **Obrigatórios vs. Diferenciais:** separa automaticamente as seções da vaga, calcula aderência específica para requisitos obrigatórios e diferenciais e prioriza o *gap* obrigatório.
* **Leitura automática de currículo em PDF:** extrai texto de currículos `.pdf` (via `pypdf`) para identificar automaticamente as habilidades do candidato.
* **Análise de mercado em lote:** lê uma pasta de vagas (`.txt` / `.md`), calcula a demanda de mercado por tecnologia/categoria e gera um plano de estudos ordenado por impacto.
* **Exportação flexível:** relatórios em texto no terminal, **Markdown** (`--formato md`) ou **JSON** (`--formato json` / `--json`), com opção de salvar direto em arquivo (`--saida`).

---

## Estrutura do projeto

```text
skill-gap-analyzer/
├── analisador/
│   ├── __init__.py
│   ├── cli.py           # Interface de linha de comando (argparse)
│   ├── comparador.py    # Cálculo de aderência e gaps por obrigatoriedade
│   ├── lote.py          # Analisador de mercado em lote e plano de estudos
│   ├── relatorios.py    # Formatação em texto e Markdown
│   └── secoes.py        # Parser de seções (obrigatórios vs. diferenciais)
├── dados/
│   └── skills.json      # Catálogo categorizado de habilidades e apelidos
├── extrator/
│   ├── __init__.py
│   ├── carregador.py    # Leitura e validação do catálogo JSON
│   ├── dicionario.py    # Índice invertido, categorias e detecção de conflitos
│   ├── extrator.py      # Extração com janela deslizante
│   ├── leitor_pdf.py    # Extração de texto de currículos em PDF
│   └── normalizador.py  # Limpeza e padronização de texto
├── tests/               # Suíte de testes unitários e de integração (pytest)
├── pyproject.toml
├── requirements.txt
└── requirements-dev.txt
```

---

## Instalação

Requer **Python 3.11+**.

```powershell
# 1. Crie e ative o ambiente virtual
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Instale as dependências (runtime + testes)
pip install -r requirements-dev.txt
```

*(Opcional)* Para habilitar o comando `skill-gap` diretamente no terminal:

```powershell
pip install -e .
```

---

## Como usar

### 1. Analisar uma vaga com currículo em PDF

```powershell
python -m analisador.cli --vaga vaga.txt --curriculo curriculo.pdf
```

### 2. Analisar uma vaga passando habilidades ou perfil manual

```powershell
python -m analisador.cli --vaga vaga.txt --skills "py, postgres, Git, Docker"
python -m analisador.cli --vaga vaga.txt --perfil perfil.json
```

Formas aceitas para `--perfil`:
* **`.txt`:** habilidades separadas por linha, vírgula ou ponto e vírgula.
* **`.json`:** lista de strings (`["Python", "Docker"]`) ou objeto `{"habilidades": ["Python", "Docker"]}`.

### 3. Análise de mercado em lote (pasta de vagas + plano em Markdown)

```powershell
python -m analisador.cli --vagas pasta_vagas\ --curriculo curriculo.pdf --formato md --saida plano_estudos.md
```

### 4. Lendo a vaga pela entrada padrão (`--vaga -`) e saída JSON

```powershell
@'
Requisitos obrigatórios
- Python, PostgreSQL e Git

Diferenciais
- Docker/Kubernetes e AWS
'@ | python -m analisador.cli --vaga - --skills "py, postgres, Git" --json
```

### Exemplo de saída no terminal (vaga única)

```text
Aderência geral à vaga: 60.0%
Aderência nos requisitos obrigatórios: 100.0%
Aderência nos diferenciais: 0.0%

Exigidas pela vaga (15): Java, REST, SQL, PostgreSQL, MySQL, Git, HTML, CSS, JavaScript, Spring Boot, JPA/Hibernate, Docker, JUnit, CI/CD, Redis
Em comum (9): Java, REST, SQL, PostgreSQL, MySQL, Git, HTML, CSS, JavaScript
Falta aprender - Obrigatórias (0): nenhuma
Falta aprender - Diferenciais (6): Spring Boot, JPA/Hibernate, Docker, JUnit, CI/CD, Redis
Extras do seu perfil (0): nenhuma
```

---

## Personalizando o catálogo ([dados/skills.json](dados/skills.json))

O arquivo [dados/skills.json](dados/skills.json) organiza as habilidades por categoria:

```json
{
  "Bancos de Dados": {
    "PostgreSQL": ["postgres", "psql"]
  },
  "Cloud e DevOps": {
    "Amazon Web Services": ["aws"]
  }
}
```

Também há suporte retroativo para catálogos planos (`{"PostgreSQL": ["postgres", "psql"]}`). Se um mesmo apelido ou habilidade aparecer em conflito, `DicionarioHabilidades` levanta `ValueError` automaticamente.

---

## Testes

Execute a suíte completa com avisos tratados como erro:

```powershell
pytest -v -W error
```

---

## API REST e interface Web (v3.1)

Instale as dependências e inicie o servidor na raiz do repositório:

```powershell
pip install -r requirements-dev.txt
python -m uvicorn api.main:app --reload
```

A interface fica em `http://localhost:8000` e a documentação Swagger em `http://localhost:8000/docs`.

A API aceita `multipart/form-data`:

* `GET /health`: estado do serviço.
* `GET /skills`: catálogo por categoria para autocomplete.
* `POST /analisar`: `descricao_vaga` e exatamente um perfil: `curriculo` (PDF, até 10 MB) ou `habilidades_json` (array JSON, por exemplo `["Python", "Docker"]`).
* `POST /analisar-lote`: até 15 vagas em `vagas_json` (array JSON de objetos `{"titulo": "...", "descricao": "..."}`) e exatamente um perfil: `curriculo` ou `habilidades_json`.

A API limita o corpo de cada requisição a 16 MB e mantém o PDF em memória durante o processamento; currículos não são persistidos no servidor. A resposta inclui percentuais de aderência, habilidades encontradas/ausentes e relatório em Markdown. A interface permite exportar esse relatório como `.md`; no modo em lote, separe as descrições com uma linha contendo `---`.

## Roadmap

* [x] Normalização de texto técnico e índice invertido com detecção de conflitos
* [x] Extrator com janela deslizante e catálogo categorizado (`dados/skills.json`)
* [x] Diferenciação entre requisitos **obrigatórios** e **diferenciais/desejáveis**
* [x] Leitura automática de currículos em **PDF**
* [x] Análise de mercado em lote com ranking e exportação em Markdown/JSON
* [x] API REST com **FastAPI** e interface web leve em HTML/CSS/JS
* [ ] Coletor automático de vagas para sugerir lacunas direto a partir de buscas do mercado
