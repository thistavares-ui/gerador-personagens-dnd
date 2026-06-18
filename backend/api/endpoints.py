import base64

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from backend.generator.character import get_available_names, generate_character
from backend.generator.sheet_renderer import render_sheet
from backend.generator.vault_saver import save_character

router = APIRouter()


# ── Modelos ──────────────────────────────────────────────────────────────

class GenerateRequest(BaseModel):
    type: str = Field(default="personagem", pattern="^(personagem|npc)$")
    name: str | None = None
    race: str
    char_class: str
    level: int = Field(default=1, ge=1, le=20)
    alignment: str = "Neutro"
    background: str | None = None
    extra_details: str | None = None
    mode: str = Field(default="simples", pattern="^(simples|apelao)$")


class GenerateResponse(BaseModel):
    sheet: str
    image_prompt: str


class RenderSheetRequest(BaseModel):
    sheet: str
    image_base64: str | None = None


class SaveToVaultRequest(BaseModel):
    sheet: str
    image_base64: str | None = None


# ── Endpoints ─────────────────────────────────────────────────────────────

@router.get("/races")
async def list_races():
    return {"races": get_available_names(["race", "vault_race"])}


@router.get("/classes")
async def list_classes():
    return {"classes": get_available_names(["class", "vault_class"])}


@router.get("/backgrounds")
async def list_backgrounds():
    return {"backgrounds": get_available_names(["background", "vault_background"])}


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.post("/generate", response_model=GenerateResponse)
async def generate(req: GenerateRequest):
    try:
        sheet, image_prompt = generate_character(
            char_type=req.type,
            name=req.name,
            race=req.race,
            char_class=req.char_class,
            level=req.level,
            alignment=req.alignment,
            background=req.background,
            extra_details=req.extra_details,
            mode=req.mode,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar ficha: {e}")

    return GenerateResponse(sheet=sheet, image_prompt=image_prompt)


@router.post("/render-sheet")
async def render_sheet_endpoint(req: RenderSheetRequest):
    try:
        photo_bytes = base64.b64decode(req.image_base64) if req.image_base64 else None
        png_bytes = render_sheet(req.sheet, photo_bytes)
        return Response(content=png_bytes, media_type="image/png")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao renderizar ficha: {e}")


@router.post("/save-to-vault")
async def save_to_vault_endpoint(req: SaveToVaultRequest):
    try:
        photo_bytes = base64.b64decode(req.image_base64) if req.image_base64 else None
        path = save_character(req.sheet, photo_bytes)
        return {"saved_to": path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao salvar no vault: {e}")
