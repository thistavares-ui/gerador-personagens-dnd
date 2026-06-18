import os
import re
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
from openai import OpenAI
from backend.prompts import SYSTEM_PROMPT, build_generation_prompt

CHROMA_HOST = os.getenv("CHROMA_HOST", "localhost")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8000"))
COLLECTION_NAME = "dnd_compendium"
OPENAI_MODEL = "gpt-4o"

_collection = None
_openai_client = None


def get_openai_client() -> OpenAI:
    global _openai_client
    if _openai_client is None:
        _openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    return _openai_client


def get_collection():
    global _collection
    if _collection is None:
        chroma = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
        ef = SentenceTransformerEmbeddingFunction(model_name="paraphrase-multilingual-MiniLM-L12-v2")
        _collection = chroma.get_collection(name=COLLECTION_NAME, embedding_function=ef)
    return _collection


def get_available_names(doc_types: list[str]) -> list[str]:
    collection = get_collection()
    results = collection.get(
        where={"type": {"$in": doc_types}},
        include=["metadatas"],
    )
    return sorted(set(m["name"] for m in results["metadatas"] if m.get("name")))


def _fetch_by_name(collection, name: str, doc_types: list[str]) -> list[str]:
    results = collection.get(
        where={"$and": [{"type": {"$in": doc_types}}, {"name": name}]},
        include=["documents"],
    )
    return results["documents"]


def generate_character(
    char_type: str,
    name: str | None,
    race: str,
    char_class: str,
    level: int,
    alignment: str,
    background: str | None,
    extra_details: str | None,
    mode: str = "simples",
) -> tuple[str, str]:
    """Returns (sheet_markdown, image_prompt)."""
    collection = get_collection()
    context_parts: list[str] = []

    for doc in _fetch_by_name(collection, race, ["race", "vault_race"]):
        context_parts.append(f"[RAÇA: {race}]\n{doc}")

    for doc in _fetch_by_name(collection, char_class, ["class", "vault_class", "vault_subclass"]):
        context_parts.append(f"[CLASSE: {char_class}]\n{doc}")

    if background:
        for doc in _fetch_by_name(collection, background, ["background", "vault_background"]):
            context_parts.append(f"[ANTECEDENTE: {background}]\n{doc}")

    query = f"{race} {char_class} {background or ''} {extra_details or ''} D&D 5e nível {level}"
    seen_docs = set(context_parts)
    semantic = collection.query(
        query_texts=[query],
        n_results=6,
        where={"type": {"$in": [
            "race", "class", "background", "feat", "spell", "spell_list",
            "vault_race", "vault_class", "vault_subclass", "vault_background",
            "vault_feat", "vault_spell",
        ]}},
        include=["documents", "metadatas"],
    )
    for doc, meta in zip(semantic["documents"][0], semantic["metadatas"][0]):
        if doc not in seen_docs:
            label = f"{meta.get('type', '').upper()}: {meta.get('name', '')}"
            context_parts.append(f"[{label}]\n{doc}")
            seen_docs.add(doc)

    context = "\n\n---\n\n".join(context_parts)

    prompt = build_generation_prompt(
        char_type=char_type,
        name=name,
        race=race,
        char_class=char_class,
        level=level,
        alignment=alignment,
        background=background,
        extra_details=extra_details,
        context=context,
        mode=mode,
    )

    client = get_openai_client()

    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": prompt},
        ],
        max_tokens=4096,
        temperature=0.8,
    )

    full_text = response.choices[0].message.content or ""

    image_prompt = ""
    match = re.search(
        r"IMAGE_PROMPT:\s*\[?(.*?)\]?\s*$",
        full_text,
        re.DOTALL | re.IGNORECASE,
    )
    if match:
        image_prompt = match.group(1).strip()
        sheet = full_text[: match.start()].strip()
    else:
        sheet = full_text

    return sheet, image_prompt
