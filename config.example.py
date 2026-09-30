import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CURRICULO_BASE = os.path.join(BASE_DIR, "base", "curriculo.md")
VAGAS_DIR = os.path.join(BASE_DIR, "vagas")
GERADOS_DIR = os.path.join(BASE_DIR, "gerados")

# Optional: custom template path
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")

# Output settings
OUTPUT_PDF = True
OUTPUT_MD = True