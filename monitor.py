"""Exemple hors ligne de détection de dérive : train/validation du pli 1.
Ce ne sont pas des requêtes de production."""
from pathlib import Path
import pandas as pd
from evidently import Report
from evidently.presets import DataDriftPreset

if __name__ == "__main__":
    reference = pd.read_csv("reports/reference.csv")
    current = pd.read_csv("reports/current.csv")
    rapport = Report([DataDriftPreset()])
    resultat = rapport.run(reference_data=reference, current_data=current)
    resultat.save_html("reports/drift_report.html")
    Path("reports/monitoring_note.txt").write_text(
        "Simulation hors ligne : quatre descripteurs, entraînement vs validation du pli 1. "
        "Aucun trafic de production ni surveillance continue.\n", encoding="utf-8")
    print("Rapport Evidently enregistré : reports/drift_report.html")
