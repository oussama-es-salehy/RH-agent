/**
 * Aperçu local du classement pendant que le recruteur déplace un curseur.
 *
 * Le serveur reste la référence : cette copie ne sert qu'à réordonner la
 * liste sans aller-retour réseau tant que rien n'est enregistré. Après
 * l'enregistrement, l'affichage repart des données du serveur.
 *
 * Miroir de backend/services/scoring.py — toute modification de la formule
 * doit être faite des deux côtés.
 */

export function pourcentages(criteres) {
  const actifs = criteres.filter((c) => c.actif !== false && (c.poids || 0) > 0)
  const total = actifs.reduce((s, c) => s + c.poids, 0)
  if (!total) return {}
  return Object.fromEntries(actifs.map((c) => [c.cle, (c.poids * 100) / total]))
}

/**
 * Un critère sans note n'est pas compté comme zéro : il sort du calcul,
 * qui se normalise sur les critères réellement évalués.
 */
export function calculer(notes, criteres, seuil) {
  const actifs = criteres.filter((c) => c.actif !== false && (c.poids || 0) > 0)
  const pcts = pourcentages(actifs)
  let somme = 0
  let poids = 0
  const manquants = []
  const detail = []

  for (const c of actifs) {
    const note = notes[c.cle]
    const pct = pcts[c.cle] || 0
    if (note === undefined || note === null) {
      manquants.push(c.cle)
      detail.push({ cle: c.cle, libelle: c.libelle, note: null, pourcentage: pct, apport: null })
      continue
    }
    somme += note * c.poids
    poids += c.poids
    detail.push({
      cle: c.cle,
      libelle: c.libelle,
      note,
      pourcentage: pct,
      apport: (note * pct) / 100,
    })
  }

  const score = poids ? Math.round((somme / poids) * 10) / 10 : 0
  return {
    score,
    statut: poids ? (score >= seuil ? 'Retenu' : 'Sous le seuil') : null,
    detail,
    criteresManquants: manquants,
    evalue: poids > 0,
  }
}

/** Reclasse une liste de candidatures. Les non-évaluées restent en fin de liste. */
export function classer(candidatures, criteres, seuil) {
  return candidatures
    .map((c) => {
      if (c.etat !== 'evaluee') return { ...c, score: null, statut: null }
      const notes = Object.fromEntries(
        (c.detail || []).filter((d) => d.note !== null).map((d) => [d.cle, d.note]),
      )
      const calcul = calculer(notes, criteres, seuil)
      return { ...c, score: calcul.score, statut: calcul.statut, detail: calcul.detail }
    })
    .sort((a, b) => (a.score === null) - (b.score === null) || (b.score || 0) - (a.score || 0))
}
