# Tests de l'interface

| | |
|---|---|
| **Interface testée** | Space Hugging Face : <https://huggingface.co/spaces/kantoarilala/isscan-ia> |
| **Code concerné** | `space_app.py` (interface Gradio, inférence sur ZeroGPU) |

## 1. Objectif

Vérifier que l'interface déployée sur Hugging Face fonctionne correctement : 
- tester les deux exemples proposés dans l'interface (benzène et éthanol)
- tester quelques molécules supplémentaires
- tester une entrée incorrecte, puis noter les résultats réellement obtenus.

## 2. Ce que fait l'interface

L'utilisateur saisit la structure d'une molécule au format **SMILES**. L'application :

1. nettoie et valide le SMILES ;
2. calcule des descripteurs moléculaires avec RDKit ;
3. applique le modèle (une régression logistique scikit-learn, dont le calcul final est exécuté avec PyTorch sur ZeroGPU) ;
4. renvoie un résultat au format JSON.

Le résultat contient : le SMILES nettoyé, la classe prédite (1 = positive, 0 = négative), le score du modèle pour la classe positive, quatre descripteurs (`MolWt`, `MolLogP`, `NumAromaticRings`, `NumHeteroAtoms`) et un avertissement.

> Le score est un score de modèle **non calibré**. Ce n'est ni un diagnostic ni une estimation du risque humain (l'interface le rappelle à chaque résultat).

## 3. Comment utiliser l'interface

1. Ouvrir le Space Hugging Face.
2. Coller ou taper le SMILES de la substance dans la case **Structure moléculaire (SMILES)**.
3. Cliquer sur **Submit**.
4. Lire le résultat dans le cadre **Résultat de classification**.

On peut aussi cliquer sur l'un des deux exemples proposés sous la case de saisie (`c1ccccc1` et `CCO`), puis sur **Submit**.

## 4. Tests réalisés

| # | Substance | SMILES saisi | SMILES nettoyé | Classe | Score (classe positive) |
|---|---|---|---|---|---|
| 1 | Benzène (exemple) | `c1ccccc1` | `c1ccccc1` | 1 – positive | 0,5944 |
| 2 | Éthanol (exemple) | `cco` | `CCO` | 1 – positive | 0,5839 |
| 3 | Éthinylestradiol | `C#C[C@@]1(O)CC[C@]2(C)[C@]1(C)CC[C@]1(C)c3ccc(O)cc3CC[C@@]21C` | identique | 1 – positive | 0,6932 |
| 4 | Urée | `C(N)(N)=O` | `NC(N)=O` | 0 – négative | 0,2193 |
| 5 | 3-Aminotriazole (SMILES incorrect) | `n1c(nnc1)N` | — | — | Structure invalide ou non pris en charge |

### Descripteurs obtenus

| Substance | MolWt | MolLogP | NumAromaticRings | NumHeteroAtoms |
|---|---|---|---|---|
| Benzène | 78,114 | 1,6866 | 1 | 0 |
| Éthanol | 46,069 | -0,0014 | 0 | 1 |
| Éthinylestradiol | 338,491 | 4,5669 | 1 | 2 |
| Urée | 60,056 | -0,9762 | 0 | 3 |

### Détail des tests

**Test 1 : benzène (`c1ccccc1`).** L'interface renvoie la classe positive avec un score de 0,5944. Le SMILES est resté identique après nettoyage. Les descripteurs sont cohérents (un cycle aromatique, aucun hétéroatome, masse de 78,114).

**Test 2 : éthanol (`cco`).** J'ai saisi le SMILES en minuscules. L'interface l'a accepté et l'a transformé en `CCO` lors du nettoyage. Résultat : classe positive, score de 0,5839. Les descripteurs sont cohérents (aucun cycle aromatique, un seul hétéroatome : l'oxygène).

**Test 3 : éthinylestradiol.** Classe positive, score de 0,6932, le plus élevé de tous les tests. C'est aussi la molécule la plus grosse et la plus lipophile (`MolLogP` = 4,5669).

> **Point à vérifier :** la masse calculée (338,491) est supérieure à celle attendue pour l'éthinylestradiol (environ 296,4). Le SMILES saisi contient donc probablement des groupes méthyle en trop. À comparer avec le SMILES de référence (PubChem) avant de présenter ce test.

**Test 4 : urée (`C(N)(N)=O`).** L'interface a réécrit le SMILES sous sa forme canonique `NC(N)=O`. C'est le seul cas classé négatif, avec un score de 0,2193 (nettement sous le seuil de 0,5).

**Test 5 : entrée incorrecte (`n1c(nnc1)N`).** Ce SMILES du 3-aminotriazole est celui qui s'était révélé invalide lors du nettoyage des données. L'interface refuse l'entrée et affiche le message :

> *Structure invalide ou non prise en charge.*

Aucun résultat n'est produit et l'application ne plante pas.

## 5. Observations

- **L'interface fonctionne** : les entrées valides donnent un résultat complet, et l'entrée invalide est bien rejetée avec un message d'erreur.
- **Le nettoyage des SMILES est utile** : `cco` devient `CCO` et `C(N)(N)=O` devient `NC(N)=O`. Une même molécule écrite de plusieurs façons donne donc la même entrée pour le modèle.
- **Les scores des exemples sont proches du seuil.** Le modèle décide « positive » quand le score dépasse 0,5. Le benzène (0,5944) et l'éthanol (0,5839) sont positifs de justesse, donc la prédiction est peu tranchée. Cela correspond à l'avertissement affiché : le score n'est pas une probabilité calibrée.
- **Les résultats varient avec la molécule** : de 0,2193 (urée) à 0,6932 (éthinylestradiol), ce qui montre que le modèle ne répond pas toujours la même chose.

## 6. Difficultés rencontrées

- **Message d'erreur peu précis.** « Structure invalide ou non prise en charge » ne dit pas pourquoi le SMILES est refusé (syntaxe incorrecte, molécule trop grande, étape de nettoyage). Pour un utilisateur débutant, il est difficile de corriger sa saisie.
- **Résultat en JSON brut.** Le résultat est lisible mais assez technique. Il n'y a pas d'affichage plus visuel de la prédiction.
- **Saisie d'un SMILES.** Il faut connaître le SMILES de la substance. J'ai dû chercher ceux de l'éthinylestradiol et de l'urée par moi-même.

## 7. Limites de ces tests

Les cas suivants, prévus par le code, n'ont pas été testés : saisie vide, texte de plus de 1 000 caractères, molécule de plus de 120 atomes. Les routes de l'API FastAPI (`/predict`, `/health`, `/metrics`, `/docs`) ne font pas partie de cette tâche.

## 8. Conclusion

L'interface est simple à utiliser et fonctionne sur les cas testés (deux exemples, deux molécules supplémentaires, une entrée invalide). Le principal point d'amélioration est le message d'erreur, qui pourrait être plus explicite. Les prédictions proches du seuil doivent être lues avec prudence, comme le rappelle l'avertissement affiché.