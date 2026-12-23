"""Mesure la recherche (le bon passage est-il trouvé ?) et le refus des questions hors sujet.

Le jeu « réglage » a servi à mettre l'outil au point. Le jeu « contrôle » a été écrit
ensuite et n'a servi à aucun réglage : c'est lui qui donne le score à retenir.
"""
import json
from pathlib import Path

from corpus import charger
from recherche import Index


def recherche(index, questions, methode):
    rangs = []
    for x in questions:
        ordre = [(p.document, p.section) for p, _ in index.chercher(x["question"], len(index.passages), methode)]
        rangs.append(ordre.index((x["document"], x["section"])) + 1)
    n = len(rangs)
    return {"bon_passage_en_1er": round(sum(r == 1 for r in rangs) / n, 3),
            "bon_passage_dans_les_3": round(sum(r <= 3 for r in rangs) / n, 3),
            "rang_reciproque_moyen": round(sum(1 / r for r in rangs) / n, 3)}


def main():
    q = json.loads(Path("evaluation/questions.json").read_text(encoding="utf-8"))
    index = Index(charger("documents"))
    res = {"passages": len(index.passages)}
    for nom, dedans, dehors in (("reglage", "dans_le_corpus", "hors_corpus"), ("controle", "controle", "hors_corpus_controle")):
        refus = [x for x in q[dehors] if not index.est_couverte(x)]
        a_tort = [x["question"] for x in q[dedans] if not index.est_couverte(x["question"])]
        res[nom] = {"questions": len(q[dedans]), "questions_hors_sujet": len(q[dehors]),
                    "refus_justifies": len(refus), "refus_a_tort": len(a_tort),
                    **{m: recherche(index, q[dedans], m) for m in ("mots", "forme", "hybride")}}
        print(nom, "non refusées :", [x for x in q[dehors] if x not in refus], "| refusées à tort :", a_tort)
    Path("evaluation/resultats.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
