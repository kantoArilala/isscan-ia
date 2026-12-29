"""Même standardisation que le notebook 02 (version provisoire 838)."""
from rdkit import Chem, rdBase
from rdkit.Chem.MolStandardize import rdMolStandardize

def est_lisible(smiles):
    if not smiles:
        return False
    with rdBase.BlockLogs():
        return Chem.MolFromSmiles(smiles) is not None


FRAGMENTS_A_RETIRER = {"[Na+]", "[K+]", "[Cl-]", "[Cl]", "Cl", "O=S(=O)(O)O"}

def separer_fragments(molecule):
    morceaux = Chem.GetMolFrags(molecule, asMols=True)
    gardes = []
    retires = []

    for fragment in morceaux:
        texte = Chem.MolToSmiles(fragment)
        if len(morceaux) > 1 and texte in FRAGMENTS_A_RETIRER:
            retires.append(texte)
        else:
            gardes.append(fragment)

    return gardes, retires

ELEMENTS_ACCEPTES = {"C", "H", "N", "O", "F", "P", "S", "Cl", "Br", "I"}

def elements_a_verifier(molecule):
    hors_liste = set()
    for atome in molecule.GetAtoms():
        symbole = atome.GetSymbol()
        if symbole not in ELEMENTS_ACCEPTES:
            hors_liste.add(symbole)
    return hors_liste


neutraliseur = rdMolStandardize.Uncharger()

def standardiser(parent):
    normalise = rdMolStandardize.Normalize(parent)
    neutre = neutraliseur.uncharge(normalise)
    Chem.SanitizeMol(neutre)
    return Chem.MolToSmiles(neutre, canonical=True, isomericSmiles=True)


def nettoyer_smiles(smiles):
    if not est_lisible(smiles):
        return "", "review_parse", "SMILES illisible"

    molecule = Chem.MolFromSmiles(smiles)
    gardes, retires = separer_fragments(molecule)
    if len(gardes) != 1:
        return "", "review_components", f"{len(gardes)} composants restants"

    parent = gardes[0]
    hors_liste = elements_a_verifier(parent)
    if hors_liste:
        return "", "review_element", " ".join(sorted(hors_liste))

    return standardiser(parent), "candidate", " | ".join(retires)
