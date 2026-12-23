# Assistant RAG pour le suivi-évaluation

Un assistant qui répond en français à des questions sur des documents de projet (termes de référence, guides, rapports). Il cite ses sources, et préfère ne pas répondre quand l'information semble absente des documents.

*A French-language RAG assistant for monitoring and evaluation documents: hybrid search, cited sources, answer checks, and a local LLM option so documents stay on the user's computer.*

## Le problème

Un chargé de suivi-évaluation passe beaucoup de temps à chercher un chiffre ou une règle dans des dizaines de pages. Un modèle de langage seul répond vite, mais il peut inventer. Cet assistant ne s'appuie que sur les documents fournis, et contrôle la réponse avant de l'afficher.

## Fonctionnement

1. **Découpage** des documents (Markdown, texte, PDF, Word) par section.
2. **Recherche hybride** : mots exacts (BM25) et ressemblance de forme (n-grammes de lettres), puis fusion des deux classements.
3. **Filtre** : si la question n'a presque aucun mot en commun avec le corpus, l'assistant refuse de répondre.
4. **Rédaction**, au choix :
   - par extraits, sans IA générative (mode par défaut) ;
   - par un modèle local avec [Ollama](https://ollama.com), sans envoi des documents sur internet.
5. **Contrôle** : une alerte s'affiche si la réponse ne cite rien, cite un extrait inexistant ou contient un nombre absent des sources.

## Résultats

Les questions de **réglage** ont servi à mettre l'outil au point. Les questions de **contrôle** ont été écrites ensuite et n'ont servi à aucun réglage : ce sont elles qui donnent le score à retenir.

| Mesure | Réglage (36 questions) | Contrôle (18 questions) |
|---|---:|---:|
| Bon passage en première position | 94 % | **78 %** |
| Bon passage dans les trois premiers | 97 % | **94 %** |
| Questions hors sujet refusées | 11 sur 12 | **5 sur 8** |
| Questions valables refusées à tort | 0 | **0** |

## Utilisation

```bash
pip install -r requirements.txt
python src/assistant.py "Combien de points d'eau ont été construits ?"
streamlit run application.py        # interface web
python src/evaluer.py               # recalcule les scores
python -m pytest                    # tests
```

Avec un modèle local : `ollama pull mistral`, puis `python src/assistant.py "..." --modele mistral`.

Pour utiliser vos documents, remplacez le contenu du dossier `documents`.

## Limites

- Le corpus de démonstration est petit : 4 documents, 25 passages, rédigés pour ce projet. Le projet EAU-ÉCOLE est **fictif**.
- Le refus repose sur les mots de la question. Une question hors sujet qui emploie le vocabulaire du corpus peut passer le filtre.
- Sur les questions de contrôle, la recherche hybride ne fait pas mieux que la ressemblance de forme seule (83 % en première position). L'échantillon est trop petit pour trancher.
- La recherche ne comprend pas le sens : un synonyme absent du petit dictionnaire peut être manqué. Des vecteurs sémantiques seraient la prochaine étape.
- La qualité de rédaction avec Ollama n'a pas été mesurée. Seul l'échange technique est testé, avec un serveur simulé.
- Le contrôle des nombres ne détecte pas une phrase fausse qui ne contient aucun chiffre.
