"""Popula o Chroma com dados do compendio D&D 5e para geracao de personagens."""

import json
import os
import sys
import time
import urllib.parse
import requests
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

VAULT_ITEMS_FILE = os.path.join(os.path.dirname(__file__), "vault_items.json")
VAULT_RULES_FILE = os.path.join(os.path.dirname(__file__), "vault_rules.json")

CHROMA_HOST = os.getenv("CHROMA_HOST", "localhost")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8000"))
COLLECTION_NAME = "dnd_compendium"
OPEN5E = "https://api.open5e.com/v1"
EMBED_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"

CLASS_PT = {
    "Barbarian": "Bárbaro", "Bard": "Bardo", "Cleric": "Clérigo",
    "Druid": "Druida", "Fighter": "Guerreiro", "Monk": "Monge",
    "Paladin": "Paladino", "Ranger": "Patrulheiro", "Rogue": "Ladino",
    "Sorcerer": "Feiticeiro", "Warlock": "Bruxo", "Wizard": "Mago",
}

RACE_PT = {
    "Dragonborn": "Draconato", "Dwarf": "Anão", "Elf": "Elfo",
    "Gnome": "Gnomo", "Half-Elf": "Meio-Elfo", "Half-Orc": "Meio-Orc",
    "Halfling": "Halfling", "Human": "Humano", "Tiefling": "Tiefling",
}


def wait_for_chroma(max_retries: int = 15) -> chromadb.HttpClient:
    for attempt in range(max_retries):
        try:
            client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
            client.heartbeat()
            print("✓ Chroma conectado")
            return client
        except Exception:
            if attempt < max_retries - 1:
                print(f"Aguardando Chroma... ({attempt + 1}/{max_retries})")
                time.sleep(5)
    print("✗ Chroma indisponivel apos todas as tentativas")
    sys.exit(1)


def fetch_all(path: str, params: dict | None = None) -> list[dict]:
    base = {"format": "json", "limit": "100"}
    if params:
        base.update(params)
    url = f"{OPEN5E}/{path}?{urllib.parse.urlencode(base)}"
    results = []
    while url:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        results.extend(data.get("results", []))
        url = data.get("next")
        if url:
            time.sleep(0.15)
    return results


def class_text(c: dict) -> str:
    name_en = c["name"]
    name_pt = CLASS_PT.get(name_en, name_en)
    parts = [f"CLASSE: {name_en} ({name_pt})"]
    for field, label in [
        ("hit_dice", "Dado de Vida"),
        ("hp_at_1st_level", "PV no 1° Nível"),
        ("hp_at_higher_levels", "PV nos Níveis Seguintes"),
        ("prof_armor", "Proficiência em Armaduras"),
        ("prof_weapons", "Proficiência em Armas"),
        ("prof_tools", "Proficiência em Ferramentas"),
        ("prof_saving_throws", "Testes de Resistência"),
        ("equipment", "Equipamento Inicial"),
    ]:
        if c.get(field):
            parts.append(f"{label}: {c[field]}")
    if c.get("desc"):
        parts.append(f"Descrição: {c['desc'][:3000]}")
    return "\n".join(parts)


def race_text(r: dict) -> str:
    name_en = r["name"]
    name_pt = RACE_PT.get(name_en, name_en)
    parts = [f"RAÇA: {name_en} ({name_pt})"]
    for field in ["asi_desc", "age", "size", "vision", "languages", "traits", "desc"]:
        if r.get(field):
            parts.append(r[field])
    speed = r.get("speed", {})
    if speed:
        speed_str = ", ".join(f"{k} {v}ft" for k, v in speed.items())
        parts.append(f"Deslocamento: {speed_str}")
    return "\n".join(parts)


def background_text(b: dict) -> str:
    parts = [f"ANTECEDENTE: {b['name']}"]
    if b.get("desc"):
        parts.append(b["desc"])
    for field, label in [
        ("skill_proficiencies", "Proficiências de Perícia"),
        ("tool_proficiencies", "Proficiências de Ferramenta"),
        ("languages", "Idiomas"),
        ("equipment", "Equipamento"),
    ]:
        if b.get(field):
            parts.append(f"{label}: {b[field]}")
    if b.get("feature"):
        parts.append(f"Característica — {b.get('feature', '')}: {b.get('feature_desc', '')}")
    return "\n".join(parts)


def feat_text(f: dict) -> str:
    return (
        f"TALENTO: {f['name']}\n"
        f"Pré-requisito: {f.get('prerequisite') or 'Nenhum'}\n"
        f"Descrição: {f.get('desc', '')}"
    )


def spell_text(s: dict) -> str:
    parts = [
        f"MAGIA: {s['name']}",
        f"Nível: {s.get('level', 'Truque')} | Escola: {s.get('school', '')}",
        f"Tempo de Conjuração: {s.get('casting_time', '')} | Alcance: {s.get('range', '')} | Duração: {s.get('duration', '')}",
        f"Componentes: {s.get('components', '')}",
    ]
    if s.get("dnd_class"):
        parts.append(f"Classes: {s['dnd_class']}")
    parts.append(f"Descrição: {s.get('desc', '')}")
    if s.get("higher_level"):
        parts.append(f"Níveis Superiores: {s['higher_level']}")
    return "\n".join(parts)


def weapon_text(w: dict) -> str:
    raw_props = w.get("properties") or []
    if isinstance(raw_props, str):
        raw_props = [raw_props]
    props = ", ".join(raw_props) or "Nenhuma"
    return (
        f"ARMA: {w['name']}\n"
        f"Categoria: {w.get('category', '')}\n"
        f"Dano: {w.get('damage_dice', '')} {w.get('damage_type', '')}\n"
        f"Propriedades: {props}\n"
        f"Custo: {w.get('cost', '')} | Peso: {w.get('weight', '')}"
    )


def armor_text(a: dict) -> str:
    stealth = "Sim" if a.get("stealth_disadvantage") else "Não"
    str_req = a.get("strength_requirement") or "Nenhum"
    return (
        f"ARMADURA: {a['name']}\n"
        f"Categoria: {a.get('category', '')}\n"
        f"CA: {a.get('ac_string') or a.get('base_ac', '')}\n"
        f"Req. de Força: {str_req}\n"
        f"Desvantagem em Furtividade: {stealth}\n"
        f"Custo: {a.get('cost', '')} | Peso: {a.get('weight', '')}"
    )


def build_spell_lists(spells: list[dict]) -> list[tuple[str, dict, str]]:
    from collections import defaultdict
    by_class: dict[str, dict[int, list[str]]] = defaultdict(lambda: defaultdict(list))
    for s in spells:
        classes = [c.strip() for c in (s.get("dnd_class") or "").split(",") if c.strip()]
        level = s.get("level_int", 0)
        for cls in classes:
            by_class[cls][level].append(s["name"])
    results = []
    for cls_name, levels in sorted(by_class.items()):
        parts = [f"LISTA DE MAGIAS: {cls_name}"]
        for lvl in sorted(levels.keys()):
            label = "Truques (Nível 0)" if lvl == 0 else f"Nível {lvl}"
            parts.append(f"{label}: {', '.join(sorted(levels[lvl]))}")
        text = "\n".join(parts)
        doc_id = f"spelllist_{cls_name.lower().replace(' ', '_')}"
        meta = {"type": "spell_list", "name": f"Lista de Magias: {cls_name}", "source": "SRD"}
        results.append((text, meta, doc_id))
    return results


def main():
    reset = "--reset" in sys.argv
    print("=== Populando compendio D&D 5e para geracao de personagens ===\n")

    chroma = wait_for_chroma()
    ef = SentenceTransformerEmbeddingFunction(model_name=EMBED_MODEL)

    if reset:
        try:
            chroma.delete_collection(name=COLLECTION_NAME)
            print("✓ Coleção antiga apagada (--reset).")
        except Exception:
            pass
    else:
        try:
            col = chroma.get_collection(name=COLLECTION_NAME, embedding_function=ef)
            if col.count() > 0:
                print(f"✓ Coleção já existe com {col.count()} documentos. Seed pulado.")
                return
        except Exception:
            pass

    col = chroma.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"},
    )

    documents: list[str] = []
    metadatas: list[dict] = []
    ids: list[str] = []

    def add(doc: str, meta: dict, doc_id: str):
        if doc_id not in ids and doc.strip():
            documents.append(doc)
            metadatas.append(meta)
            ids.append(doc_id)

    print("Buscando raças SRD...")
    for r in fetch_all("races", {"document__slug": "wotc-srd"}):
        slug = r.get("slug", r["name"].lower().replace(" ", "-"))
        add(race_text(r), {"type": "race", "name": r["name"], "source": "SRD"}, f"race_{slug}")
    print(f"  {sum(1 for m in metadatas if m['type'] == 'race')} raças")

    print("Buscando classes SRD...")
    for c in fetch_all("classes", {"document__slug": "wotc-srd"}):
        slug = c.get("slug", c["name"].lower().replace(" ", "-"))
        add(class_text(c), {"type": "class", "name": c["name"], "source": "SRD"}, f"class_{slug}")
    print(f"  {sum(1 for m in metadatas if m['type'] == 'class')} classes")

    print("Buscando antecedentes SRD...")
    for b in fetch_all("backgrounds", {"document__slug": "wotc-srd"}):
        slug = b.get("slug", b["name"].lower().replace(" ", "-"))
        add(background_text(b), {"type": "background", "name": b["name"], "source": "SRD"}, f"bg_{slug}")
    print(f"  {sum(1 for m in metadatas if m['type'] == 'background')} antecedentes")

    print("Buscando talentos SRD...")
    for f in fetch_all("feats"):
        slug = f.get("slug", f["name"].lower().replace(" ", "-"))
        add(feat_text(f), {"type": "feat", "name": f["name"], "source": "SRD"}, f"feat_{slug}")
    print(f"  {sum(1 for m in metadatas if m['type'] == 'feat')} talentos")

    print("Buscando magias SRD...")
    all_spells = fetch_all("spells", {"document__slug": "wotc-srd"})
    for s in all_spells:
        slug = s.get("slug", s["name"].lower().replace(" ", "-"))
        add(spell_text(s), {"type": "spell", "name": s["name"], "source": "SRD"}, f"spell_{slug}")
    for text, meta, doc_id in build_spell_lists(all_spells):
        add(text, meta, doc_id)
    print(f"  {sum(1 for m in metadatas if m['type'] == 'spell')} magias + listas por classe")

    print("Buscando armas SRD...")
    for w in fetch_all("weapons", {"document__slug": "wotc-srd"}):
        slug = w.get("slug", w["name"].lower().replace(" ", "-"))
        add(weapon_text(w), {"type": "weapon", "name": w["name"], "source": "SRD"}, f"wpn_{slug}")
    print(f"  {sum(1 for m in metadatas if m['type'] == 'weapon')} armas")

    print("Buscando armaduras SRD...")
    for a in fetch_all("armor", {"document__slug": "wotc-srd"}):
        slug = a.get("slug", a["name"].lower().replace(" ", "-"))
        add(armor_text(a), {"type": "armor", "name": a["name"], "source": "SRD"}, f"armor_{slug}")
    print(f"  {sum(1 for m in metadatas if m['type'] == 'armor')} armaduras")

    # Conteudo PT-BR do vault (classes homebrew, racas, etc.)
    if os.path.exists(VAULT_RULES_FILE):
        print("Carregando regras do vault (PT-BR)...")
        with open(VAULT_RULES_FILE, encoding="utf-8") as f:
            vault_rules = json.load(f)
        before = len(documents)
        for rule in vault_rules:
            add(rule["text"], {"type": rule["type"], "name": rule["name"], "source": "vault"}, f"vrule_{rule['slug']}")
        print(f"  {len(documents) - before} documentos do vault adicionados")
    else:
        print("  vault_rules.json nao encontrado — conteudo PT-BR do vault nao sera indexado")

    if os.path.exists(VAULT_ITEMS_FILE):
        print("Carregando itens homebrew do vault...")
        with open(VAULT_ITEMS_FILE, encoding="utf-8") as f:
            vault_items = json.load(f)
        before = len(documents)
        for item in vault_items:
            add(item["text"], {"type": "homebrew_item", "name": item["name"], "source": "vault"}, f"vault_{item['slug']}")
        print(f"  {len(documents) - before} itens homebrew adicionados")
    else:
        print("  vault_items.json nao encontrado — itens homebrew do vault nao serao indexados")

    BATCH = 100
    total = len(documents)
    print(f"\nAdicionando {total} documentos ao Chroma...")
    for i in range(0, total, BATCH):
        col.add(
            documents=documents[i : i + BATCH],
            metadatas=metadatas[i : i + BATCH],
            ids=ids[i : i + BATCH],
        )
        print(f"  {min(i + BATCH, total)}/{total}")

    print(f"\n✓ Seed completo! {total} documentos em '{COLLECTION_NAME}'.")


if __name__ == "__main__":
    main()
