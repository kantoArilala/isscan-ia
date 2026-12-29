"""Entraînement IA : sélection sur chaque pli, évaluation sur le développement.
Le test final historique du PFE n'est ni entraîné ni évalué ici."""
from pathlib import Path
import os, json, hashlib
from math import ceil
import numpy as np
import pandas as pd
import joblib
import mlflow
from scipy.sparse.csgraph import connected_components
from rdkit import Chem, DataStructs, rdBase
from rdkit.Chem import rdFingerprintGenerator
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.feature_selection import chi2
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier
from sklearn.metrics import balanced_accuracy_score, accuracy_score, f1_score, confusion_matrix
from sklearn import __version__ as sklearn_version
from threadpoolctl import threadpool_limits
from features import DESCRIPTEURS, MOTIFS

def groupes_structure(df, X):
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048, includeChirality=False)
    empreintes = gen.GetFingerprints([Chem.MolFromSmiles(s) for s in df.SMILES_Clean])
    liens = np.array([DataStructs.BulkTanimotoSimilarity(e, empreintes) for e in empreintes]) >= 0.60
    premier = {}
    for i, ligne in enumerate(X.round(6).to_numpy()):
        cle = ligne.tobytes()
        if cle in premier:
            j = premier[cle]
            liens[i, j] = liens[j, i] = True
        else:
            premier[cle] = i
    _, groupes = connected_components(liens, directed=False)
    return pd.Series(groupes, index=X.index)

def selectionner(X_train, y_train):
    # 1. Retirer les motifs quasi constants.
    K = X_train[MOTIFS]
    minimum = ceil(0.01 * len(K))
    n1 = K.sum()
    frequents = list(K.columns[(n1 >= minimum) & (len(K) - n1 >= minimum)])
    # 2. Retirer les colonnes très redondantes (> 0.95).
    corr = K[frequents].corr().abs()
    retenus = []
    for nom in frequents:
        if not (corr.loc[retenus, nom] > 0.95).any():
            retenus.append(nom)
    # 3. Ordonner par association avec la classe (chi2). Pas de retrait
    # supplémentaire : le notebook 04 retenait provisoirement tous les KR filtrés.
    scores, _ = chi2(K[retenus], y_train)
    ordre = pd.Series(scores,index=retenus).sort_values(ascending=False,kind="stable").index.tolist()
    return DESCRIPTEURS + ordre

def nouveau_modele():
    preparation = ColumnTransformer([("echelles", StandardScaler(), DESCRIPTEURS)], remainder="passthrough")
    return make_pipeline(preparation, LogisticRegression(C=1.0, class_weight="balanced", max_iter=2000, random_state=42))

def main():
    Path("artifacts").mkdir(exist_ok=True)
    Path("reports").mkdir(exist_ok=True)
    df = pd.read_csv("data/processed/isscan_clean.csv").set_index("Substance_ID").sort_index()
    X = pd.read_csv("data/processed/X_features.csv.gz",index_col="Substance_ID").sort_index()
    y = df.Target
    assert X.index.equals(y.index) and X.shape[1]==4864
    groupes = groupes_structure(df,X)
    # Reconstruction de la séparation du notebook 04 : les six corrections
    # restent dans le développement. Le test du PFE reste fermé.
    cv = StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=42)
    anciens = X.index.drop([27,209,223,307,370,385])
    assert len(anciens) == 832, "Cette démonstration correspond à la branche provisoire 838."
    _, itest = next(cv.split(X.loc[anciens],y.loc[anciens],groupes.loc[anciens]))
    ids_test = anciens[itest]
    ids_dev = X.index[~X.index.isin(ids_test)]
    assert len(ids_dev)==671 and len(ids_test)==167
    assert set(groupes.loc[ids_dev]).isdisjoint(groupes.loc[ids_test])
    Xd, yd, gd = X.loc[ids_dev], y.loc[ids_dev], groupes.loc[ids_dev]
    folds, matrice = [], np.zeros((2,2),dtype=int)
    split = pd.DataFrame({"groupe":groupes,"ensemble":"reserve_pfe","pli_validation":0})
    split.loc[ids_dev,"ensemble"]="developpement"
    with threadpool_limits(limits=1):
        for numero, (a,b) in enumerate(cv.split(Xd,yd,gd),1):
            train, val = Xd.index[a], Xd.index[b]
            assert set(gd.loc[train]).isdisjoint(gd.loc[val])
            variables = selectionner(Xd.loc[train], yd.loc[train])
            modele = nouveau_modele()
            modele.fit(Xd.loc[train,variables],yd.loc[train])
            pred = modele.predict(Xd.loc[val,variables])
            dummy = DummyClassifier(strategy="most_frequent").fit(Xd.loc[train,DESCRIPTEURS], yd.loc[train])
            pred_base = dummy.predict(Xd.loc[val,DESCRIPTEURS])
            matrice += confusion_matrix(yd.loc[val],pred,labels=[0,1])
            folds.append({"pli":numero,"n_train":len(train),"n_validation":len(val),
                          "n_variables":len(variables),"balanced_accuracy":balanced_accuracy_score(yd.loc[val],pred),
                          "accuracy":accuracy_score(yd.loc[val],pred),
                          "f1":f1_score(yd.loc[val],pred,zero_division=0),
                          "baseline_balanced_accuracy":balanced_accuracy_score(yd.loc[val],pred_base)})
            split.loc[val,"pli_validation"]=numero
            if numero==1:
                # Données de démonstration pour Evidently : uniquement le pli 1.
                Xd.loc[train,DESCRIPTEURS].to_csv("reports/reference.csv", index=False)
                Xd.loc[val,DESCRIPTEURS].to_csv("reports/current.csv", index=False)
        # Réapprendre la sélection et le modèle sur les 671 lignes de développement.
        variables = selectionner(Xd,yd)
        modele = nouveau_modele().fit(Xd[variables],yd)
    table = pd.DataFrame(folds)
    table.to_csv("reports/cv_scores.csv",index=False)
    split.to_csv("reports/repartition.csv",index_label="Substance_ID")
    metrics = {"n_structures":len(X),"n_dev":len(ids_dev),"n_test_pfe_non_evalue":len(ids_test),
               "n_variables_finales":len(variables),"n_features_initiales":4864,
               "mean_cv_balanced_accuracy":float(table.balanced_accuracy.mean()),
               "std_cv_balanced_accuracy":float(table.balanced_accuracy.std()),
               "mean_cv_accuracy":float(table.accuracy.mean()),"mean_cv_f1":float(table.f1.mean()),
               "baseline_balanced_accuracy":float(table.baseline_balanced_accuracy.mean()),
               "confusion_cv":matrice.tolist(),
               "data_sha256":hashlib.sha256(Path("mmc7.csv").read_bytes()).hexdigest(),
               "evaluation":"Validation croisée groupée, développement uniquement. Choix provisoire issu de 04 ; pas un test indépendant."}
    bundle = {"modele":modele,"variables":variables,"metrics":metrics,"rdkit":rdBase.rdkitVersion,"sklearn":sklearn_version}
    joblib.dump(bundle,"model.pkl",compress=3)
    Path("reports/metrics.json").write_text(json.dumps(metrics,ensure_ascii=False,indent=2))
    pd.DataFrame({"variable":variables}).to_csv("reports/variables_selectionnees.csv",index=False)
    # MLflow : sauvegarde réellement les paramètres, métriques et artefacts.
    os.environ["MLFLOW_ALLOW_FILE_STORE"]="true"
    mlflow.set_tracking_uri(Path("mlruns").resolve().as_uri())
    mlflow.set_experiment("ISSCAN-IA")
    with mlflow.start_run(run_name="logistic-regression-filtrage") as run:
        mlflow.log_params({"model":"LogisticRegression","C":1.0,"class_weight":"balanced","cv_folds":5,
                           "seed":42,"min_frequency":0.01,"max_abs_corr":0.95,"tanimoto_threshold":0.60,
                           "input_sha256":metrics["data_sha256"],"n_features":len(variables)})
        mlflow.log_metrics({k:v for k,v in metrics.items() if isinstance(v,(int,float))})
        for f in ["model.pkl","reports/cv_scores.csv","reports/metrics.json","reports/variables_selectionnees.csv"]:
            mlflow.log_artifact(f)
        Path("reports/mlflow_run_id.txt").write_text(run.info.run_id+"\n")
    print(json.dumps(metrics,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
