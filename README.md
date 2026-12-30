---
title: ISSCAN - Projet IA
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: "6.34.0"
python_version: "3.12"
app_file: space_app.py
pinned: false
---

# Groupe 2 — Classroom 1

| Matricule | Nom et prénoms |
|---|---|
| 1591 H-F | RAVELOSON Tsiory Fanantenana |
| 1630 H-F | RAKOTONIRINAMPIJORO Rojoniaina Claudius |
| 1663 H-F | ANDRIANJAFIMANANA Tsiriniaina Mathieu |
| 1687 H-F | RAKOTOARIJAONA Malalanantenaina Antsa Fihobiana |
| 1698 H-F | NATOLOTRINIAVO Tafitasoa Thierry |
| 1706 H-F | RAJAONARIVONY Kanto Arilala  |

---

# Prédiction de la cancérogénicité à partir de caractéristiques moléculaires

**Projet final — Matière Intelligence Artificielle**

## 1. Contexte et objectif

Notre projet consiste à mettre en œuvre une chaîne complète de machine learning, depuis la préparation des données jusqu'à l'exposition d'un modèle de classification dans une application web.

Nous nous intéressons à la prédiction de la classe de cancérogénicité expérimentale chez le rat à partir de la structure chimique des molécules du jeu de données ISSCAN. Cette réalisation s'appuie sur le travail de préparation et de caractérisation moléculaire de notre projet de fin d'année. Elle se concentre sur l'intégration des différentes étapes d'un pipeline MLOps.

L'application reçoit une structure moléculaire au format SMILES et renvoie une classe prédite (positive ou négative), accompagnée d'un score du modèle.

**Dépôt :** [kantoArilala/isscan-ia](https://github.com/kantoArilala/isscan-ia) · **Démonstration :** [Space ISSCAN](https://huggingface.co/spaces/kantoarilala/isscan-ia).

## 2. Architecture du pipeline

| Étape | Outil | Rôle dans le projet |
|---|---|---|
| Préparation des données | DVC, RDKit | Organisation des étapes, traçabilité des fichiers, nettoyage et standardisation des SMILES. |
| Extraction des variables | RDKit, scikit-fingerprints | Calcul de 4 descripteurs physicochimiques et de 4 860 motifs Klekota–Roth. |
| Entraînement | scikit-learn | Sélection des variables, validation croisée et régression logistique. |
| Suivi des expériences | MLflow | Enregistrement des paramètres, scores et artefacts de l'entraînement. |
| Exposition du modèle | FastAPI | Mise à disposition d'un endpoint de prédiction. |
| Intégration et livraison | GitHub Actions, Docker | Tests automatisés, construction de l'image et déploiement configurable. |
| Hébergement | Hugging Face Spaces | Hébergement gratuit avec le SDK Gradio et l’API FastAPI sur le port 7860. |
| Monitoring | Evidently AI | Analyse de dérive sur un exemple de données de validation. |

Le schéma d’architecture figure dans le dépôt GitHub (`architecture_pipeline.png`). Le pipeline DVC comprend quatre étapes : **prepare → features → train → monitor**. Les dépendances et les empreintes de fichiers sont enregistrées dans `dvc.yaml` et `dvc.lock`.

## 3. Données et prétraitement

Le jeu de données initial contient 854 fiches. Après correction documentée des SMILES illisibles, retrait des fragments accessoires, standardisation et traitement des représentations identiques, il reste 838 structures moléculaires : 503 positives et 335 négatives. Douze fiches ont été mises à part pour examen et quatre fiches ont été regroupées avec leur structure représentative.

La cible `Target` est issue du résultat de l'étude expérimentale : 0 pour la classe négative et 1 pour la classe positive. Les colonnes expérimentales qui renseignent directement cette cible, ainsi que les identifiants et métadonnées, ne sont pas utilisées comme variables prédictives.

Les variables numériques sont calculées à partir des SMILES nettoyés :

- `MolWt` : masse moléculaire ;
- `MolLogP` : estimation de l'affinité relative pour un milieu aqueux ou lipidique ;
- `NumAromaticRings` : nombre d'anneaux aromatiques ;
- `NumHeteroAtoms` : nombre d'atomes autres que le carbone et l'hydrogène ;
- empreintes Klekota–Roth : 4 860 indicateurs binaires de présence de motifs prédéfinis.

## 4. Sélection et entraînement

Afin de préserver le jeu de test réservé à notre projet de fin d'année, nous utilisons seulement les **671 structures de développement**. Les 167 structures restantes ne participent ni à l'entraînement ni à l'évaluation de cette démonstration.

Nous effectuons une validation croisée stratifiée et groupée en cinq plis. Le regroupement s'appuie sur la similarité structurale (empreintes Morgan, similarité Tanimoto d'au moins 0,60), afin de maintenir les structures très proches dans le même ensemble.

Dans chaque pli, nous effectuons la sélection uniquement sur la partie entraînement :

1. Retrait des motifs quasi constants (une valeur doit apparaître sur au moins 1 % des lignes).
2. Retrait des motifs fortement redondants (corrélation absolue supérieure à 0,95).
3. Classement des motifs restants selon leur association avec la cible (test chi²).

Les quatre descripteurs sont conservés, puis standardisés à partir des données d'entraînement. Le modèle de démonstration est une régression logistique équilibrée (`class_weight="balanced"`). Après les cinq tours de validation, la sélection et le modèle sont réentraînés sur l'ensemble de développement, ce qui produit un modèle utilisant **441 variables**.

### Comparaison exploratoire des algorithmes

En complément du modèle de démonstration, nous avons comparé la régression logistique, Random Forest et le SVM à noyau RBF à une référence majoritaire, dans la branche [`experiment/comparaison-modeles`](https://github.com/kantoArilala/isscan-ia/tree/experiment/comparaison-modeles). Les quatre configurations utilisent les mêmes 671 structures de développement, les mêmes cinq plis de validation croisée et une sélection des variables effectuée sur la partie entraînement de chaque pli. Les 167 structures réservées ne participent pas à cette comparaison. Les paramètres et les métriques de chaque configuration ont été enregistrés séparément dans MLflow.

L'exactitude équilibrée moyenne est de 62,80 % pour Random Forest, 62,40 % pour la régression logistique, 60,55 % pour le SVM et 50,00 % pour la référence majoritaire. La régression logistique demeure le modèle déployé : elle a été choisie initialement pour sa simplicité et la démonstration du pipeline MLOps, et l'écart de 0,40 point avec Random Forest ne permet pas d'établir une supériorité. Les résultats détaillés figurent dans le [rapport de comparaison](https://github.com/kantoArilala/isscan-ia/blob/49350d3651f3170b41d68142e6d4665401320930/docs/comparaison_modeles.md).

## 5. Résultats

| Indicateur | Valeur |
|---|---:|
| Exactitude équilibrée moyenne en validation croisée | 62,40 % |
| Écart-type de l'exactitude équilibrée | 4,67 points |
| Exactitude moyenne | 63,19 % |
| F1-score moyen (classe positive) | 68,45 % |
| Exactitude équilibrée de la baseline majoritaire | 50,00 % |

L'exactitude équilibrée calcule la moyenne du taux de bonnes prédictions de chaque classe. Elle permet de prendre en compte les deux classes, malgré leurs effectifs différents. Le modèle améliore ce score par rapport à une baseline qui prédit systématiquement la classe majoritaire.

Ces résultats correspondent à la validation sur l'ensemble de développement. Le choix des variables filtrées provient d'une comparaison préalable sur cet ensemble ; il ne s'agit donc pas d'une estimation indépendante sur le jeu de test final.

Les rapports et paramètres sont enregistrés dans `reports/`. MLflow conserve les paramètres, métriques et artefacts de chaque entraînement. Le fichier sérialisé `model.pkl` contient le modèle entraîné et la liste des variables retenues.

## 6. API de prédiction

L'API reproduit les étapes de nettoyage et d'extraction des caractéristiques employées à l'entraînement. Elle sélectionne les colonnes attendues par le modèle et renvoie la classe prédite.

| Méthode | Endpoint | Fonction |
|---|---|---|
| GET | `/` | Interface web de démonstration |
| GET | `/health` | État du service |
| GET | `/metrics` | Résultats de validation |
| GET | `/docs` | Documentation Swagger |
| POST | `/predict` | Prédiction à partir d'un SMILES |

Exemple de corps de requête :

```json
{"smiles": "c1ccccc1"}
```

Pour une structure invalide ou ambiguë, l'API retourne un code HTTP 422. Les cinq tests automatisés portent sur le chargement du modèle, l'interface, une prédiction valide, un SMILES invalide et un mélange non résolu.

## 7. Reproductibilité

L'environnement utilise Python 3.12. Les versions des principales bibliothèques sont précisées dans `requirements.txt`. L'API peut être exécutée localement avec :

```bash
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 0.0.0.0 --port 7860
```

La documentation interactive est disponible à l'adresse `http://localhost:7860/docs`.

Pour reproduire la chaîne d'entraînement et de monitoring :

```bash
python -m pip install -r requirements-dev.txt
dvc repro -f
dvc dag
dvc status
python -m unittest test_api -v
```

Le suivi des expérimentations est consultable dans l'interface locale MLflow à partir du dossier généré `mlruns` (avec `MLFLOW_ALLOW_FILE_STORE=true` dans l'environnement et `mlflow ui --backend-store-uri ./mlruns --port 5000`). Le résumé de l'entraînement effectué est fourni dans `mlflow_summary.json`. Les données et artefacts du pipeline sont conservés dans le dépôt ; aucun stockage DVC distant n'est configuré.

## 8. Livraison et monitoring

Le Dockerfile définit l'environnement d'exécution de l'API. Le workflow GitHub Actions lance les tests, construit l'image et vérifie son démarrage. Une étape de déploiement sur le Space Gradio est prévue lorsque les paramètres `HF_SPACE_REPO` et `HF_TOKEN` sont configurés dans GitHub Actions. Le Space public [kantoarilala/isscan-ia](https://huggingface.co/spaces/kantoarilala/isscan-ia) utilise le SDK Gradio : l’option Docker étant payante pour ce compte, nous conservons le Dockerfile pour la construction de l’image dans GitHub Actions, tandis que le Space gratuit utilise Gradio sur ZeroGPU. Les fonctions de préparation et les coefficients du même modèle sont conservés : la régression logistique réalise son calcul linéaire sur GPU dans l’interface, tandis que l’endpoint FastAPI conserve l’inférence scikit-learn sur CPU.

Le monitoring utilise Evidently AI. Le rapport `drift_report.html` (copie du rapport généré dans `reports/`) compare les distributions des quatre descripteurs de l'entraînement et de la validation du premier pli. Il a identifié une dérive sur un des quatre descripteurs selon le seuil du rapport. Il s'agit d'une démonstration hors ligne ; la collecte de requêtes et les alertes en continu ne sont pas encore mises en place.

La préparation des données, l'entraînement, la génération du rapport, l'exécution de DVC et la journalisation MLflow ont été vérifiés localement. Les cinq tests FastAPI ont réussi. Le build Docker et le workflow distant doivent être vérifiés dans GitHub Actions. Le fonctionnement du Space est vérifié après la publication.

## 9. Limites et conclusion

Notre réalisation démontre l'intégration des étapes principales d'un cycle MLOps, mais n'a pas pour objectif de fournir un modèle toxicologique prêt pour un usage réel.

Nous devons encore vérifier certaines identités de substances, approfondir la comparaison des modèles, évaluer le domaine d'applicabilité et procéder à une évaluation finale indépendante. Les classes de cancérogénicité concernent des observations expérimentales chez le rat. Les scores de sortie sont des scores de classification non calibrés, et ne représentent ni un diagnostic ni une probabilité de cancer chez l'humain.

## Références

- D. Guan, K. Fan, I. Spence et S. Matthews (2018), *QSAR ligand dataset for modelling mutagenicity, genotoxicity, and rodent carcinogenicity*. Data in Brief 17, 876–884. [DOI 10.1016/j.dib.2018.01.077](https://doi.org/10.1016/j.dib.2018.01.077). Article publié sous [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Le CSV source fourni est conservé sans modification ; les données nettoyées et variables sont des transformations de ce fichier.
- J. Klekota et F. P. Roth (2008), *Chemical substructures that enrich for biological activity*. Bioinformatics, 24(21), 2518–2525. [PubMed 18784118](https://pubmed.ncbi.nlm.nih.gov/18784118/).
- Documentations : [RDKit](https://www.rdkit.org/docs/), [scikit-fingerprints](https://scikit-fingerprints.readthedocs.io/), [DVC](https://dvc.org/doc), [MLflow](https://mlflow.org/docs/latest/tracking/), [FastAPI](https://fastapi.tiangolo.com/), [Evidently](https://docs.evidentlyai.com/metrics/preset_data_drift), [Hugging Face Spaces](https://huggingface.co/docs/hub/spaces-overview).

L'adaptation du pipeline et de sa documentation a bénéficié d'une assistance IA.
