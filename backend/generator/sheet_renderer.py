"""Renderiza a Ficha DnD.png preenchida com os dados do personagem gerado."""

import re
import io
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

TEMPLATE = Path(__file__).parent.parent.parent / "Ficha DnD.png"

INK = (40, 20, 5)          # marrom escuro — combina com a estética da ficha
INK_LIGHT = (80, 50, 20)   # marrom médio para textos menores

# ── Posições calibradas ──────────────────────────────────────────────────
NAME_BOX   = (20,  18,  400, 128)   # banner nome (esquerda)
PHOTO_OVAL = (435, 400, 620, 730)   # oval retrato (coluna central) — reduzido ~50%

# ── Cabeçalho ────────────────────────────────────────────────────────────
NIVEL_CENTER       = (528,  58)
CLASSE_CENTER      = (662,  63)
ORIGEM_CENTER      = (860,  63)
RACA_CENTER        = (594,  94)
ALINHAMENTO_CENTER = (746,  94)

# ── Atributos: (centro_valor, centro_mod) ────────────────────────────────
# Ordem na ficha da esquerda para direita: CAR, SAB, INT, CON, DES, FOR
ATTRS = {
    "CAR": ((184, 208), (184, 232)),
    "SAB": ((318, 208), (318, 232)),
    "INT": ((452, 208), (452, 232)),
    "CON": ((602, 208), (602, 232)),
    "DES": ((737, 208), (737, 232)),
    "FOR": ((871, 208), (871, 232)),
}

# ── Coluna esquerda ───────────────────────────────────────────────────────
INSPIRACAO_POS  = (120, 295)
PROF_BONUS_POS  = (120, 330)

# ── Coluna direita — combate ─────────────────────────────────────────────
CA_CENTER           = (695, 337)
INICIATIVA_CENTER   = (817, 337)
DESLOCAMENTO_CENTER = (937, 337)
HP_MAX_CENTER       = (740, 400)
HP_TEMP_CENTER      = (877, 400)
HP_ATUAL_CENTER     = (790, 435)
DADO_VIDA_CENTER    = (937, 465)


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def _draw_centered(draw: ImageDraw.ImageDraw, center: tuple, text: str,
                   font: ImageFont.FreeTypeFont, color=INK):
    bbox = draw.textbbox((0, 0), text, font=font)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = center[0] - w // 2
    y = center[1] - h // 2
    draw.text((x, y), text, font=font, fill=color)


def _draw_name(draw: ImageDraw.ImageDraw, name: str):
    x1, y1, x2, y2 = NAME_BOX
    cx = (x1 + x2) // 2
    cy = (y1 + y2) // 2
    max_w = x2 - x1 - 20

    for size in [28, 24, 20, 16]:
        font = _load_font(size, bold=True)
        bbox = draw.textbbox((0, 0), name, font=font)
        if (bbox[2] - bbox[0]) <= max_w:
            _draw_centered(draw, (cx, cy), name, font)
            return
    _draw_centered(draw, (cx, cy), name[:30], _load_font(14, bold=True))


def _place_photo(base: Image.Image, photo_bytes: bytes) -> Image.Image:
    x1, y1, x2, y2 = PHOTO_OVAL
    ow, oh = x2 - x1, y2 - y1

    photo = Image.open(io.BytesIO(photo_bytes)).convert("RGBA")

    # Redimensiona cobrindo o oval inteiro (crop central)
    pr = photo.width / photo.height
    or_ = ow / oh
    if pr > or_:
        new_h, new_w = oh, int(oh * pr)
    else:
        new_w, new_h = ow, int(ow / pr)
    photo = photo.resize((new_w, new_h), Image.LANCZOS)

    left = (new_w - ow) // 2
    top  = (new_h - oh) // 2
    photo = photo.crop((left, top, left + ow, top + oh))

    mask = Image.new("L", (ow, oh), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, ow - 1, oh - 1), fill=255)

    photo.putalpha(mask)
    result = base.convert("RGBA")
    result.paste(photo, (x1, y1), photo)
    return result.convert("RGB")


def parse_sheet(markdown: str) -> dict:
    d: dict = {}

    # Nome
    m = re.search(r"^#\s+(.+)$", markdown, re.MULTILINE)
    if m:
        d["nome"] = m.group(1).strip()

    # Cabeçalho: **Raça:** X | **Classe:** X | **Nível:** X | **Alinhamento:** X | **Antecedente:** X
    m = re.search(
        r"\*\*Raça:\*\*\s*(.+?)\s*\|\s*\*\*Classe:\*\*\s*(.+?)\s*\|\s*\*\*Nível:\*\*\s*(\d+)"
        r"\s*\|\s*\*\*Alinhamento:\*\*\s*(.+?)\s*\|\s*\*\*Antecedente:\*\*\s*(.+?)$",
        markdown, re.MULTILINE,
    )
    if m:
        d["raca"]        = m.group(1).strip()
        d["classe"]      = m.group(2).strip()
        d["nivel"]       = m.group(3).strip()
        d["alinhamento"] = m.group(4).strip()
        d["antecedente"] = m.group(5).strip()

    # Tabela de atributos — ordem: FOR, DES, CON, INT, SAB, CAR
    m = re.search(
        r"\|\s*(\d+)\s*\(([+-]\d+)\)\s*\|"   # FOR
        r"\s*(\d+)\s*\(([+-]\d+)\)\s*\|"      # DES
        r"\s*(\d+)\s*\(([+-]\d+)\)\s*\|"      # CON
        r"\s*(\d+)\s*\(([+-]\d+)\)\s*\|"      # INT
        r"\s*(\d+)\s*\(([+-]\d+)\)\s*\|"      # SAB
        r"\s*(\d+)\s*\(([+-]\d+)\)\s*\|",     # CAR
        markdown,
    )
    if m:
        d["FOR"] = (m.group(1),  m.group(2))
        d["DES"] = (m.group(3),  m.group(4))
        d["CON"] = (m.group(5),  m.group(6))
        d["INT"] = (m.group(7),  m.group(8))
        d["SAB"] = (m.group(9),  m.group(10))
        d["CAR"] = (m.group(11), m.group(12))

    # Combate
    for key, pattern in [
        ("pv_max",     r"\*\*PV:\*\*\s*(\d+)"),
        ("ca",         r"\*\*CA:\*\*\s*(\d+)"),
        ("iniciativa", r"\*\*Iniciativa:\*\*\s*([+-]\d+)"),
        ("deslocamento",r"\*\*Deslocamento:\*\*\s*([\d]+m?)"),
        ("prof_bonus", r"\*\*Bônus de Proficiência:\*\*\s*([+-]\d+)"),
        ("dado_vida",  r"\*\*PV:\*\*\s*\d+\s*\((\d+d\d+[+-]?\d*)\)"),
    ]:
        m = re.search(pattern, markdown)
        if m:
            d[key] = m.group(1).strip()

    return d


def render_sheet(sheet_markdown: str, photo_bytes: bytes | None = None) -> bytes:
    """Retorna PNG da ficha preenchida como bytes."""
    data = parse_sheet(sheet_markdown)
    img  = Image.open(TEMPLATE).convert("RGB")

    if photo_bytes:
        img = _place_photo(img, photo_bytes)

    draw = ImageDraw.Draw(img)

    f_lg  = _load_font(26, bold=True)
    f_md  = _load_font(18, bold=True)
    f_sm  = _load_font(14)
    f_xs  = _load_font(12)

    # Nome
    if "nome" in data:
        _draw_name(draw, data["nome"])

    # Cabeçalho
    if "nivel" in data:
        _draw_centered(draw, NIVEL_CENTER, data["nivel"], f_md)
    if "classe" in data:
        _draw_centered(draw, CLASSE_CENTER, data["classe"], f_sm)
    if "antecedente" in data:
        _draw_centered(draw, ORIGEM_CENTER, data["antecedente"], f_sm)
    if "raca" in data:
        _draw_centered(draw, RACA_CENTER, data["raca"], f_sm)
    if "alinhamento" in data:
        _draw_centered(draw, ALINHAMENTO_CENTER, data["alinhamento"], f_xs)

    # Atributos: escreve score grande + modificador menor
    for attr, (pos_score, pos_mod) in ATTRS.items():
        if attr in data:
            score, mod = data[attr]
            _draw_centered(draw, pos_score, score, f_lg)
            _draw_centered(draw, pos_mod,   mod,   f_sm, color=INK_LIGHT)

    # Combate
    if "ca" in data:
        _draw_centered(draw, CA_CENTER, data["ca"], f_lg)
    if "iniciativa" in data:
        _draw_centered(draw, INICIATIVA_CENTER, data["iniciativa"], f_md)
    if "deslocamento" in data:
        _draw_centered(draw, DESLOCAMENTO_CENTER, data["deslocamento"], f_sm)
    if "pv_max" in data:
        _draw_centered(draw, HP_MAX_CENTER, data["pv_max"], f_lg)
    if "dado_vida" in data:
        _draw_centered(draw, DADO_VIDA_CENTER, data["dado_vida"], f_sm)

    # Esquerda
    if "prof_bonus" in data:
        _draw_centered(draw, PROF_BONUS_POS, data["prof_bonus"], f_md)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
