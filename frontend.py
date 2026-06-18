import os
import base64
import requests
import streamlit as st

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8003")

ALIGNMENTS = [
    "Leal Bom", "Neutro Bom", "Caótico Bom",
    "Leal Neutro", "Neutro", "Caótico Neutro",
    "Leal Mau", "Neutro Mau", "Caótico Mau",
    "Sem Alinhamento",
]

st.set_page_config(
    page_title="Gerador de Personagens D&D 5e",
    page_icon="⚔️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("⚔️ Gerador de Personagens e NPCs")
st.caption("Cria fichas completas usando seu compêndio pessoal de D&D 5e")

# ── Session state ──────────────────────────────────────────────────────────
for key in ("char_data", "portrait_bytes", "sheet_png", "vault_msg"):
    if key not in st.session_state:
        st.session_state[key] = None


@st.cache_data(ttl=300, show_spinner=False)
def load_options():
    races   = requests.get(f"{BACKEND_URL}/api/v1/races",       timeout=15).json().get("races", [])
    classes = requests.get(f"{BACKEND_URL}/api/v1/classes",     timeout=15).json().get("classes", [])
    bgs     = requests.get(f"{BACKEND_URL}/api/v1/backgrounds", timeout=15).json().get("backgrounds", [])
    if not races or not classes:
        raise RuntimeError("Backend sem dados")   # não cacheia falha
    return races, classes, ["(Nenhum)"] + bgs


try:
    races, classes, backgrounds = load_options()
    backend_ok = True
except Exception:
    races, classes, backgrounds = [], [], ["(Nenhum)"]
    backend_ok = False

# ── Sidebar ────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("📋 Configurar Personagem")

    if not backend_ok:
        st.error("Backend indisponível. Verifique se os containers estão rodando.")
        st.stop()

    char_type     = st.radio("Tipo", ["Personagem", "NPC"], horizontal=True)
    char_mode     = st.radio("Modo de Geração", ["Simples", "Apelão"], horizontal=True)
    name          = st.text_input("Nome", placeholder="Deixe vazio para gerar automaticamente")
    race          = st.selectbox("Raça", races)
    char_class    = st.selectbox("Classe", classes)
    level         = st.slider("Nível", 1, 20, 1)
    alignment     = st.selectbox("Alinhamento", ALIGNMENTS, index=4)
    bg_choice     = st.selectbox("Antecedente", backgrounds)
    extra_details = st.text_area("Detalhes adicionais (opcional)", height=100,
                                 placeholder="Ex: cicatriz no rosto, fala pouco...")
    st.divider()
    gerar_btn = st.button("✨ Gerar Personagem", type="primary")

# ── Gerar personagem ───────────────────────────────────────────────────────
if gerar_btn:
    with st.spinner("Gerando personagem… pode levar até 60 s."):
        try:
            resp = requests.post(
                f"{BACKEND_URL}/api/v1/generate",
                json={
                    "type":          char_type.lower(),
                    "name":          name.strip() or None,
                    "race":          race,
                    "char_class":    char_class,
                    "level":         level,
                    "alignment":     alignment,
                    "background":    None if bg_choice == "(Nenhum)" else bg_choice,
                    "extra_details": extra_details.strip() or None,
                    "mode":          "apelao" if char_mode == "Apelão" else "simples",
                },
                timeout=180,
            )
            resp.raise_for_status()
            result = resp.json()
            st.session_state.char_data      = result
            st.session_state.sheet_png      = None
            st.session_state.vault_msg      = None
            st.session_state.portrait_bytes = None
        except Exception as e:
            st.error(f"Erro ao gerar personagem: {e}")
            st.stop()

# ── Tela inicial ───────────────────────────────────────────────────────────
if st.session_state.char_data is None:
    st.info("Configure os parâmetros na barra lateral e clique em **✨ Gerar Personagem**.")
    st.stop()

# ── Resultados ─────────────────────────────────────────────────────────────
data       = st.session_state.char_data
sheet_txt  = data.get("sheet", "")
img_prompt = data.get("image_prompt", "")
char_name  = sheet_txt.split("\n")[0].lstrip("# ").strip() or "personagem"

col_sheet, col_img = st.columns([3, 2], gap="large")

# ── Coluna esquerda: ficha markdown ───────────────────────────────────────
with col_sheet:
    st.markdown(sheet_txt)

# ── Coluna direita: retrato + prompt ──────────────────────────────────────
with col_img:
    if st.session_state.portrait_bytes:
        st.image(st.session_state.portrait_bytes, caption=char_name, use_container_width=True)
    else:
        st.info("Nenhuma imagem. Faça upload abaixo para adicionar à ficha visual.")

    st.markdown("##### 🎨 Prompt para geração de imagem")
    st.caption("Use em ChatGPT, Midjourney, Leonardo.ai ou qualquer gerador de imagem.")
    st.text_area(
        label="prompt_img",
        value=img_prompt or "— Prompt não disponível. Gere o personagem novamente. —",
        height=200,
        label_visibility="collapsed",
        key="prompt_display",
    )

    st.divider()

    st.markdown("##### 📁 Upload da imagem do personagem")
    uploaded = st.file_uploader(
        label="upload_img",
        type=["png", "jpg", "jpeg", "webp"],
        label_visibility="collapsed",
        key="uploader",
    )
    if uploaded is not None:
        new_bytes = uploaded.read()
        if new_bytes:
            st.session_state.portrait_bytes = new_bytes

# ── Botões de ação (fora das colunas para garantir renderização) ──────────
st.divider()

portrait_b64 = (
    base64.b64encode(st.session_state.portrait_bytes).decode()
    if st.session_state.portrait_bytes else None
)

col_btn1, col_btn2 = st.columns(2)

with col_btn1:
    vault_btn = st.button("📚 Salvar no Vault", key="btn_vault")

with col_btn2:
    ficha_btn = st.button("🖨️ Criar Ficha Visual", key="btn_ficha")

if vault_btn:
    try:
        r = requests.post(
            f"{BACKEND_URL}/api/v1/save-to-vault",
            json={"sheet": sheet_txt, "image_base64": portrait_b64},
            timeout=30,
        )
        r.raise_for_status()
        st.session_state.vault_msg = f"✅ Salvo: D&D 5e › Personagens e NPCs › {char_name}"
        st.session_state.sheet_png = None
    except Exception as e:
        st.session_state.vault_msg = f"❌ Erro ao salvar: {e}"

if ficha_btn:
    try:
        r = requests.post(
            f"{BACKEND_URL}/api/v1/render-sheet",
            json={"sheet": sheet_txt, "image_base64": portrait_b64},
            timeout=60,
        )
        r.raise_for_status()
        st.session_state.sheet_png = r.content
        st.session_state.vault_msg = None
    except Exception as e:
        st.session_state.vault_msg = f"❌ Erro ao renderizar ficha: {e}"

if st.session_state.vault_msg:
    if "✅" in st.session_state.vault_msg:
        st.success(st.session_state.vault_msg)
    else:
        st.error(st.session_state.vault_msg)

# ── Ficha visual renderizada ──────────────────────────────────────────────
if st.session_state.sheet_png:
    st.subheader("📜 Ficha Preenchida")
    st.image(st.session_state.sheet_png, caption=char_name, use_container_width=True)
    st.download_button(
        "⬇️ Baixar Ficha PNG",
        data=st.session_state.sheet_png,
        file_name=f"ficha_{char_name.replace(' ', '_')}.png",
        mime="image/png",
    )
