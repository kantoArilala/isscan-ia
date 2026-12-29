"""Space Gradio ZeroGPU : même modèle scikit-learn, inférence linéaire sur GPU."""
import gradio as gr
import torch
import spaces
from fastapi import HTTPException
from rdkit import Chem
from cleaning import nettoyer_smiles
from features import calculer_variables, DESCRIPTEURS
from app import app, charger_modele

@spaces.GPU(duration=15)
def classifier(smiles):
    texte = smiles.strip()
    if not texte or len(texte) > 1000:
        raise gr.Error("Saisir un SMILES de 1 à 1 000 caractères.")
    try:
        propre, statut, detail = nettoyer_smiles(texte)
        if statut != "candidate":
            raise ValueError(detail)
        mol = Chem.MolFromSmiles(propre)
        if mol is None or mol.GetNumAtoms() > 120:
            raise ValueError("Structure illisible ou trop grande.")
    except Exception as erreur:
        raise gr.Error("Structure invalide ou non prise en charge.") from erreur

    X = calculer_variables([mol])
    bundle = charger_modele()
    pipeline = bundle["modele"]
    prep, logistic = pipeline.steps[0][1], pipeline.steps[1][1]
    valeurs = prep.transform(X[bundle["variables"]])
    # La régression logistique calcule sigmoid(Xw+b). Le Space ZeroGPU
    # exécute cette opération sur le GPU avec les coefficients sklearn appris.
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    with torch.inference_mode():
        x = torch.as_tensor(valeurs, dtype=torch.float64, device=device)
        w = torch.as_tensor(logistic.coef_.T, dtype=torch.float64, device=device)
        b = torch.as_tensor(logistic.intercept_, dtype=torch.float64, device=device)
        logit = float((x @ w + b).item())
        score = float(torch.sigmoid(x @ w + b).item())
    classe = int(logistic.classes_[int(logit > 0)])
    return {"smiles_clean": propre, "classe_predite": classe,
            "libelle": "positive" if classe else "negative",
            "score_modele_classe_positive": round(score,4),
            "descripteurs": {c:round(float(X.iloc[0][c]),4) for c in DESCRIPTEURS},
            "avertissement": "Score non calibré : ni diagnostic ni estimation du risque humain."}

demo = gr.Interface(
    fn=classifier, inputs=gr.Textbox(label="Structure moléculaire (SMILES)", value="c1ccccc1"),
    outputs=gr.JSON(label="Résultat de classification"),
    title="ISSCAN — Projet final IA",
    description="Classification de résultats expérimentaux chez le rat. Démonstration universitaire, pas une estimation du risque humain. L'API FastAPI est accessible à /docs.",
    examples=[["c1ccccc1"], ["CCO"]], cache_examples=False,
)
# Le SDK Gradio démarre lui-même le serveur. Les routes API classiques
# utilisent l'inférence sklearn CPU ; seule l'interface utilise ZeroGPU.
routes = [route for route in app.router.routes if getattr(route, "path", None)
          in {"/predict", "/health", "/metrics"}]
if __name__ == "__main__":
    demo.launch(app_kwargs={"routes": routes, "docs_url": "/docs"}, ssr_mode=False)
