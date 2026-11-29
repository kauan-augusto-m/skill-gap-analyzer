# skill-gap-analyzer

Compara a descrição de uma vaga de tecnologia com as suas habilidades e mostra exatamente o que você já atende e o que falta aprender.

---

## Funcionalidades

* **Normalização preservando termos técnicos:** remove acentos e pontuação de frase sem descaracterizar termos como `.NET`, `Node.js`, `C++`, `C#`, `CI/CD` e `front-end`.
* **Resolução de sinônimos:** mapeia apelidos para um nome canônico via catálogo JSON (ex.: `postgres` / `psql` → `PostgreSQL`, `aws` → `Amazon Web Services`, `k8s` → `Kubernetes`).
* **Extração por janela deslizante (*longest-match first*):** prioriza termos compostos antes de termos menores (ex.: `Spring Boot` antes de `Spring`) e faz fallback em listas separadas por `/` (ex.: `Docker/Kubernetes`), mantendo `CI/CD` intacto.
* **Análise de aderência e gap:** calcula percentual de cobertura, habilidades em comum, lacunas (*gap*), habilidades extras do perfil e eventuais termos não cadastrados no catálogo.
* **Zero dependências externas em runtime:** usa apenas a biblioteca padrão do Python (`>= 3.11`).

---

## Estrutura do projeto

```text
skill-gap-analyzer/
├── analisador/
│   ├── __init__.py
│   ├── cli.py           # Interface de linha de comando (argparse)
│   └── comparador.py    # Cálculo de aderência, matches, faltantes e extras
├── dados/
│   └── skills.json      # Catálogo inicial de habilidades e apelidos
├── extrator/
│   ├── __init__.py
│   ├── carregador.py    # Leitura e validação do catálogo JSON
│   ├── dicionario.py    # Índice invertido e detecção de conflitos
│   ├── extrator.py      # Extração com janela deslizante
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

# 2. Instale as dependências de desenvolvimento (pytest)
pip install -r requirements-dev.txt
```

*(Opcional)* Para habilitar o comando `skill-gap` diretamente no terminal:

```powershell
pip install -e .
```

---

## Como usar

### 1. Passando suas habilidades direto no comando (`--skills`)

```powershell
python -m analisador.cli --vaga vaga.txt --skills "py, postgres, Git, Docker"
```

### 2. Usando um arquivo de perfil (`--perfil`)

Formatos aceitos para `--perfil`:
* **`.txt`:** habilidades separadas por linha, vírgula ou ponto e vírgula.
* **`.json`:** lista de strings (`["Python", "Docker"]`) ou objeto `{"habilidades": ["Python", "Docker"]}`.

```powershell
python -m analisador.cli --vaga vaga.txt --perfil perfil.json
```

### 3. Lendo a vaga pela entrada padrão (`--vaga -`)

```powershell
@'
Buscamos dev Python com experiência em PostgreSQL, Docker/Kubernetes, AWS e CI/CD.
'@ | python -m analisador.cli --vaga - --skills "py, postgres, Git, Elixir"
```

### 4. Saída em JSON e catálogo customizado

```powershell
python -m analisador.cli --vaga vaga.txt --perfil perfil.json --dicionario dados/skills.json --json
```

### Exemplo de saída no terminal

```text
Aderência à vaga: 33.3%

Exigidas pela vaga (6): Python, PostgreSQL, Docker, Kubernetes, Amazon Web Services, CI/CD
Em comum (2): Python, PostgreSQL
Falta aprender (4): Docker, Kubernetes, Amazon Web Services, CI/CD
Extras do seu perfil (1): Git
Não reconhecidas no catálogo (1): Elixir
```

---

## Personalizando o catálogo (`dados/skills.json`)

O arquivo [dados/skills.json](dados/skills.json) mapeia cada nome canônico para uma lista de apelidos:

```json
{
  "PostgreSQL": ["postgres", "psql"],
  "Amazon Web Services": ["aws"]
}
```

Para adicionar novas tecnologias ou sinônimos, basta editar o JSON (se houver conflito de um mesmo apelido apontando para duas habilidades diferentes, `DicionarioHabilidades` levanta `ValueError` automaticamente).

---

## Testes

Execute a suíte completa com avisos tratados como erro:

```powershell
pytest -v -W error
```

---

## Roadmap

* [x] Normalização de texto técnico e índice invertido com detecção de conflitos
* [x] Extrator com janela deslizante e catálogo inicial (`dados/skills.json`)
* [x] Comparador de gap e CLI com saída textual e JSON
* [ ] Diferenciar requisitos **obrigatórios** vs. **diferenciais/desejáveis**
* [ ] Extrair habilidades diretamente de currículos em **PDF**
* [ ] Ampliar e categorizar o catálogo de habilidades
* [ ] Analisar múltiplas vagas para ranquear prioridades de estudo
