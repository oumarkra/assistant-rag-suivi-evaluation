"""Interface web de l'assistant. Lancement : streamlit run application.py"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))
from assistant import Assistant, extraire, ollama  # noqa: E402

st.set_page_config(page_title="Assistant documentaire", page_icon="📄")
st.title("Assistant documentaire en suivi-évaluation")
st.caption("Pose une question : la réponse vient des documents, avec ses sources.")

modele = st.sidebar.text_input("Modèle Ollama (facultatif)", help="Par exemple mistral. Vide : réponse par extraits, sans IA générative.")


@st.cache_resource
def preparer(nom):
    return Assistant(Path(__file__).parent / "documents", ollama(nom) if nom else extraire)


question = st.text_input("Question", placeholder="Combien de points d'eau ont été construits ?")
if question:
    try:
        r = preparer(modele.strip()).demander(question)
    except OSError:
        st.error("Ollama ne répond pas. Vérifiez qu'il est lancé et que le modèle est installé.")
    else:
        st.write(r.texte)
        for a in r.alertes:
            st.warning(a)
        for n, p in r.sources:
            with st.expander(f"[{n}] {p.reference}"):
                st.write(p.texte)
