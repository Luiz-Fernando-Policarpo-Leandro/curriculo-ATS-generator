# Currículo ATS Otimizer

Ferramenta que utiliza LLMs para otimizar currículos automaticamente para vagas específicas, maximizando a compatibilidade com sistemas ATS (Applicant Tracking System). Gera saída em Markdown e PDF com formatação limpa e profissional.

## Como funciona

1. O currículo base fica em `base/curriculo.md`
2. As descrições das vagas são colocadas em `vagas/` (arquivos `.md` ou `.txt`)
3. O LLM reescreve o currículo destacando as competências relevantes para cada vaga
4. O resultado é salvo em `gerados/` como `.md` e `.pdf`

## Arquitetura da refatoração

A geração de currículo foi separada em camadas para reduzir acoplamento e facilitar manutenção futura:

- `cv_models.py`: modelo de dados interno e estruturado do currículo.
- `cv_parser.py`: parsing do Markdown atual para o modelo interno.
- `cv_renderer.py`: renderização HTML/CSS e exportação para PDF com WeasyPrint.
- `cv_service.py`: orquestração simples da pipeline de geração.
- `converter_curriculo.py`: adaptador compatível com o fluxo existente do projeto.

Essa estrutura permite evoluir layout, template ou entrada sem reescrever o restante do sistema.

## Provedores LLM suportados

O sistema tenta os provedores na seguinte ordem de prioridade:

| Provedor  | Variável de ambiente | Modelo padrão    |
| --------- | -------------------- | ---------------- |
| Gemini    | `GEMINI_API_KEY`     | gemini-3.8-flash |
| Groq      | `GROQ_API_KEY`       | qwen/qwen3.8-27b |
| OpenAI    | `OPENAI_API_KEY`     | gpt-4o-mini      |
| Anthropic | `ANTHROPIC_API_KEY`  | —                |

Configure ao menos uma chave no arquivo `.env`:

```env
GROQ_API_KEY=sua-chave-aqui
```

## Instalação

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Uso

```bash
python main.py
```

Se houver mais de uma vaga em `vagas/`, você será solicitado a escolher qual deseja processar (ou Enter para todas).

## Estrutura do projeto

```
.
├── main.py                 # Entry point e orquestração
├── config.py               # Constantes e caminhos do projeto
├── converter_curriculo.py  # Adaptador para geração de PDF
├── cv_models.py            # Modelo de dados do currículo
├── cv_parser.py            # Parser do Markdown para o modelo interno
├── cv_renderer.py          # Renderização HTML/CSS e exportação para PDF
├── cv_service.py           # Orquestração da pipeline de geração
├── requirements.txt
├── base/
│   ├── curriculo.md        # Currículo pessoal (local, não versionado)
│   └── curriculo_exemplo.md # Exemplo fictício versionado
├── vagas/                  # Descrições de vagas (.md ou .txt)
│   └── backend_python.md
├── gerados/                # Saída (gitignored)
├── prompt/
│   └── prompt_curriculo.py # Prompt do sistema e template do usuário
└── utils/
    ├── __init__.py
    └── llm.py              # Seleção de provider LLM
```

## Personalização

- **Currículo base**: edite `base/curriculo.md`
- Os arquivos em `base/` não são versionados, exceto `base/curriculo_exemplo.md`.
- **Prompt de otimização**: edite `SYSTEM_PROMPT` em `prompt/prompt_curriculo.py`
- **Estilo do PDF**: edite o módulo `cv_renderer.py`
