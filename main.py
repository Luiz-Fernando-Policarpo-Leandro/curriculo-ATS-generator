import os
import sys
from pathlib import Path

from langchain_core.prompts import ChatPromptTemplate

from config import CURRICULO_BASE, VAGAS_DIR, GERADOS_DIR
from converter_curriculo import convert_content_to_pdf
from converter_carta import convert_carta_content_to_pdf
from prompt.prompt_curriculo_backup import SYSTEM_PROMPT as CURRICULO_SYSTEM_PROMPT
from prompt.prompt_curriculo_backup import HUMAN_TEMPLATE as CURRICULO_HUMAN_TEMPLATE
from prompt.prompt_carta import SYSTEM_PROMPT as CARTA_SYSTEM_PROMPT
from prompt.prompt_carta import HUMAN_TEMPLATE as CARTA_HUMAN_TEMPLATE
from utils.llm import get_llm


def load_curriculo_base() -> str:
    return Path(CURRICULO_BASE).read_text(encoding="utf-8")


def load_vaga(vaga_path: str) -> str:
    return Path(vaga_path).read_text(encoding="utf-8")


def find_vagas() -> list[str]:
    vagas_dir = Path(VAGAS_DIR)
    if not vagas_dir.is_dir():
        print("Cole o texto e finalize com CTRL+D (Linux/macOS) ou CTRL+Z + Enter (Windows):")

        texto = sys.stdin.read()

        print("Texto recebido:")

        return [texto]
    return sorted(
        f.name
        for f in vagas_dir.iterdir()
        if f.suffix in (".md", ".txt")
    )


def _make_prompt_curriculo(provider_name: str | None = None, model_name: str | None = None):
    return ChatPromptTemplate.from_messages([
        ("system", CURRICULO_SYSTEM_PROMPT),
        ("human", CURRICULO_HUMAN_TEMPLATE),
    ])


def _make_prompt_carta(provider_name: str | None = None, model_name: str | None = None):
    return ChatPromptTemplate.from_messages([
        ("system", CARTA_SYSTEM_PROMPT),
        ("human", CARTA_HUMAN_TEMPLATE),
    ])


def gerar_curriculo_otimizado(curriculo_base: str, vaga: str) -> str:
    from utils.llm import call_with_fallback

    response = call_with_fallback(
        {"curriculo": curriculo_base, "vaga": vaga},
        _make_prompt_curriculo,
        provider_order=["gemini", "groq", "openai", "anthropic"],
    )
    return response


def gerar_carta_apresentacao(curriculo_base: str, vaga: str) -> str:
    from utils.llm import call_with_fallback

    response = call_with_fallback(
        {"curriculo": curriculo_base, "vaga": vaga},
        _make_prompt_carta,
        provider_order=["gemini", "groq", "openai", "anthropic"],
    )
    return response


def selecionar_vaga(vagas: list[str]) -> list[str]:
    if len(vagas) <= 1:
        return vagas

    print("Vagas encontradas:")
    for idx, v in enumerate(vagas, 1):
        print(f"  {idx}. {v}")

    escolha = input("Escolha o número da vaga (ou Enter para todas): ").strip()
    if escolha and escolha.isdigit():
        idx = int(escolha) - 1
        if 0 <= idx < len(vagas):
            return [vagas[idx]]

    return vagas


def perguntar_carta() -> bool:
    resposta = input("Deseja gerar carta de apresentação para esta vaga? (s/N): ").strip().lower()
    return resposta in ("s", "sim", "y", "yes")


def processar_vaga(vaga_file: str, curriculo_base: str, gerar_carta: bool = False):
    vaga_path = os.path.join(VAGAS_DIR, vaga_file)
    vaga_nome = Path(vaga_file).stem

    print(f"\nProcessando vaga: {vaga_nome}")

    vaga_content = load_vaga(vaga_path)

    try:
        curriculo_otimizado = gerar_curriculo_otimizado(curriculo_base, vaga_content)
    except RuntimeError as exc:
        print(f"\nNão foi possível gerar o currículo: {exc}")
        return

    md_path = os.path.join(GERADOS_DIR, f"curriculo_{vaga_nome}.md")
    Path(md_path).write_text(curriculo_otimizado, encoding="utf-8")
    print(f"MD gerado: {md_path}")

    pdf_path = os.path.join(GERADOS_DIR, f"curriculo_{vaga_nome}.pdf")
    convert_content_to_pdf(curriculo_otimizado, pdf_path)

    if gerar_carta:
        print("Gerando carta de apresentação...")
        try:
            carta = gerar_carta_apresentacao(curriculo_base, vaga_content)
        except RuntimeError as exc:
            print(f"\nNão foi possível gerar a carta de apresentação: {exc}")
            return

        carta_md_path = os.path.join(GERADOS_DIR, f"carta_{vaga_nome}.md")
        Path(carta_md_path).write_text(carta, encoding="utf-8")
        print(f"MD da carta gerado: {carta_md_path}")

        carta_pdf_path = os.path.join(GERADOS_DIR, f"carta_{vaga_nome}.pdf")
        convert_carta_content_to_pdf(carta, carta_pdf_path)


def main():
    os.makedirs(GERADOS_DIR, exist_ok=True)

    vagas = find_vagas()
    if not vagas:
        print("Nenhuma vaga encontrada em vagas/. Coloque arquivos .md ou .txt com a descrição da vaga.")
        print("Cole o texto e finalize com CTRL+D (Linux/macOS) ou CTRL+Z + Enter (Windows):")

        texto = sys.stdin.read()

        print("Texto recebido:")
        vagas = [texto]

    gerar_carta = perguntar_carta()

    vagas = selecionar_vaga(vagas)
    curriculo_base = load_curriculo_base()

    for vaga_file in vagas:
        processar_vaga(vaga_file, curriculo_base, gerar_carta=gerar_carta)


if __name__ == "__main__":
    main()
