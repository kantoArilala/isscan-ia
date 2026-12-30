"""Comparaison exploratoire des algorithmes sur les données de développement."""

from pathlib import Path
from zipfile import ZipFile
import hashlib
import os

import mlflow
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

from features import DESCRIPTEURS
from train import nouveau_modele, selectionner

BASE = Path(__file__).resolve().parent
SORTIE = BASE / "reports_comparaison"


# 1. Chargement des données et des plis de validation existants

def charger_donnees():
    with ZipFile(BASE / "resultats_pipeline.zip") as archive:
        repartition = pd.read_csv(archive.open("reports/repartition.csv"),
                                  index_col="Substance_ID")
        developpement = repartition[repartition["ensemble"] == "developpement"].sort_index()
        reserve = repartition[repartition["ensemble"] == "reserve_pfe"]

        # Exclusion des structures réservées à l'évaluation finale du PFE.
        assert repartition.index.is_unique
        assert len(developpement) == 671 and len(reserve) == 167
        assert set(developpement["groupe"]).isdisjoint(reserve["groupe"])
        assert set(developpement["pli_validation"]) == {1, 2, 3, 4, 5}

        X = pd.read_csv(archive.open("data/processed/X_features.csv.gz"),
                        compression="gzip", index_col="Substance_ID")
        y = pd.read_csv(archive.open("data/processed/isscan_clean.csv"),
                        usecols=["Substance_ID", "Target"], index_col="Substance_ID")["Target"]
        X = X.loc[developpement.index]
        y = y.loc[developpement.index]
        empreinte_repartition = hashlib.sha256(archive.read("reports/repartition.csv")).hexdigest()

    assert X.index.equals(y.index) and X.shape == (671, 4864)
    assert X.index.is_unique and y.isin([0, 1]).all()
    return X, y, developpement, empreinte_repartition


# 2. Définition des quatre configurations à comparer

def definir_modeles():
    standardisation = ColumnTransformer(
        [("echelles", StandardScaler(), DESCRIPTEURS)], remainder="passthrough"
    )
    modeles = {
        "Référence majoritaire": DummyClassifier(strategy="most_frequent"),
        "Régression logistique": nouveau_modele(),
        "Random Forest": RandomForestClassifier(n_estimators=200, class_weight="balanced",
                                                   random_state=42, n_jobs=1),
        "SVM (RBF)": make_pipeline(standardisation, SVC(kernel="rbf", C=1.0,
                                                         gamma="scale", class_weight="balanced")),
    }
    return modeles


# 3. Validation croisée avec sélection des variables propre à chaque pli

def validation_croisee(X, y, repartition, modeles):
    resultats = []
    with threadpool_limits(limits=1):
        for pli in range(1, 6):
            ids_train = repartition.index[repartition["pli_validation"] != pli]
            ids_val = repartition.index[repartition["pli_validation"] == pli]
            assert set(repartition.loc[ids_train, "groupe"]).isdisjoint(
                repartition.loc[ids_val, "groupe"])

            X_train, y_train = X.loc[ids_train], y.loc[ids_train]
            X_val, y_val = X.loc[ids_val], y.loc[ids_val]

            # La sélection est calculée exclusivement sur l'ensemble d'entraînement.
            variables = selectionner(X_train, y_train)
            X_train = X_train[variables]
            X_val = X_val[variables]

            # Les mêmes ensembles et variables sont utilisés par chaque algorithme.
            for nom, configuration in modeles.items():
                modele = clone(configuration)
                modele.fit(X_train, y_train)
                predictions = modele.predict(X_val)
                resultats.append({
                    "modele": nom, "pli": pli,
                    "n_train": len(ids_train), "n_validation": len(ids_val),
                    "n_variables": len(variables),
                    "balanced_accuracy": balanced_accuracy_score(y_val, predictions),
                    "accuracy": accuracy_score(y_val, predictions),
                    "f1": f1_score(y_val, predictions, zero_division=0),
                })
            print(f"Pli {pli}/5 terminé")
    return pd.DataFrame(resultats)


# 4. Agrégation des métriques et suivi des expériences MLflow

def enregistrer_resultats(scores, modeles, empreinte_repartition):
    resume = scores.groupby("modele", sort=False).agg(
        balanced_accuracy_moyenne=("balanced_accuracy", "mean"),
        balanced_accuracy_ecart_type=("balanced_accuracy", "std"),
        accuracy_moyenne=("accuracy", "mean"),
        f1_moyen=("f1", "mean"),
    ).sort_values("balanced_accuracy_moyenne", ascending=False)

    # Les rapports expérimentaux sont distincts des artefacts du modèle déployé.
    SORTIE.mkdir(exist_ok=True)
    scores.to_csv(SORTIE / "scores_par_pli.csv", index=False)
    resume.to_csv(SORTIE / "comparaison_modeles.csv")
    os.environ["MLFLOW_ALLOW_FILE_STORE"] = "true"
    mlflow.set_tracking_uri((BASE / "mlruns").as_uri())
    mlflow.set_experiment("ISSCAN-IA-comparaison")

    runs = []
    for numero, (nom, modele) in enumerate(modeles.items(), 1):
        fichier = SORTIE / f"scores_modele_{numero}.csv"
        scores[scores["modele"] == nom].to_csv(fichier, index=False)
        with mlflow.start_run(run_name=nom) as run:
            mlflow.log_params({"modele": nom, "cv_folds": 5, "n_dev": 671,
                               "n_reserve_non_evalue": 167, "split_sha256": empreinte_repartition,
                               "min_frequency": 0.01, "max_abs_corr": 0.95})
            estimateur = modele.steps[-1][1] if hasattr(modele, "steps") else modele
            mlflow.log_params({f"algo_{k}": v for k, v in estimateur.get_params(deep=False).items()})
            metriques = {k: float(v) for k, v in resume.loc[nom].items()}
            mlflow.log_metrics(metriques)
            mlflow.log_artifact(str(fichier))
            runs.append({"modele": nom, "run_id": run.info.run_id, **metriques})
    pd.DataFrame(runs).to_csv(SORTIE / "mlflow_runs.csv", index=False)
    print((resume * 100).round(2).to_string())


# 5. Exécution de l'expérience

if __name__ == "__main__":
    X, y, repartition, empreinte_repartition = charger_donnees()
    modeles = definir_modeles()
    scores = validation_croisee(X, y, repartition, modeles)
    enregistrer_resultats(scores, modeles, empreinte_repartition)
