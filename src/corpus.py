"""Lecture des documents et découpage en passages qui gardent leur titre de section."""
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Passage:
    document: str
    section: str
    texte: str

    @property
    def reference(self):
        return f"{self.document}, section « {self.section} »"


def _lire(chemin: Path) -> str:
    if chemin.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        return "\n\n".join(f"## Page {i}\n{p.extract_text() or ''}" for i, p in enumerate(PdfReader(chemin).pages, 1))
    if chemin.suffix.lower() == ".docx":
        from docx import Document
        return "\n".join(("## " if p.style.name.startswith("Heading") else "") + p.text for p in Document(chemin).paragraphs)
    return chemin.read_text(encoding="utf-8")


def phrases(texte: str) -> list[str]:
    return [p.strip() for p in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ü«])", " ".join(texte.split())) if p.strip()]


def decouper(texte: str, document: str, taille_max: int = 900) -> list[Passage]:
    """Un passage par section ; une section trop longue est coupée entre deux phrases, avec une phrase commune."""
    passages, section, tampon = [], "Introduction", []

    def vider():
        bloc = []
        for ph in phrases(" ".join(tampon)):
            if bloc and sum(map(len, bloc)) + len(ph) > taille_max:
                passages.append(Passage(document, section, " ".join(bloc)))
                bloc = bloc[-1:]
            bloc.append(ph)
        if bloc:
            passages.append(Passage(document, section, " ".join(bloc)))

    for ligne in texte.splitlines():
        titre = re.match(r"#{2,6}\s+(.*)", ligne)
        if titre:
            vider()
            section, tampon = titre.group(1).strip(), []
        elif not ligne.startswith("# "):
            tampon.append(ligne)
    vider()
    return passages


def charger(dossier) -> list[Passage]:
    fichiers = sorted(f for f in Path(dossier).iterdir() if f.suffix.lower() in {".md", ".txt", ".pdf", ".docx"})
    passages = [p for f in fichiers for p in decouper(_lire(f), f.stem)]
    if not passages:
        raise ValueError(f"Aucun texte exploitable dans {dossier}")
    return passages
