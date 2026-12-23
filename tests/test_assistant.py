import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

RACINE = Path(__file__).parents[1]
sys.path.insert(0, str(RACINE / "src"))
from assistant import REFUS, Assistant, controler, extraire, ollama  # noqa: E402
from corpus import Passage, charger, decouper  # noqa: E402

P = [Passage("doc", "Budget", "Le budget est de 850 millions."), Passage("doc", "Durée", "La mission dure 45 jours.")]


@pytest.fixture(scope="module")
def assistant():
    return Assistant(RACINE / "documents")


def test_decoupage_garde_les_sections():
    r = decouper("# Titre\n## A\nUn texte.\n## B\nAutre texte.", "d")
    assert [(p.section, p.texte) for p in r] == [("A", "Un texte."), ("B", "Autre texte.")]


def test_section_longue_coupee_avec_phrase_commune():
    r = decouper("## A\n" + " ".join(f"Phrase numéro {i} du document." for i in range(40)), "d", taille_max=200)
    assert len(r) > 1 and all(len(p.texte) < 260 for p in r)
    assert r[1].texte.startswith(r[0].texte.split(". ")[-1][:20])


def test_reponse_sourcee(assistant):
    r = assistant.demander("Combien de points d'eau ont été construits ?")
    assert "36" in r.texte and r.sources[0][1].section == "Efficacité" and not r.alertes


def test_refuse_hors_sujet(assistant):
    r = assistant.demander("Qui a peint la Joconde ?")
    assert r.texte == REFUS and not r.sources


def test_question_vide(assistant):
    assert assistant.demander("  ").texte == REFUS


def test_controle_des_reponses():
    assert controler("Le budget est de 850 millions [1].", P) == []
    assert "Nombres absents" in controler("Le budget est de 900 millions [1].", P)[0]
    assert "aucune source" in controler("Le budget est élevé.", P)[0]
    assert "n'existe pas" in controler("La mission dure 45 jours [7].", P)[0]


def test_lecture_word_et_pdf(tmp_path):
    from docx import Document
    d = Document()
    d.add_heading("Budget", 1)
    d.add_paragraph("Le budget est de 850 millions.")
    d.save(tmp_path / "a.docx")
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.figure import Figure
    with PdfPages(tmp_path / "b.pdf") as pdf:
        fig = Figure()
        fig.text(0.1, 0.5, "La mission dure 45 jours.")
        pdf.savefig(fig)
    r = {p.document: p for p in charger(tmp_path)}
    assert r["a"].section == "Budget" and "850" in r["a"].texte
    assert r["b"].section == "Page 1" and "45" in r["b"].texte


def test_dossier_vide(tmp_path):
    with pytest.raises(ValueError):
        charger(tmp_path)


def test_echange_avec_ollama():
    recu = {}

    class Faux(BaseHTTPRequestHandler):
        def do_POST(self):
            recu.update(json.loads(self.rfile.read(int(self.headers["Content-Length"]))), chemin=self.path)
            corps = json.dumps({"message": {"content": "La mission dure 45 jours [2]."}}).encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(corps)

        def log_message(self, *a):
            pass

    s = HTTPServer(("127.0.0.1", 0), Faux)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        r = ollama("mistral", f"http://127.0.0.1:{s.server_port}")("Quelle durée ?", P)
    finally:
        s.shutdown()
    assert r == "La mission dure 45 jours [2]."
    assert recu["chemin"] == "/api/chat" and recu["model"] == "mistral"
    assert "850 millions" in recu["messages"][1]["content"]


def test_extraits_cites():
    r = extraire("Combien de jours dure la mission ?", P)
    assert "La mission dure 45 jours. [2]" in r


def test_interface():
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(RACINE / "application.py"), default_timeout=60).run()
    app.text_input[0].set_value("Qui a peint la Joconde ?").run()
    assert not app.exception
