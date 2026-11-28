# skill-gap-analyzer

Compara a descrição de uma vaga com as suas habilidades e mostra o que falta aprender.

## Como funciona

1. **Normalização (`extrator.normalizador`):** padroniza texto removendo acentos, ajustando pontuação e preservando termos técnicos (`.NET`, `Node.js`, `C++`, `C#`, `CI/CD`, `front-end`).
2. **Dicionário de habilidades (`extrator.dicionario` + `dados/skills.json`):** resolve sinônimos e apelidos (ex.: `postgres` -> `PostgreSQL`, `aws` -> `Amazon Web Services`) para nomes canônicos.
3. **Extrator (`extrator.extrator`):** identifica habilidades no texto da vaga com janela deslizante (*longest-match first*) e fallback para termos separados por `/`.
4. **Analisador e CLI (`analisador.comparador`, `analisador.cli`):** calcula aderência, habilidades em comum, o que falta aprender (*gap*) e habilidades extras do perfil.

## Uso pela CLI

Passando suas habilidades direto no comando:

```powershell
python -m analisador.cli --vaga vaga.txt --skills "Python, Postgres, Git, Docker"
```

Usando um arquivo de perfil (`.json` ou `.txt`) e saída em JSON:

```powershell
python -m analisador.cli --vaga vaga.txt --perfil perfil.json --json
```

Formas aceitas para `--perfil`:
- `.txt`: uma habilidade por linha ou separada por vírgula/ponto e vírgula.
- `.json`: lista de strings (`["Python", "Docker"]`) ou objeto `{"habilidades": ["Python", "Docker"]}`.

## Testes

```powershell
pytest -v -W error
```
