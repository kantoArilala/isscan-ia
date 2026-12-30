# Évaluation du modèle

## 1. Résumé des données et du protocole

L'évaluation repose sur **838 structures** au total, réparties comme
suit :

  ------------------------------------------------------------------------
  Ensemble                      Nombre de structures Rôle
  --------------------- ---------------------------- ---------------------
  Développement                                  671 Entraînement et
                                                     validation croisée

  Test final réservé                             167 Réservé à une
  PFE                                                évaluation finale
                                                     indépendante

  **Total**                                  **838** 
  ------------------------------------------------------------------------

La validation croisée est réalisée sur les **671 structures de
développement uniquement**, avec **5 plis**. Les 167 structures du test
final réservé ne sont pas incluses dans les résultats présentés ici.

La sélection a réduit le nombre de variables de **4 864 variables
initiales à 441 variables finales**, soit une réduction d'environ **90,9
%**. Les variables finales comprennent quatre descripteurs généraux
(`MolWt`, `MolLogP`, `NumAromaticRings`, `NumHeteroAtoms`) et des
variables identifiées par les noms `KR_...`.

Cette réduction facilite l'analyse et limite la dimension du problème.
Elle ne prouve toutefois pas, à elle seule, que chaque variable
sélectionnée est pertinente ni que la sélection est parfaitement stable.
La stabilité doit notamment être examinée à travers les variables
retenues dans chaque pli.

## 2. Résultats globaux de la validation croisée

  Métrique                               Résultat moyen
  ------------------------------------ ----------------
  Balanced accuracy                          **0,6240**
  Écart-type de la balanced accuracy         **0,0467**
  Accuracy                                   **0,6319**
  F1-score                                   **0,6845**
  Balanced accuracy de la baseline           **0,5000**

### Balanced accuracy : 0,6240

La balanced accuracy est la moyenne des rappels des deux classes.
Contrairement à l'accuracy classique, elle accorde le même poids à
chaque classe, même si leurs effectifs sont différents.

Le score de **0,6240** indique que le modèle obtient une performance
équilibrée supérieure au niveau de référence de **0,5000**. Le gain est
de **0,1240**, soit **12,4 points de pourcentage**. C'est un progrès
réel par rapport à la baseline, mais le score reste modéré : le modèle
ne distingue pas encore parfaitement les deux classes.

### Accuracy : 0,6319

L'accuracy correspond à la proportion de prédictions correctes. Le
modèle classe correctement environ **63,2 %** des observations de
validation, en moyenne.

Cette métrique doit être interprétée avec prudence si les classes sont
déséquilibrées : un modèle peut obtenir une accuracy apparemment
correcte en favorisant la classe majoritaire. C'est pourquoi la balanced
accuracy est particulièrement utile ici.

### F1-score : 0,6845

Le F1-score est la moyenne harmonique de la précision et du rappel pour
la classe considérée comme positive. Il synthétise ces deux aspects et
pénalise les déséquilibres entre eux.

Le score moyen de **0,6845** suggère un compromis intéressant entre
précision et rappel pour cette classe. Il ne permet cependant pas de
connaître séparément la précision et le rappel : ces deux métriques
doivent être rapportées si l'on souhaite décrire plus finement le
comportement du modèle.

### Écart-type : 0,0467

L'écart-type de la balanced accuracy entre les plis est d'environ **4,7
points de pourcentage**. Il indique une variation non négligeable selon
la partition utilisée pour la validation.

Le modèle ne donne donc pas exactement le même résultat sur tous les
sous-ensembles. Cette variabilité invite à rester prudent sur la
généralisation, même si aucun pli ne descend sous 0,59.

## 3. Comparaison avec la baseline

La baseline présente une balanced accuracy de **0,5000**. Elle
représente le niveau de référence indiqué dans les résultats,
correspondant à une performance équilibrée de type hasard.

  Indicateur                   Baseline   Modèle     Gain du modèle
  -------------------------- ---------- -------- ------------------
  Balanced accuracy              0,5000   0,6240        **+0,1240**
  En points de pourcentage       50,0 %   62,4 %   **+12,4 points**

Le modèle dépasse donc la baseline sur la balanced accuracy moyenne.
Cela montre qu'il extrait un signal utile des variables disponibles et
qu'il fait mieux qu'une référence sans pouvoir discriminant équilibré.

Il faut néanmoins éviter de conclure que le modèle est déjà suffisamment
performant pour un usage opérationnel. Une balanced accuracy de 0,624
reste perfectible, et la performance doit être confirmée sur le test
final indépendant avant toute conclusion définitive sur sa capacité de
généralisation.

La baseline indiquée dans les fichiers est explicitement une **baseline
de balanced accuracy à 0,5**. Les résultats ne donnent pas de métriques
détaillées supplémentaires pour une autre stratégie de référence ; il ne
faut donc pas lui attribuer de précision, de rappel ou de F1-score non
calculés.

## 4. Analyse des cinq plis

Les résultats détaillés sont les suivants :

  -----------------------------------------------------------------------------------------
         Pli   Entraînement   Validation   Variables     Balanced     Accuracy     F1-score
                                                         accuracy              
  ---------- -------------- ------------ ----------- ------------ ------------ ------------
           1            536          135         419       0,5926       0,6074       0,6708

           2            537          134         433       0,5907       0,6119       0,6829

           3            537          134         427   **0,7009**   **0,7015**   **0,7403**

           4            537          134         417       0,6359       0,6269       0,6575

           5            537          134         426       0,5998       0,6119       0,6709
  -----------------------------------------------------------------------------------------

### Pli 3 : le meilleur résultat

Le pli 3 obtient les meilleurs scores sur les trois métriques :

-   Balanced accuracy : **0,7009** ;
-   Accuracy : **0,7015** ;
-   F1-score : **0,7403**.

Les performances de ce pli sont sensiblement supérieures à celles des
autres plis. Cela peut indiquer que les observations de validation de ce
pli sont plus faciles à distinguer, ou qu'elles représentent mieux les
motifs appris par le modèle. Ce résultat ne suffit pas à démontrer une
meilleure généralisation : il peut aussi refléter la composition
particulière de ce sous-ensemble.

### Plis 1 et 2 : performances les plus faibles en balanced accuracy

Les plis 1 et 2 présentent les balanced accuracies les plus faibles,
respectivement **0,5926** et **0,5907**. Leurs résultats sont proches,
ce qui suggère une difficulté comparable sur ces deux partitions.

Le pli 2 a un F1-score légèrement supérieur à celui du pli 1 (**0,6829
contre 0,6708**), malgré une balanced accuracy presque identique. Cela
rappelle que les métriques ne mesurent pas exactement la même chose.

### Plis 4 et 5 : résultats intermédiaires

Le pli 4 atteint une balanced accuracy de **0,6359**, supérieure à
celles des plis 1, 2 et 5. Il obtient toutefois le F1-score le plus
faible (**0,6575**).

Le pli 5 présente une balanced accuracy de **0,5998**, proche des plis 1
et 2. Son accuracy et son F1-score restent relativement proches de ceux
de ces deux plis.

### Amplitude des variations

La balanced accuracy varie de **0,5907** pour le pli 2 à **0,7009** pour
le pli 3, soit une amplitude d'environ **0,1102** (11,0 points de
pourcentage).

L'accuracy varie de **0,6074** à **0,7015**, et le F1-score de
**0,6575** à **0,7403**. Le pli 3 contribue donc à tirer la moyenne vers
le haut. Les quatre autres plis ont une balanced accuracy comprise entre
environ 0,591 et 0,636.

Ces écarts montrent que la performance dépend de la partition de
validation. Il serait utile, dans une analyse complémentaire, d'examiner
la distribution des classes et les caractéristiques des observations
dans chaque pli afin de comprendre l'origine de cette variation.

## 5. Matrice de confusion agrégée

La matrice de confusion fournie pour la validation croisée est :

``` text
[
  [156, 112],
  [135, 268]
]
```

En supposant la convention habituelle où les lignes représentent les
classes réelles et les colonnes les classes prédites, elle se lit ainsi
:

                    Prédit classe 0   Prédit classe 1
  --------------- ----------------- -----------------
  Réel classe 0                 156               112
  Réel classe 1                 135               268

Sous cette convention :

-   **156** observations de classe 0 sont correctement prédites comme
    classe 0 ;
-   **112** observations de classe 0 sont prédites à tort comme classe 1
    ;
-   **135** observations de classe 1 sont prédites à tort comme classe 0
    ;
-   **268** observations de classe 1 sont correctement prédites comme
    classe 1.

La matrice totalise **671 observations**, ce qui correspond à la taille
de l'ensemble de développement. Elle illustre les erreurs commises par
le modèle : les deux types d'erreurs existent et restent assez nombreux.

La convention des lignes et colonnes ainsi que l'ordre des classes
doivent être confirmés dans le code qui a généré la matrice. Si cet
ordre est différent, l'interprétation des cellules doit être adaptée.
Par ailleurs, une matrice agrégée ne remplace pas l'examen des résultats
pli par pli.

## 6. Sélection des variables

Le processus a fait passer le nombre de variables de **4 864 à 441**.

-   Variables initiales : **4 864** ;
-   Variables finales : **441** ;
-   Variables retirées : **4 423** ;
-   Réduction : **environ 90,9 %**.

Le nombre de variables retenues dans les plis varie entre **417 et 433**
:

    Pli   Nombre de variables retenues
  ----- ------------------------------
      1                            419
      2                            433
      3                            427
      4                            417
      5                            426

Cette variation est relativement limitée : l'écart entre le maximum et
le minimum est de 16 variables. Elle montre néanmoins que la sélection
n'est pas strictement identique d'un pli à l'autre.

La liste `Variable_selectionnee.csv` contient les **441 variables
finales**. Pour évaluer rigoureusement la stabilité de la sélection, il
faudrait comparer les listes de variables de chaque pli et calculer, par
exemple, leur recouvrement (intersection ou indice de Jaccard). Le seul
nombre de variables par pli ne permet pas de savoir si ce sont toujours
les mêmes variables qui sont sélectionnées.

Un point méthodologique important doit être vérifié dans le pipeline :
la sélection des variables doit être effectuée à l'intérieur de chaque
pli, en utilisant uniquement les données d'entraînement de ce pli. Si
elle a été réalisée une seule fois sur l'ensemble des 671 observations
avant la validation croisée, les informations des plis de validation ont
pu influencer la sélection, ce qui introduirait une fuite de données et
rendrait les scores trop optimistes.

## 7. Validation croisée et test final réservé : deux rôles distincts

Il est essentiel de distinguer les résultats présentés ici d'une
évaluation finale indépendante.

### Validation croisée sur les données de développement

La validation croisée utilise les **671 structures de développement**,
réparties en cinq plis. À chaque pli, le modèle est entraîné sur une
partie des données et évalué sur le pli laissé de côté.

Elle sert à :

-   estimer la performance du modèle pendant le développement ;
-   comparer des approches ou des réglages ;
-   observer la variabilité des performances selon les partitions ;
-   guider le choix provisoire du modèle.

Les scores moyens et la matrice de confusion présentés dans ce document
sont donc des **résultats de validation croisée**, et non des résultats
de test final.

### Test final réservé au PFE

Les **167 structures restantes** sont identifiées comme
`n_test_pfe_non_evalue`. Elles sont réservées à l'évaluation finale du
PFE et ne sont pas évaluées dans les métriques fournies.

Par conséquent :

-   aucune balanced accuracy de test final n'est disponible ici ;
-   aucune accuracy ou aucun F1-score de test final ne peut être déduit
    de ces résultats ;
-   les performances de validation croisée ne doivent pas être
    présentées comme des performances sur le test indépendant.

Le test final devra être utilisé une fois le pipeline et le modèle
définitivement arrêtés. Les décisions de sélection des variables, de
choix du modèle et de réglage des hyperparamètres ne doivent pas être
prises en fonction des résultats obtenus sur ces 167 structures. Cela
préservera le caractère indépendant de l'évaluation.

## 8. Intégrité et traçabilité des données

Le fichier de métriques fournit l'empreinte SHA-256 suivante :

``` text
31f8f18c2ccd93ece6cd51b8a243caa2a8bac9947b9bf7703adb174a1438e1a3
```

Cette empreinte permet de vérifier que le fichier de données utilisé
correspond bien à la version identifiée par ce hash, à condition de
recalculer le SHA-256 du fichier exact et de comparer les valeurs.

Le champ `evaluation` précise que les résultats proviennent d'une
**validation croisée groupée sur les données de développement
uniquement**, et que le choix est provisoire, issu de l'étape 04. Il
confirme explicitement qu'il ne s'agit pas d'un test indépendant.

La validation croisée groupée est pertinente lorsque plusieurs
observations peuvent appartenir à un même groupe et qu'il faut éviter de
répartir des éléments d'un même groupe entre entraînement et validation.
L'interprétation exacte dépend toutefois de la variable utilisée pour
définir les groupes et de la manière dont les plis ont été construits.

## 9. Conclusion

Les résultats montrent que le modèle dépasse la baseline : sa balanced
accuracy moyenne atteint **0,6240**, contre **0,5000** pour la
référence, soit un gain de **12,4 points de pourcentage**. Son accuracy
moyenne est de **0,6319** et son F1-score moyen de **0,6845**.

Les performances varient entre les cinq plis. Le pli 3 est nettement le
meilleur, tandis que les plis 1, 2 et 5 sont plus faibles. L'écart-type
de **0,0467** pour la balanced accuracy confirme une variabilité à
prendre en compte.

La sélection réduit fortement la dimension des données, de 4 864 à 441
variables. Le nombre de variables retenues reste assez proche entre les
plis, mais leur identité doit être comparée pour conclure sur la
stabilité réelle de la sélection.

**En conclusion, le modèle présente un signal prédictif supérieur à la
baseline et constitue un résultat encourageant au stade du
développement. Cependant, les résultats restent provisoires : ils
proviennent uniquement de la validation croisée groupée sur les 671
structures de développement. Les 167 structures réservées au test final
n'ayant pas encore été évaluées, aucune conclusion définitive sur la
performance indépendante du modèle ne peut être formulée à ce stade.**
