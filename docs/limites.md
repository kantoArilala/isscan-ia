# Analyse des limites et pistes d'amélioration — ISSCAN-IA

- **Branche :** `docs/limites`
- **Fichier :** `docs/limites.md`
- **Sources consultées :** `README.md`, `drift_summary.json`

## 1. Synthèse exécutive

Ce projet démontre l'intégration d'un pipeline MLOps de bout en bout (DVC, RDKit, scikit-fingerprints, scikit-learn, MLflow, FastAPI, Gradio/Hugging Face Spaces, Evidently AI) pour la prédiction de la cancérogénicité expérimentale chez le rat à partir de structures SMILES. En revanche, il ne constitue pas un outil toxicologique prêt pour un usage clinique, réglementaire ou décisionnel en production.

## 2. Limites identifiées

### 2.1 Taille et composition du jeu de données
- Le jeu initial compte **854 fiches**, ramenées à **838 structures moléculaires** après nettoyage (503 positives, 335 négatives ; 12 écartées pour examen, 4 regroupées).
- Seules **671 structures** alimentent le développement (validation croisée stratifiée et groupée en 5 plis), tandis que **167 molécules** restent réservées au test final indépendant.
- Le déséquilibre de classes (environ 60 % positives / 40 % négatives) et le volume modeste accroissent la sensibilité au bruit expérimental et le risque de surapprentissage.
- Le choix des variables filtrées (441 variables retenues après réentraînement) s'appuie sur une comparaison préalable sur l'ensemble de développement, ce qui limite l'indépendance de l'estimation actuelle.

### 2.2 Validité biologique et interprétation des scores
- Les étiquettes proviennent d'observations de **cancérogénicité expérimentale chez le rat** : elles ne se transposent pas directement à l'humain (métabolisme, toxicocinétique et protocoles différents).
- Les scores retournés sont des sorties de classification **non calibrées** ; ils ne représentent ni un diagnostic ni une probabilité absolue de cancer.
- L'identité de certaines substances reste à vérifier et le **domaine d'applicabilité** (AD) n'est pas évalué.

### 2.3 Performances du modèle
- En validation croisée sur le développement, la régression logistique équilibrée atteint **62,40 %** d'exactitude équilibrée moyenne ($\pm 4{,}67$ points d'écart-type), **63,19 %** d'exactitude moyenne et **68,45 %** de F1-score (classe positive), contre **50,00 %** pour la baseline majoritaire.
- L'écart avec les autres modèles explorés reste faible (62,80 % pour Random Forest, 60,55 % pour le SVM RBF), et l'absence d'évaluation finale gelée sur les 167 molécules empêche de confirmer la généralisation réelle.

### 2.4 Saisie SMILES et robustesse chimique
- Bien que l'API rejette les entrées invalides ou ambiguës en **HTTP 422**, les cas limites chimiques (tautomères, sels, mélanges non résolus, stéréochimie, structures hors domaine de similarité Tanimoto) restent sensibles aux règles de standardisation.
- Une molécule syntaxiquement valide pour RDKit peut donc produire une prédiction peu fiable si elle s'éloigne fortement de l'espace chimique d'entraînement.

### 2.5 Monitoring hors ligne et limites MLOps
L'analyse Evidently AI enregistrée dans `drift_summary.json` porte uniquement sur **4 descripteurs physicochimiques** (comparaison entraînement vs validation du 1er pli) et ne contient aucun test automatisé (`"tests": []`) :

| Variable / Métrique | Méthode / Seuil | Valeur observée | Statut |
|---|---|---:|---|
| `DriftedColumnsCount` | `drift_share = 0.5` | 1,0 (part : 0,25) | Sous le seuil global (25 % < 50 %) |
| `MolWt` | K-S `p_value` ($\le 0{,}05$) | 0,2272 | Pas de dérive |
| `MolLogP` | K-S `p_value` ($\le 0{,}05$) | 0,1531 | Pas de dérive |
| `NumHeteroAtoms` | K-S `p_value` ($\le 0{,}05$) | 0,7665 | Pas de dérive |
| `NumAromaticRings` | Chi-square `p_value` ($\le 0{,}05$) | 0,000783 | **Dérive détectée** |

- **Absence de télémétrie continue :** aucune collecte de requêtes en production, aucune alerte automatisée et aucun suivi de dérive sur les **4 860 empreintes Klekota–Roth**.
- **Reproductibilité / stockage :** aucun stockage DVC distant n'est configuré, et la dualité d'exécution (CPU côté FastAPI / GPU côté interface Gradio) exige une vigilance particulière sur la cohérence numérique.

## 3. Améliorations réalistes proposées

### Court terme
1. **Étendre la suite de tests SMILES :** ajouter des cas couvrant sels, mélanges, tautomères, stéréochimie et molécules hors domaine.
2. **Introduire un indicateur de domaine d'applicabilité :** calculer la similarité Tanimoto maximale (empreintes Morgan) par rapport au jeu de développement et signaler un avertissement lorsque le score est faible.
3. **Enrichir `drift_summary.json` :** ajouter des tests Evidently explicites (`tests`) et documenter la cause de la dérive sur `NumAromaticRings`.

### Moyen terme
1. **Évaluation finale unique :** exécuter une passe unique et tracée sur les **167 molécules réservées** après gel définitif du protocole.
2. **Calibration des scores :** évaluer une calibration probabiliste (Platt / isotonique) en tenant compte du déséquilibre et du regroupement structural.
3. **Monitoring et stockage MLOps :** configurer un remote DVC, journaliser les métriques anonymisées de requêtes et étendre le suivi de dérive aux empreintes critiques.

## 4. Conclusion

Les limites observées confirment la valeur pédagogique et architecturale du projet ISSCAN-IA, tout en rappelant qu'une dérive ciblée (ici sur `NumAromaticRings`), un jeu de données restreint et l'absence de calibration interdisent toute interprétation toxicologique directe. La priorité suivante consiste à verrouiller l'évaluation indépendante et le contrôle du domaine d'applicabilité.