"""
Serveur webhook — réception automatique des CVs
Peut s'intégrer avec : formulaire web, n8n, Make, LinkedIn API

Routes :
  POST /upload-cv     — réception d'un CV via formulaire
  GET  /candidats     — liste des candidats scorés
  GET  /candidat/<id> — détail d'un candidat
  GET  /rapport       — rapport consolidé
"""

import os
import json
import logging
from pathlib import Path
from flask import Flask, request, jsonify
from werkzeug.utils import secure_filename

from scorer import scorer_cv, generer_rapport, OFFRES_CONFIG

app = Flask(__name__)
log = logging.getLogger(__name__)

DOSSIER_UPLOAD = Path("cvs")
DOSSIER_UPLOAD.mkdir(exist_ok=True)

EXTENSIONS_AUTORISEES = {".pdf"}
TAILLE_MAX_MB = 10


def fichier_autorise(nom: str) -> bool:
    return Path(nom).suffix.lower() in EXTENSIONS_AUTORISEES


# ─────────────────────────────────────────────
# UPLOAD + SCORING AUTOMATIQUE
# ─────────────────────────────────────────────
@app.route("/upload-cv", methods=["POST"])
def upload_cv():
    """
    Reçoit un CV (multipart/form-data) et le score automatiquement.

    Paramètres form :
      - cv       : fichier PDF
      - offre    : "Finance" ou "Développement"
      - nom      : nom du candidat (optionnel)
    """
    # Validation fichier
    if "cv" not in request.files:
        return jsonify({"erreur": "Champ 'cv' manquant"}), 400

    fichier = request.files["cv"]
    if not fichier.filename or not fichier_autorise(fichier.filename):
        return jsonify({"erreur": "Fichier PDF requis"}), 400

    # Validation taille
    fichier.seek(0, 2)
    taille_mb = fichier.tell() / (1024 * 1024)
    fichier.seek(0)
    if taille_mb > TAILLE_MAX_MB:
        return jsonify({"erreur": f"Fichier trop grand ({taille_mb:.1f} MB, max {TAILLE_MAX_MB} MB)"}), 400

    # Validation offre
    offre = request.form.get("offre", "").strip()
    if offre not in OFFRES_CONFIG:
        offres_dispo = list(OFFRES_CONFIG.keys())
        return jsonify({"erreur": f"Offre invalide. Valeurs acceptées : {offres_dispo}"}), 400

    nom_candidat = request.form.get("nom", "").strip() or None

    # Sauvegarde du PDF
    nom_securise = secure_filename(fichier.filename)
    chemin_pdf = DOSSIER_UPLOAD / nom_securise
    fichier.save(str(chemin_pdf))
    log.info(f"CV reçu : {nom_securise} — Offre : {offre}")

    # Scoring
    try:
        resultat = scorer_cv(str(chemin_pdf), offre, nom_candidat=nom_candidat)
        return jsonify({
            "succes": True,
            "id": resultat["id"],
            "candidat": resultat["candidat"],
            "score": resultat["score_global"],
            "statut": resultat["statut"],
            "justification": resultat["justification"]
        }), 200

    except Exception as e:
        log.error(f"Erreur scoring : {e}")
        return jsonify({"erreur": f"Échec du scoring : {str(e)}"}), 500


# ─────────────────────────────────────────────
# API LECTURE
# ─────────────────────────────────────────────
@app.route("/candidats", methods=["GET"])
def liste_candidats():
    """
    Liste tous les candidats scorés.
    Paramètres query :
      - offre   : filtrer par offre
      - statut  : filtrer par statut ("Qualifié", "À revoir", "Rejeté")
      - min     : score minimum
    """
    offre_filtre = request.args.get("offre")
    statut_filtre = request.args.get("statut")
    score_min = int(request.args.get("min", 0))

    rapport = generer_rapport(offre_filtre=offre_filtre)
    candidats = rapport.get("candidats", [])

    if statut_filtre:
        candidats = [c for c in candidats if c["statut"] == statut_filtre]
    if score_min:
        candidats = [c for c in candidats if c["score_global"] >= score_min]

    # Résumé allégé pour la liste
    resume = [
        {
            "id": c["id"],
            "candidat": c["candidat"],
            "offre": c["offre"],
            "score": c["score_global"],
            "statut": c["statut"],
            "date": c["date_scoring"][:10],
            "competences": c.get("competences_detectees", [])[:5]
        }
        for c in candidats
    ]

    return jsonify({
        "total": len(resume),
        "candidats": resume
    })


@app.route("/candidat/<id_candidat>", methods=["GET"])
def detail_candidat(id_candidat: str):
    """Retourne le détail complet d'un candidat."""
    chemin = Path("results") / f"{id_candidat}.json"
    if not chemin.exists():
        return jsonify({"erreur": "Candidat introuvable"}), 404
    with open(chemin, encoding="utf-8") as f:
        return jsonify(json.load(f))


@app.route("/rapport", methods=["GET"])
def rapport_global():
    """Rapport consolidé avec stats par offre."""
    offre = request.args.get("offre")
    return jsonify(generer_rapport(offre_filtre=offre))


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"statut": "ok", "offres": list(OFFRES_CONFIG.keys())}), 200


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s"
    )
    app.run(host="0.0.0.0", port=5050, debug=False)
