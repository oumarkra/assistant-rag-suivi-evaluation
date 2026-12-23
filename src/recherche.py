"""Recherche hybride : mots exacts (BM25) et ressemblance de forme (n-grammes de lettres)."""
import re
import unicodedata

import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer

MOTS_VIDES = set("""a ai au aux avec c ce ces cette combien comment d dans de des du elle elles en est et etre fait faire faut il ils
je l la le les leur leurs mais n ne nos notre on ont ou par pas peut plus pour pourquoi qu quand que quel quelle quelles quels
qui quoi s sa se ses si son sont sur t un une vers veut dire y""".split())
SYNONYMES = {
    "baseline": "reference", "endline": "finale", "focus": "groupe discussion", "group": "groupe discussion",
    "kobo": "kobotoolbox mobile", "internet": "connexion reseau", "enfant": "mineur", "anonymiser": "noms code separes",
    "paye": "paiement tranches", "paiement": "tranches", "croiser": "triangulation", "durer": "durabilite continuer",
    "handicapes": "handicap", "triche": "alerte controle", "coute": "cout", "interroger": "echantillon repondants",
}


def simplifier(texte):
    t = unicodedata.normalize("NFKD", texte.lower().replace("’", "'"))
    return "".join(c for c in t if not unicodedata.combining(c))


def _racine(m):
    for fin in ("ements", "ement", "ations", "ation", "es", "s", "e"):
        if m.endswith(fin) and len(m) - len(fin) >= 4:
            return m[:-len(fin)]
    return m


def jetons(texte, synonymes=False):
    mots = [m for m in re.findall(r"[a-z0-9]+", simplifier(texte)) if m not in MOTS_VIDES]
    if synonymes:
        mots += [s for m in mots for s in SYNONYMES.get(m, "").split()]
    return [_racine(m) for m in mots]


class Index:
    def __init__(self, passages, seuil=0.30):
        self.passages, self.seuil = passages, seuil
        textes = [f"{p.section}. {p.section}. {p.texte}" for p in passages]
        sacs = [jetons(t) for t in textes]
        self.vocabulaire = {j for s in sacs for j in s}
        self.bm25 = BM25Okapi(sacs)
        self.tfidf = TfidfVectorizer(preprocessor=simplifier, analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
        self.matrice = self.tfidf.fit_transform(textes)

    def couverture(self, question):
        """Part des mots importants de la question qui existent dans le corpus."""
        mots = [m for m in re.findall(r"[a-z0-9]+", simplifier(question)) if m not in MOTS_VIDES]
        connus = sum(any(_racine(v) in self.vocabulaire for v in [m, *SYNONYMES.get(m, "").split()]) for m in mots)
        return connus / len(mots) if mots else 0.0

    def scores(self, question, methode="hybride"):
        mots = np.asarray(self.bm25.get_scores(jetons(question, synonymes=True)))
        forme = (self.matrice @ self.tfidf.transform([question]).T).toarray().ravel()
        if methode == "mots":
            return mots
        if methode == "forme":
            return forme

        def rang(s):
            r = np.empty(len(s))
            r[np.argsort(-s, kind="stable")] = np.arange(len(s))
            return r
        return 1 / (10 + rang(mots)) + 1 / (10 + rang(forme))

    def chercher(self, question, k=3, methode="hybride"):
        s = self.scores(question, methode)
        return [(self.passages[i], float(s[i])) for i in np.argsort(-s, kind="stable")[:k]]

    def est_couverte(self, question):
        """Faux si la question sort du corpus : l'assistant préfère alors ne pas répondre."""
        return self.couverture(question) > self.seuil
