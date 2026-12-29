"""Les mêmes quatre descripteurs et 4 860 motifs que le notebook 03."""
import pandas as pd
from rdkit import Chem
from rdkit.Chem import Descriptors
from skfp.fingerprints import KlekotaRothFingerprint
from functools import lru_cache

DESCRIPTEURS = ["MolWt", "MolLogP", "NumAromaticRings", "NumHeteroAtoms"]
MOTIFS = [f"KR_{i:04d}" for i in range(1, 4861)]

@lru_cache(maxsize=1)
def empreinte():
    return KlekotaRothFingerprint(count=False, n_jobs=1)

def calculer_variables(molecules, index=None):
    d = pd.DataFrame([
        [Descriptors.MolWt(m), Descriptors.MolLogP(m),
         Descriptors.NumAromaticRings(m), Descriptors.NumHeteroatoms(m)]
        for m in molecules
    ], columns=DESCRIPTEURS, index=index)
    k = pd.DataFrame(empreinte().transform(molecules), columns=MOTIFS, index=index, dtype="uint8")
    return pd.concat([d, k], axis=1)

if __name__ == "__main__":
    df = pd.read_csv("data/processed/isscan_clean.csv").set_index("Substance_ID").sort_index()
    mols = [Chem.MolFromSmiles(s) for s in df.SMILES_Clean]
    assert all(m is not None for m in mols)
    X = calculer_variables(mols, df.index)
    assert X.shape == (len(df), 4864) and not X.isna().any().any()
    X.to_csv("data/processed/X_features.csv.gz", compression={"method":"gzip","mtime":0})
    pd.DataFrame({"variable":MOTIFS, "SMARTS":empreinte().get_feature_names_out()}).to_csv(
        "data/processed/dictionnaire_KR.csv", index=False)
    print("Variables calculées :", X.shape)
