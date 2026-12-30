# Comparaison exploratoire des modèles

## Méthode

Nous comparons trois algorithmes de classification et une référence naïve, sans modifier la régression logistique déjà déployée. Nous réutilisons les 671 structures de développement et les cinq plis groupés enregistrés dans `resultats_pipeline.zip`. Les 167 structures réservées restent exclues de l'entraînement et de l'évaluation. Dans chaque pli, les mêmes variables sont sélectionnées à partir de la partie entraînement uniquement, avant d'évaluer chaque modèle sur la partie validation.

Les réglages sont fixés à l'avance : régression logistique équilibrée (C = 1), Random Forest équilibrée (200 arbres), SVM à noyau RBF équilibrée (C = 1, gamma = scale) et référence majoritaire. Nous standardisons les quatre descripteurs numériques pour la régression logistique et le SVM. Aucun réglage d'hyperparamètres ni nouvelle sélection sur le jeu de test n'est réalisé.

## Résultats moyens sur cinq plis

| Modèle | Exactitude équilibrée | Écart-type (points) | Exactitude | F1 (classe positive) |
|---|---:|---:|---:|---:|
| Random Forest | 62,80 % | 4,78 | 66,17 % | 73,79 % |
| Régression logistique | 62,40 % | 4,67 | 63,19 % | 68,45 % |
| SVM (RBF) | 60,55 % | 4,91 | 60,80 % | 65,49 % |
| Référence majoritaire | 50,00 % | 0,00 | 60,06 % | 75,05 % |

Random Forest obtient l'exactitude équilibrée moyenne la plus élevée, mais l'écart de 0,40 point avec la régression logistique est faible au regard de la variabilité des résultats entre les plis. Nous ne concluons donc pas à une supériorité établie. La référence majoritaire peut avoir un F1 positif élevé en prédisant systématiquement la classe positive, tout en ignorant la classe négative ; l'exactitude équilibrée est ici un critère plus informatif.

Les scores de la régression logistique reproduisent les cinq résultats de la version initiale. Cette comparaison est exploratoire sur le développement, pas une évaluation indépendante. Le modèle déployé reste inchangé. Les résultats concernent des classes expérimentales chez le rat, non une estimation du risque humain.

## Reproductibilité et suivi MLflow

Depuis la racine du dépôt, après installation des dépendances de développement :

```bash
python -m pip install -r requirements-dev.txt
python compare_models.py
```

Le script lit l'archive fournie et écrit ses résultats dans `reports_comparaison/`. Les quatre runs MLflow sont enregistrés dans l'expérience `ISSCAN-IA-comparaison` avec les paramètres, les métriques agrégées et les scores par pli de chaque algorithme. L'exécution est indépendante des étapes DVC et ne réécrit ni `model.pkl` ni `dvc.lock`. L'interface de suivi MLflow locale peut être lancée après exécution avec la procédure décrite dans le README principal.
