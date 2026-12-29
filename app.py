"""API et interface de démonstration. Pas un outil de décision sanitaire."""
from pathlib import Path
from functools import lru_cache
import joblib
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel, Field
from rdkit import Chem
from cleaning import nettoyer_smiles
from features import calculer_variables, DESCRIPTEURS

BASE = Path(__file__).resolve().parent
app = FastAPI(title="ISSCAN - Projet IA",version="1.0",
              description="Classification expérimentale rat (ISSCAN). Démo universitaire, pas une évaluation du risque humain.")

class Entree(BaseModel):
    smiles: str = Field(min_length=1,max_length=1000,examples=["c1ccccc1"])

@lru_cache(maxsize=1)
def charger_modele():
    chemin = BASE/"artifacts"/"model.pkl"
    if not chemin.is_file():
        chemin = BASE/"model.pkl"
    return joblib.load(chemin)

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def accueil():
    return FileResponse(BASE/"index.html",media_type="text/html")

@app.get("/health")
def health():
    bundle=charger_modele()
    return {"status":"ok","variables":len(bundle["variables"])}

@app.get("/metrics")
def metrics():
    return charger_modele()["metrics"]

@app.post("/predict")
def predire(entree:Entree):
    texte = entree.smiles.strip()
    try:
        propre, statut, detail = nettoyer_smiles(texte)
    except Exception:
        raise HTTPException(422,"SMILES invalide ou structure non prise en charge.")
    if statut != "candidate":
        raise HTTPException(422,f"Structure à examiner : {detail}")
    mol=Chem.MolFromSmiles(propre)
    if mol is None or mol.GetNumAtoms()>120:
        raise HTTPException(422,"Structure illisible ou trop grande pour cette démonstration.")
    bundle=charger_modele()
    X=calculer_variables([mol])
    X_select=X[bundle["variables"]]
    modele=bundle["modele"]
    classe=int(modele.predict(X_select)[0])
    score=float(modele.predict_proba(X_select)[0,list(modele.classes_).index(1)])
    return {"smiles_clean":propre,"classe_predite":classe,
            "libelle":"positive" if classe else "negative",
            "score_modele_classe_positive":round(score,4),
            "descripteurs":{c:round(float(X.iloc[0][c]),4) for c in DESCRIPTEURS},
            "avertissement":"Score du modèle non calibré, pas une probabilité de danger ni un diagnostic humain."}
