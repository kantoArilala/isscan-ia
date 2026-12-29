"""Prépare les 854 fiches ISSCAN sans modifier le CSV source."""
from pathlib import Path
import pandas as pd
from rdkit import Chem, rdBase
from rdkit.Chem import rdMolDescriptors
from cleaning import est_lisible, nettoyer_smiles

ENTREE = Path("mmc7.csv")
SORTIE = Path("data/processed")
SORTIE.mkdir(parents=True, exist_ok=True)
df = pd.read_csv(ENTREE, dtype=str, encoding="latin-1", keep_default_na=False)
df.columns = df.columns.str.strip()
df = df[["Substance ID", "ChemName", "SMILES", "Formula", "Carc"]].copy()
for col in df.columns:
    df[col] = df[col].str.strip()
df["Carc_binary"] = df["Carc"].map({"Positive": 1, "Negative": 0})

assert df["Substance ID"].notna().all() and df["Substance ID"].ne("").all()
assert df["Substance ID"].is_unique, "Un identifiant apparaît plusieurs fois."

# Vérifier que les deux écritures de la cible concordent.
attendu = df["Carc"].map({"Positive": 1, "Negative": 0})
assert attendu.notna().all(), "Une classe est inconnue."
assert pd.to_numeric(df["Carc_binary"]).eq(attendu).all(), "Vérifiez Carc et Carc_binary."

# Noms communs aux notebooks 02 et 03.
df = df.rename(columns={"Substance ID": "Substance_ID", "Carc_binary": "Target"})
df["Target"] = attendu.astype(int)
df["SMILES_original"] = df["SMILES"]
print("Fiches de départ", len(df))
print(df["Carc"].value_counts().to_string())

invalides = df[~df["SMILES_original"].map(est_lisible)]
propositions = {
    "27":  ("3-Aminotriazole", "C1=NNC(=N1)N", "KLSJWNVTNUYHDU-UHFFFAOYSA-N",
            "https://webbook.nist.gov/cgi/cbook.cgi?ID=61-82-5&Units=SI"),
    "370": ("2-Amino-3-methyl-9H-pyrido[2,3-b]indole", "CC1=CC2=C(NC3=CC=CC=C32)N=C1N",
            "IVLCGFRPPGNALI-UHFFFAOYSA-N", "https://jglobal.jst.go.jp/en/detail?JGLOBAL_ID=200907054670379860"),
    "385": ("Dacarbazine", "CN(C)/N=N/C1=C(NC=N1)C(=O)N", "FDKXTQMXEQVLRF-ZHACJKMWSA-N",
            "https://pubchem.ncbi.nlm.nih.gov/compound/135398738"),
    "223": ("Reserpine", "CO[C@H]1[C@@H](C[C@@H]2CN3CCC4=C([C@H]3C[C@@H]2[C@@H]1C(=O)OC)NC5=C4C=CC(=C5)OC)OC(=O)C6=CC(=C(C(=C6)OC)OC)OC",
            "QEVHRUUCFGRFIF-MDEJGZGSSA-N", "https://pubchem.ncbi.nlm.nih.gov/compound/5770"),
    "209": ("5-Nitrobenzimidazole", "C1=CC2=C(C=C1[N+](=O)[O-])NC=N2", "XPAZGLFMMUODDK-UHFFFAOYSA-N",
            "https://pubchem.ncbi.nlm.nih.gov/compound/94-52-0"),
    "307": ("Theophyllin", "CN1C2=C(C(=O)N(C1=O)C)NC=N2", "ZFXYFBGIUFBOJW-UHFFFAOYSA-N",
            "https://webbook.nist.gov/cgi/cbook.cgi?ID=58-55-9"),
}
print("Corrections documentées", len(propositions))

# Repartir de la colonne d’origine à chaque exécution de cette cellule.
df["SMILES"] = df["SMILES_original"]
journal = []
for i, ligne in invalides.iterrows():
    numero = ligne["Substance_ID"]
    if numero not in propositions:
        continue  # Un cas inconnu sera signalé dans le fichier des fiches à examiner.

    nom, correction, cle, source = propositions[numero]
    molecule = Chem.MolFromSmiles(correction)
    assert ligne["ChemName"] == nom, f"Nom inattendu pour la fiche {numero}"
    assert molecule is not None, f"Correction illisible pour la fiche {numero}"

    formule = rdMolDescriptors.CalcMolFormula(molecule)
    cle_calculee = Chem.MolToInchiKey(molecule)
    assert formule == ligne["Formula"], f"Formule à vérifier pour {nom}"
    assert cle_calculee == cle, f"InChIKey à vérifier pour {nom}"

    df.at[i, "SMILES"] = correction
    journal.append([numero, nom, ligne["SMILES_original"], correction,
                    formule, cle_calculee, cle, source])

corrections = pd.DataFrame(journal, columns=[
    "Substance_ID", "ChemName", "SMILES_original", "SMILES_propose",
    "formule", "InChIKey_calculee", "InChIKey_reference", "source"
])
print("Corrections vérifiées", len(corrections))
print("SMILES encore illisibles", (~df["SMILES"].map(est_lisible)).sum())
print("Lignes après correction", len(df))

audit = df.copy()
resultats = []
for smiles in audit["SMILES"]:
    resultats.append(nettoyer_smiles(smiles))

champs = ["SMILES_std", "status", "removed_or_flagged"]
audit[champs] = pd.DataFrame(resultats, index=audit.index)
audit["components"] = audit["SMILES"].str.count(r"\.") + 1

print("Fiches avec plusieurs composants au départ", (audit["components"] > 1).sum())
print("Fiches à plusieurs composants restant à examiner", (audit["status"] == "review_components").sum())
print("Fiches avec un élément hors périmètre", (audit["status"] == "review_element").sum())
print("Candidats avant contrôle des identités", (audit["status"] == "candidate").sum())

# Un même texte avant standardisation apparaît-il sous plusieurs noms ?
nb_noms = audit.groupby("SMILES")["ChemName"].nunique()
textes_ambigus = nb_noms[nb_noms > 1].index
ambigu = audit["SMILES"].isin(textes_ambigus)
audit.loc[ambigu & (audit["status"] == "candidate"), "status"] = "review_identity"

# Vérifier les cibles avant toute fusion.
candidats = audit[audit["status"] == "candidate"]
nb_classes = candidats.groupby("SMILES_std")["Target"].nunique()
conflits = nb_classes[nb_classes > 1].index
en_conflit = audit["SMILES_std"].isin(conflits)
audit.loc[en_conflit & (audit["status"] == "candidate"), "status"] = "review_conflict"

print("Groupes avec des cibles contradictoires", len(conflits))
print("Lignes admissibles avant fusion", (audit["status"] == "candidate").sum())
admis = audit[audit["status"] == "candidate"].copy()
admis["numero"] = pd.to_numeric(admis["Substance_ID"])
admis = admis.sort_values(["components", "numero"])

# Garder la première ligne de chaque groupe après le tri.
retenus = admis.drop_duplicates(subset="SMILES_std", keep="first")
reference = retenus.set_index("SMILES_std")["Substance_ID"]

# Relier chaque ligne admissible à son représentant.
audit["representative_ID"] = ""
audit.loc[admis.index, "representative_ID"] = admis["SMILES_std"].map(reference)
audit.loc[admis.index, "status"] = "merged"
audit.loc[retenus.index, "status"] = "kept"

fusions = audit[audit["status"] == "merged"]
print("Lignes rattachées à une autre structure", len(fusions))
print(fusions[["Substance_ID", "ChemName", "representative_ID"]].to_string(index=False))
a_examiner = audit[audit["status"].str.startswith("review")]
# Le notebook 03 calculera les variables à partir de SMILES_Clean.
df_clean = retenus.sort_values("numero")[["Substance_ID", "ChemName", "SMILES_std", "Target"]].copy()
df_clean = df_clean.rename(columns={"SMILES_std": "SMILES_Clean"}).reset_index(drop=True)

assert len(df) == len(df_clean) + len(fusions) + len(a_examiner)
assert df_clean["Substance_ID"].is_unique and df_clean["SMILES_Clean"].is_unique
assert df_clean["SMILES_Clean"].map(est_lisible).all()
assert not df_clean["SMILES_Clean"].str.contains(".", regex=False).any()
assert df_clean["Target"].isin([0, 1]).all()
assert fusions["representative_ID"].isin(df_clean["Substance_ID"]).all()

print(f"{len(df)} fiches − {len(a_examiner)} à examiner − {len(fusions)} doublons = {len(df_clean)} structures")
print("Classe positive", (df_clean["Target"] == 1).sum())
print("Classe négative", (df_clean["Target"] == 0).sum())
print(df_clean.head(4).to_string(index=False))
df_clean.to_csv(SORTIE / "isscan_clean.csv", index=False)
audit.to_csv(SORTIE / "audit_smiles.csv", index=False)
corrections.to_csv(SORTIE / "corrections.csv", index=False)
