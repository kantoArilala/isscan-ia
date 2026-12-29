# Présentation du pipeline MLOps du projet

## 1. Contexte et objectif du pipeline

Dans le cadre de ce projet, nous cherchons à exploiter les caractéristiques moléculaires de substances chimiques afin d'estimer leur classe de cancérogénicité chez le rat. Pour cela, la structure de chaque molécule est représentée sous forme d'une chaîne de caractères au format **SMILES** (*Simplified Molecular Input Line Entry System*). Par exemple, `c1ccccc1` correspond à une représentation du benzène.

À partir de cette représentation, le système réalise plusieurs opérations successives : il prépare les données, transforme les molécules en variables numériques, entraîne un modèle de classification, puis produit un rapport de suivi. L'ensemble de ces opérations constitue le **pipeline de machine learning**. Chaque étape dépend des résultats de l'étape précédente : les données préparées alimentent le calcul des caractéristiques, qui sont ensuite utilisées pour entraîner le modèle.

Le projet s'appuie également sur une démarche **MLOps** (*Machine Learning Operations*). Cette approche consiste à organiser le cycle de vie du modèle afin de rendre les traitements plus reproductibles, de faciliter les tests, de conserver une trace des expérimentations et de préparer la mise à disposition du modèle.

> **Limite importante :** le système prédit une classe de cancérogénicité observée chez le rat à partir des données utilisées. Son résultat ne constitue ni un diagnostic médical, ni une mesure directe du risque chez l'être humain.

## 2. Les principales étapes du pipeline

Le pipeline est organisé en quatre étapes : `prepare`, `features`, `train` et `monitor`. Chacune est associée à un script Python qui réalise une tâche précise.

### 2.1. Préparation et standardisation des données (`prepare`)

La première étape consiste à préparer les données afin qu'elles puissent être exploitées correctement par les outils de calcul moléculaire et par le modèle.

Le script `prepare.py` utilise le fichier `mmc7.csv`, qui contient initialement **854 fiches**. Il s'appuie sur la bibliothèque **RDKit** pour traiter les représentations SMILES. Cette opération permet notamment de gérer les écritures moléculaires qui ne peuvent pas être interprétées directement, de retirer certains fragments accessoires et de standardiser la représentation des molécules.

Après ce traitement, le jeu de données contient **838 structures moléculaires** : **503 positives** et **335 négatives**.

Cette phase est essentielle, car la qualité des données d'entrée influence directement les étapes suivantes. En pratique, elle permet de travailler sur des structures cohérentes et de limiter les problèmes liés à des représentations moléculaires mal formées ou hétérogènes.

### 2.2. Transformation des molécules en variables numériques (`features`)

Un algorithme de machine learning ne peut pas exploiter directement une structure chimique comme le ferait un chimiste. Il a besoin d'une représentation numérique. La deuxième étape consiste donc à transformer chaque molécule en un ensemble de caractéristiques, également appelées **descripteurs moléculaires** ou *features*.

Le script `features.py` calcule deux types d'informations :

- **Quatre descripteurs moléculaires** :
  - la masse moléculaire ;
  - `MolLogP`, qui donne une indication sur le caractère plus ou moins lipophile d'une molécule, autrement dit sa tendance à se répartir entre un milieu aqueux et un milieu lipidique ;
  - le nombre d'anneaux aromatiques ;
  - le nombre d'hétéroatomes, c'est-à-dire les atomes autres que le carbone et l'hydrogène présents dans la structure.
- **4 860 motifs Klekota–Roth** : il s'agit de motifs structuraux prédéfinis permettant de représenter la présence de certains fragments chimiques. Pour chaque motif, une valeur binaire est utilisée : `1` si le motif est présent dans la molécule et `0` s'il est absent.

L'intérêt de cette représentation est de décrire les molécules à l'aide de valeurs que les algorithmes peuvent analyser et comparer. Les descripteurs résument certaines propriétés générales, tandis que les motifs Klekota–Roth apportent une information plus détaillée sur la structure chimique.

### 2.3. Entraînement et validation du modèle (`train`)

Une fois les caractéristiques calculées, le pipeline peut passer à l'apprentissage du modèle. Sur les **838 structures** disponibles après préparation, **671 sont utilisées pour le développement**. Les **167 restantes sont mises de côté** afin de constituer le jeu de test final prévu pour le projet de fin d'année.

Le développement du modèle repose sur une **validation croisée en cinq plis** (*5-fold cross-validation*). Le principe est de diviser les données de développement en cinq parties. À chaque itération, quatre parties servent à entraîner le modèle et la cinquième sert à l'évaluer. L'opération est répétée cinq fois, de sorte que chaque partie est utilisée une fois pour la validation.

La validation croisée est **groupée** : les molécules très similaires sont maintenues dans un même groupe et ne sont donc pas réparties librement entre les plis. Cette précaution vise à limiter le risque d'obtenir une évaluation trop optimiste parce que le modèle aurait rencontré, pendant l'entraînement, des molécules presque identiques à celles utilisées pour la validation.

À l'intérieur de chaque pli, un traitement des variables est également effectué. Les motifs qui varient très peu ou qui sont redondants sont retirés. Les variables restantes sont ensuite sélectionnées en fonction de leur relation avec la classe à prédire. Cette sélection permet de réduire le nombre de variables utilisées par le modèle.

L'algorithme retenu est une **régression logistique**. Malgré son nom, il s'agit ici d'un modèle de classification. Il associe un poids à chaque variable, combine les informations disponibles et calcule un score permettant de distinguer les deux classes.

À l'issue de cette étape, le modèle entraîné est enregistré dans le fichier `model.pkl`. Il utilise **441 variables**. L'exactitude équilibrée (*balanced accuracy*) moyenne obtenue lors de la validation est de **62,40 %**. À titre de comparaison, une référence simple consistant à toujours prédire la classe majoritaire correspondrait à une exactitude équilibrée de **50 %**.

Ces résultats indiquent que le modèle fait mieux que cette référence, mais ses performances restent modérées. Il convient donc de les interpréter avec prudence. En particulier, ces scores proviennent de la validation croisée sur les données de développement : ils ne doivent pas être présentés comme les résultats d'une évaluation finale indépendante sur les 167 structures mises de côté.

### 2.4. Suivi des données (`monitor`)

La dernière étape du pipeline est consacrée au suivi des données. Le script `monitor.py` produit un rapport qui compare les données d'entraînement et celles utilisées pour la validation.

L'objectif est de repérer d'éventuelles différences dans la distribution des caractéristiques moléculaires. En machine learning, une évolution de ce type est souvent désignée par le terme **dérive des données** (*data drift*). Elle peut signaler que les données rencontrées dans un nouveau contexte ne ressemblent plus tout à fait à celles qui ont servi à développer le modèle.

Cette étape ne réentraîne pas automatiquement le modèle. Elle fournit plutôt des éléments d'analyse qui peuvent aider à décider si une investigation ou une mise à jour du modèle est nécessaire.

## 3. Les outils utilisés et leur contribution au projet

Le pipeline ne repose pas uniquement sur le modèle de machine learning. Plusieurs outils interviennent pour organiser les traitements, suivre les expérimentations, tester l'application et rendre le modèle accessible.

| Outil | Rôle dans le projet | Utilité concrète |
|---|---|---|
| **DVC** | Orchestration et suivi du pipeline | Décrit les étapes et permet de reproduire les traitements. |
| **MLflow** | Suivi des expérimentations | Conserve les paramètres, les résultats et les fichiers associés aux entraînements. |
| **FastAPI** | Création de l'API de prédiction | Permet à une application d'envoyer une molécule et de recevoir une prédiction. |
| **GitHub Actions** | Automatisation des vérifications | Lance les tests, construit l'image Docker et vérifie le fonctionnement du service. |
| **Docker** | Conteneurisation | Regroupe l'application et son environnement d'exécution dans une image. |
| **Hugging Face Spaces** | Hébergement de la démonstration | Permet de présenter le projet au moyen d'une interface web. |
| **Evidently AI** | Analyse de la dérive des données | Compare les distributions de certaines variables et signale les changements détectés. |

### 3.1. DVC : organiser et reproduire les traitements

**DVC** (*Data Version Control*) est utilisé pour décrire et organiser les différentes étapes du pipeline. Le fichier `dvc.yaml` précise notamment, pour chaque étape :

- `cmd` : la commande exécutée ;
- `deps` : les fichiers dont l'étape dépend ;
- `outs` : les fichiers générés par l'étape ;
- `metrics` : les fichiers contenant les mesures de performance, notamment `reports/metrics.json`.

La commande `dvc repro` permet de relancer le pipeline. DVC vérifie les dépendances et les sorties afin de ne réexécuter que les étapes qui nécessitent une mise à jour. L'option `-f` permet, quant à elle, de forcer la réexécution.

Le fichier `dvc.lock` conserve les empreintes des fichiers et des éléments suivis par DVC. Ces empreintes jouent le rôle de signatures : elles permettent de repérer les changements et de conserver une trace de l'état du pipeline. Dans la configuration actuelle, `cache: false` indique que DVC ne conserve pas sa propre copie de ces fichiers dans son cache ; les fichiers concernés restent conservés dans le dépôt.

En résumé, DVC aide à répondre à une question importante dans un projet de machine learning : **comment retrouver et exécuter à nouveau les mêmes étapes de traitement ?**

### 3.2. MLflow : garder une trace des expérimentations

Pendant le développement d'un modèle, plusieurs entraînements peuvent être réalisés avec des paramètres ou des configurations différents. Il devient alors nécessaire de conserver les résultats afin de pouvoir les comparer.

C'est le rôle de **MLflow**. L'outil enregistre les paramètres utilisés, les scores obtenus et les fichiers associés à chaque expérimentation. Il facilite ainsi le suivi des essais et permet de retrouver les configurations qui ont produit un résultat donné.

DVC et MLflow ont donc des rôles complémentaires. DVC se concentre principalement sur l'organisation et la reproductibilité du pipeline, tandis que MLflow permet de suivre et de comparer les expérimentations liées au modèle.

### 3.3. FastAPI : rendre le modèle accessible par une API

Le modèle peut être utilisé depuis une application grâce à une API développée avec **FastAPI**. Le point d'entrée principal de la prédiction est la route `/predict`.

L'application reçoit une chaîne SMILES, applique le même nettoyage et les mêmes calculs de caractéristiques que ceux utilisés lors de l'entraînement, puis transmet les variables obtenues au modèle enregistré dans `model.pkl`. Elle renvoie ensuite la classe prédite.

Le fait de réutiliser les mêmes opérations de préparation et de calcul des caractéristiques est important : les données fournies au modèle au moment de la prédiction doivent être représentées de manière cohérente avec celles utilisées pendant son apprentissage.

L'API expose également plusieurs routes complémentaires :

- `/health` permet de vérifier l'état du service ;
- `/metrics` donne accès aux scores du modèle ;
- `/docs` affiche la documentation interactive de l'API.

Lorsqu'un SMILES est invalide ou ambigu, l'API renvoie une erreur HTTP **422** afin d'indiquer que la donnée reçue ne peut pas être traitée correctement.

### 3.4. GitHub Actions : automatiser les vérifications

**GitHub Actions** permet d'automatiser certaines tâches à partir d'un workflow défini dans le dépôt GitHub. Dans ce projet, le workflow est prévu pour lancer les tests, construire l'image Docker et vérifier que celle-ci démarre correctement.

Le workflow peut également participer au déploiement sur Hugging Face, à condition que les variables nécessaires soient configurées, notamment `HF_SPACE_REPO` et `HF_TOKEN`.

Il faut distinguer ce rôle de celui de l'API : GitHub Actions intervient principalement lors des mises à jour du code et des opérations de vérification ou de livraison. Il ne fait pas partie du chemin suivi par une requête de prédiction envoyée par un utilisateur.

### 3.5. Docker : stabiliser l'environnement d'exécution

**Docker** permet de regrouper une application avec les éléments nécessaires à son exécution dans une image. Le fichier `Dockerfile` décrit la manière de construire l'environnement utilisé par l'API.

L'intérêt est de réduire les différences entre les environnements de développement et de déploiement. Une image construite à partir du même Dockerfile fournit ainsi une base d'exécution plus cohérente d'une machine à une autre.

Dans l'état actuel du projet, Docker est utilisé dans le processus de construction et de vérification de l'API. Il ne faut toutefois pas en déduire que l'instance Hugging Face Spaces décrite ci-dessous exécute cette même image.

### 3.6. Hugging Face Spaces et Gradio : présenter une démonstration en ligne

**Hugging Face Spaces** est utilisé pour héberger une démonstration accessible depuis un navigateur. L'interface repose sur **Gradio**, une bibliothèque Python qui permet de créer rapidement des interfaces web pour des modèles et des applications de machine learning.

Dans la configuration actuelle, le Space utilise Gradio plutôt qu'un déploiement Docker. Ce choix est lié à la disponibilité de l'option Docker pour le compte utilisé, qui est payante dans ce contexte.

L'objectif de cette interface est de rendre le projet plus facile à tester et à présenter. Elle constitue une couche de démonstration distincte de l'API FastAPI, même si les deux s'appuient sur le modèle entraîné.

### 3.7. Evidently AI : analyser les changements dans les données

**Evidently AI** est utilisé pour examiner si les caractéristiques des données présentent des différences entre les ensembles comparés. Dans ce projet, le rapport porte sur les **quatre descripteurs moléculaires** et compare les données d'entraînement à celles de validation du premier pli.

L'analyse a détecté une dérive sur **un descripteur parmi les quatre étudiés**. Ce résultat indique qu'une différence de distribution a été repérée pour cette variable dans les données comparées. Il ne signifie pas, à lui seul, que le modèle est devenu inutilisable ou que ses prédictions sont incorrectes.

Il est également important de préciser que cette surveillance est actuellement **hors ligne**. Les requêtes réelles des utilisateurs ne sont pas encore collectées pour alimenter une analyse continue, et aucun système d'alerte en temps réel n'est mis en place. Evidently sert donc, à ce stade, à produire un rapport d'analyse à partir des données disponibles.

## 4. Vue d'ensemble : comment les composants communiquent-ils ?

Le schéma ci-dessous présente l'organisation générale du projet. Les quatre étapes principales sont orchestrées par DVC. Le modèle produit à l'issue de l'entraînement est ensuite utilisé par les composants qui assurent la prédiction et la démonstration. En parallèle, MLflow conserve les informations relatives aux expérimentations, tandis que GitHub Actions automatise certaines vérifications et opérations de livraison.

```mermaid
flowchart TD
    subgraph DVC["Pipeline orchestré avec DVC"]
        A["Préparation des données<br/>prepare"] --> B["Calcul des caractéristiques<br/>features"]
        B --> C["Entraînement et validation<br/>train"]
        C --> D["Suivi des données<br/>monitor / Evidently"]
    end

    C -. "suivi des expérimentations" .-> M["MLflow"]
    C --> P["Modèle entraîné<br/>model.pkl"]

    P --> API["API de prédiction<br/>FastAPI"]
    P --> G["Interface de démonstration<br/>Gradio"]

    GH["GitHub Actions"] -- "lance les tests" --> API
    GH -- "construit et vérifie" --> DK["Image Docker"]
    GH -- "déploie si configuré" --> HF["Hugging Face Space"]

    G --> HF
    API --> HF
```

Ce schéma doit être lu comme une représentation fonctionnelle de l'architecture, et non comme une succession d'étapes que chaque prédiction devrait traverser. Par exemple, lorsqu'un utilisateur envoie une molécule à l'API, la requête n'a pas besoin de repasser par DVC ou GitHub Actions. Ces outils interviennent dans la construction, le suivi et la livraison du projet, tandis que FastAPI et Gradio servent à utiliser ou à présenter le modèle.

On peut ainsi résumer la contribution de chaque composant :

- **DVC** organise les étapes de traitement et facilite leur reproduction.
- **MLflow** conserve l'historique des expérimentations et de leurs résultats.
- **FastAPI** expose le modèle sous la forme d'un service de prédiction.
- **Gradio** fournit une interface web pour essayer le système.
- **GitHub Actions** automatise les tests et certaines opérations de livraison.
- **Docker** décrit et regroupe l'environnement d'exécution de l'API.
- **Hugging Face Spaces** héberge la démonstration en ligne.
- **Evidently AI** aide à examiner les éventuelles évolutions des données.

## 5. État actuel du projet et précautions d'interprétation

Pour présenter correctement le travail réalisé dans un rapport universitaire, il est important de distinguer les fonctionnalités déjà vérifiées de celles qui restent à confirmer ou à développer.

### 5.1. Le déploiement sur Hugging Face ne correspond pas à l'image Docker

Le fichier `architecture_pipeline.png` présente une architecture simplifiée. En particulier, la flèche entre Docker et Hugging Face pourrait laisser penser que le Space exécute directement l'image Docker construite par GitHub Actions.

Or, d'après la configuration décrite dans le README, Docker sert à construire et à vérifier l'environnement de l'API dans le workflow GitHub Actions. De son côté, le Space Hugging Face utilise Gradio. Il est donc préférable de présenter ces deux éléments comme des parties distinctes de l'architecture de déploiement.

### 5.2. GitHub Actions n'intervient pas dans chaque prédiction

GitHub Actions automatise des opérations liées au développement et à la livraison du projet : exécution des tests, construction de l'image et vérification du service. Il ne traite pas les requêtes envoyées par les utilisateurs à l'API.

Cette distinction permet de mieux comprendre le fonctionnement global : les outils d'intégration et de livraison continue accompagnent les mises à jour du projet, alors que l'API assure les prédictions lorsque le service est utilisé.

### 5.3. La surveillance des données n'est pas encore automatisée en continu

Le rapport Evidently permet de détecter une différence de distribution sur les données comparées. Cependant, le retour de cette analyse vers la première étape du pipeline n'est pas automatique.

Les requêtes des utilisateurs ne sont pas encore collectées pour alimenter un suivi continu. Il ne faut donc pas présenter le système comme une solution qui détecte automatiquement toute dérive en production et réentraîne le modèle dès qu'un changement apparaît. Cette possibilité relève d'une évolution future du projet.

### 5.4. Certaines vérifications de déploiement restent à confirmer

Selon le README du projet, les **cinq tests FastAPI** ont réussi en environnement local. En revanche, la construction de l'image Docker et l'exécution du workflow distant doivent encore être vérifiées dans GitHub Actions.

Il est donc nécessaire de distinguer les tests réalisés localement des vérifications qui doivent encore être confirmées dans l'environnement distant. Cette précision permet de décrire honnêtement le niveau d'avancement du projet, sans présenter comme opérationnelle une fonctionnalité qui n'a pas encore été validée.

### 5.5. Les performances présentées sont issues de la validation croisée

Enfin, les résultats de **62,40 % d'exactitude équilibrée** correspondent à la moyenne obtenue lors de la validation croisée sur les données de développement. Les 167 structures mises de côté sont destinées au test final indépendant.

Tant que cette évaluation finale n'a pas été réalisée, les scores de validation ne doivent pas être confondus avec les performances mesurées sur un jeu de test indépendant. Cette distinction est importante pour interpréter les résultats de manière rigoureuse et éviter de surestimer la capacité de généralisation du modèle.

## 6. Conclusion

Ce pipeline met en place une organisation structurée pour passer de données moléculaires brutes à un modèle de classification utilisable dans une application. Les étapes de préparation, de calcul des caractéristiques et d'entraînement sont coordonnées avec DVC. MLflow assure la traçabilité des expérimentations, tandis que FastAPI et Gradio permettent respectivement d'exposer le modèle sous forme d'API et de proposer une interface de démonstration.

Les outils complémentaires, comme GitHub Actions, Docker et Evidently AI, contribuent à améliorer la reproductibilité, les vérifications techniques et le suivi des données. Le projet dispose ainsi d'une base MLOps qui facilite son évolution. Certaines fonctionnalités, notamment la validation finale indépendante et la surveillance continue des données, restent toutefois à confirmer ou à mettre en place.

L'ensemble doit être considéré comme un prototype de recherche et de démonstration autour de la prédiction de la cancérogénicité chez le rat, et non comme un outil de diagnostic ou d'évaluation directe du risque pour l'être humain.
