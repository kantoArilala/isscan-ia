# Tests de l’API

| | |
|---|---|
| **API testée** | Swagger : <https://kantoarilala-isscan-ia.hf.space/docs> |
| **Routes testées** | `GET /health`, `GET /metrics`, `POST /predict` |

## 1. Objectif

Vérifier les routes principales de l’API déployée : son état de santé, les métriques du modèle, une prédiction avec un SMILES valide et le rejet d’un SMILES invalide. Les codes HTTP et les réponses ci-dessous sont ceux réellement reçus lors des requêtes.

## 2. Résumé des résultats

| # | Méthode et route | Entrée | Code HTTP | Résultat observé |
|---|---|---|---:|---|
| 1 | `GET /health` | Aucune | **200** | `status: ok`, `variables: 441` |
| 2 | `GET /metrics` | Aucune | **200** | Métriques du jeu de données et de validation croisée renvoyées |
| 3 | `POST /predict` | `{"smiles":"CCO"}` | **200** | Éthanol accepté, classe positive, score `0.5839` |
| 4 | `POST /predict` | `{"smiles":"not_a_smiles"}` | **422** | SMILES illisible, entrée rejetée |

## 3. Détail des tests

### Test 1 : état de santé (`GET /health`)

**Code HTTP : 200**

Réponse observée :

```json
{"status":"ok","variables":441}
```

L’API indique qu’elle fonctionne (`ok`) et qu’elle dispose de 441 variables finales.

### Test 2 : métriques (`GET /metrics`)

**Code HTTP : 200**

La route a renvoyé les champs suivants :

```json
{
  "n_structures": 838,
  "n_dev": 671,
  "n_test_pfe_non_evalue": 167,
  "n_variables_finales": 441,
  "n_features_initiales": 4864,
  "mean_cv_balanced_accuracy": 0.6239858490566037,
  "std_cv_balanced_accuracy": 0.046735262075807193,
  "mean_cv_accuracy": 0.6319292426755114,
  "mean_cv_f1": 0.6844828690937783,
  "baseline_balanced_accuracy": 0.5,
  "confusion_cv": [[156, 112], [135, 268]],
  "data_sha256": "31f8f18c2ccd93ece6cd51b8a243caa2a8bac9947b9bf7703adb174a1438e1a3",
  "evaluation": "Validation croisée groupée, développement uniquement. Choix provisoire issu de 04 ; pas un test indépendant."
}
```

Cela confirme que les métriques sont accessibles. La balanced accuracy moyenne observée en validation croisée groupée est d’environ **0,624**, au-dessus de la baseline indiquée de **0,5**. Le champ `evaluation` précise que ces résultats viennent du développement et ne constituent pas un test indépendant.

### Test 3 : prédiction valide (`POST /predict`)

Corps envoyé :

```json
{"smiles":"CCO"}
```

**Code HTTP : 200**

Réponse observée :

```json
{
  "smiles_clean": "CCO",
  "classe_predite": 1,
  "libelle": "positive",
  "score_modele_classe_positive": 0.5839,
  "descripteurs": {
    "MolWt": 46.069,
    "MolLogP": -0.0014,
    "NumAromaticRings": 0.0,
    "NumHeteroAtoms": 1.0
  },
  "avertissement": "Score du modèle non calibré, pas une probabilité de danger ni un diagnostic humain."
}
```

L’API accepte le SMILES de l’éthanol et renvoie une classe positive (classe `1`) avec un score de modèle de `0.5839`. L’avertissement indique explicitement que ce score n’est pas une probabilité de danger ni un diagnostic.

### Test 4 : prédiction invalide (`POST /predict`)

Corps envoyé :

```json
{"smiles":"not_a_smiles"}
```

**Code HTTP : 422**

Réponse observée :

```json
{"detail":"Structure à examiner : SMILES illisible"}
```

Le code **422 Unprocessable Entity** signifie que la requête a été reçue, mais que son contenu ne peut pas être traité comme un SMILES valide. L’API rejette l’entrée et fournit une explication au lieu de renvoyer une prédiction.

## 4. Conclusion

Les quatre routes testées ont répondu comme attendu : `/health` et `/metrics` renvoient **200**, le SMILES valide `CCO` produit une prédiction avec **200**, et le SMILES illisible est refusé avec **422**. La route `/metrics` rappelle que les performances affichées proviennent de la validation croisée sur le développement et ne représentent pas une évaluation indépendante.
