"""Salva personagem gerado no Obsidian vault."""

import os
import re
from datetime import date
from pathlib import Path

VAULT_ROOT  = Path(os.getenv("VAULT_PATH", "/vault"))
CHARS_DIR   = VAULT_ROOT / "D&D 5e" / "Personagens e NPCs"
IMGS_DIR    = VAULT_ROOT / "D&D 5e" / "7.Imagens"


def _safe_name(name: str) -> str:
    return re.sub(r'[<>:"/\\|?*\n\r]', "", name).strip()


def save_character(sheet_markdown: str, image_bytes: bytes | None = None) -> str:
    """Salva nota .md + imagem no vault. Retorna o caminho da nota criada."""
    CHARS_DIR.mkdir(parents=True, exist_ok=True)

    m = re.search(r"^#\s+(.+)$", sheet_markdown, re.MULTILINE)
    name = m.group(1).strip() if m else "Personagem"
    fname = _safe_name(name)
    today = date.today().isoformat()

    img_line = ""
    if image_bytes:
        IMGS_DIR.mkdir(parents=True, exist_ok=True)
        img_path = IMGS_DIR / f"{fname}.png"
        img_path.write_bytes(image_bytes)
        img_line = f"![[7.Imagens/{fname}.png]]\n\n"

    # Extrai raça e classe para tags
    header = re.search(
        r"\*\*Raça:\*\*\s*(.+?)\s*\|.*\*\*Classe:\*\*\s*(.+?)\s*\|",
        sheet_markdown,
    )
    raca   = _safe_name(header.group(1)) if header else ""
    classe = _safe_name(header.group(2)) if header else ""

    note = f"""---
created: {today}
updated: {today}
area: profissional
type: referencia
status: ativo
tags: [profissional/area, status/ativo]
aliases: ["{name}"]
project: D&D 5e
---

{img_line}{sheet_markdown}

## Relacionado
[[index]]
"""

    note_path = CHARS_DIR / f"{fname}.md"
    note_path.write_text(note, encoding="utf-8")
    return str(note_path)
