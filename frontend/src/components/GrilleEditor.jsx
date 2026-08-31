import { pourcentages } from '../lib/scoring'

const COULEURS = ['#6366f1', '#22d3ee', '#a78bfa', '#f472b6', '#4ade80', '#fbbf24']

function slugifier(libelle) {
  return (
    libelle
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '_')
      .replace(/^_|_$/g, '') || 'critere'
  )
}

/**
 * Éditeur de grille — la liste des critères, leur importance, le seuil.
 *
 * Composant contrôlé : il ne sait rien du réseau. Le parent décide de ce
 * qui est gratuit (poids, seuil) et de ce qui demande une réévaluation.
 */
export default function GrilleEditor({
  criteres,
  seuil,
  onCriteresChange,
  onSeuilChange,
  modeles = [],
  onModele,
  verrouillerStructure = false,
}) {
  const pcts = pourcentages(criteres)

  const majCritere = (index, champs) => {
    const suivant = criteres.map((c, i) => (i === index ? { ...c, ...champs } : c))
    onCriteresChange(suivant)
  }

  const ajouter = () => {
    const libelle = 'Nouveau critère'
    let cle = slugifier(libelle)
    let n = 2
    while (criteres.some((c) => c.cle === cle)) cle = `${slugifier(libelle)}_${n++}`
    onCriteresChange([
      ...criteres,
      { cle, libelle, description: "Décrivez ce que l'IA doit chercher dans le CV.", poids: 15 },
    ])
  }

  const retirer = (index) => onCriteresChange(criteres.filter((_, i) => i !== index))

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-baseline justify-between gap-3">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
          Critères d&apos;évaluation
        </h3>
        {modeles.length > 0 && (
          <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
            Partir d&apos;un modèle :
            {modeles.map((m) => (
              <button
                key={m.id}
                type="button"
                onClick={() => onModele(m)}
                className="rounded-full border border-slate-600 px-3 py-0.5 text-slate-300 hover:border-brand-500 hover:text-white"
              >
                {m.libelle}
              </button>
            ))}
          </div>
        )}
      </div>

      <ul className="space-y-2">
        {criteres.map((c, i) => (
          <li
            key={c.cle}
            className="grid grid-cols-1 md:grid-cols-[minmax(0,1fr)_180px_28px] items-center gap-3 rounded-lg border border-slate-700 bg-slate-800/60 p-3"
          >
            <div className="min-w-0 space-y-1">
              <input
                value={c.libelle}
                onChange={(e) => majCritere(i, { libelle: e.target.value })}
                aria-label="Nom du critère"
                className="w-full rounded border border-transparent bg-transparent px-1 py-0.5 text-sm font-semibold text-white hover:border-slate-600 focus:border-brand-500 focus:bg-slate-900 focus:outline-none"
              />
              <input
                value={c.description}
                onChange={(e) => majCritere(i, { description: e.target.value })}
                aria-label="Ce que l'IA doit chercher"
                title="Cette consigne pilote l'évaluation. La modifier demandera une réévaluation."
                className="w-full rounded border border-transparent bg-transparent px-1 py-0.5 text-xs text-slate-400 hover:border-slate-600 focus:border-brand-500 focus:bg-slate-900 focus:outline-none"
              />
            </div>

            <div className="flex items-center gap-3">
              <input
                type="range"
                min="0"
                max="60"
                value={c.poids}
                onChange={(e) => majCritere(i, { poids: Number(e.target.value) })}
                aria-label={`Poids de ${c.libelle}`}
                className="flex-1 accent-brand-500"
              />
              <span className="w-12 text-right font-mono text-sm tabular-nums">
                {Math.round(pcts[c.cle] || 0)} %
              </span>
            </div>

            <button
              type="button"
              onClick={() => retirer(i)}
              disabled={criteres.length <= 1}
              title="Retirer ce critère"
              aria-label={`Retirer le critère ${c.libelle}`}
              className="h-7 w-7 rounded text-slate-500 hover:text-rose-400 disabled:opacity-30"
            >
              ✕
            </button>
          </li>
        ))}
      </ul>

      <button
        type="button"
        onClick={ajouter}
        className="rounded-lg border border-dashed border-slate-600 px-4 py-2 text-sm text-slate-400 hover:border-brand-500 hover:text-white"
      >
        + Ajouter un critère
      </button>

      <div className="space-y-2 border-t border-slate-700 pt-4">
        <p className="text-xs uppercase tracking-wider text-slate-500">
          Répartition — toujours ramenée à 100 %
        </p>
        <div className="flex h-2.5 overflow-hidden rounded-full bg-slate-700">
          {criteres.map((c, i) => (
            <div
              key={c.cle}
              style={{ width: `${pcts[c.cle] || 0}%`, background: COULEURS[i % COULEURS.length] }}
            />
          ))}
        </div>
        <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-400">
          {criteres.map((c, i) => (
            <span key={c.cle} className="inline-flex items-center gap-1.5">
              <i
                className="h-2 w-2 rounded-sm"
                style={{ background: COULEURS[i % COULEURS.length] }}
              />
              {c.libelle} {Math.round(pcts[c.cle] || 0)} %
            </span>
          ))}
        </div>
      </div>

      <div className="space-y-2 border-t border-slate-700 pt-4">
        <p className="text-xs uppercase tracking-wider text-slate-500">Seuil de sélection</p>
        <div className="flex items-center gap-4">
          <input
            type="range"
            min="0"
            max="100"
            value={seuil}
            onChange={(e) => onSeuilChange(Number(e.target.value))}
            aria-label="Seuil de sélection"
            className="flex-1 accent-brand-500"
          />
          <span className="w-16 text-right font-mono text-base font-semibold tabular-nums">
            {seuil}/100
          </span>
        </div>
        <p className="text-xs text-slate-500">
          Un dossier sous le seuil change de statut. Il reste dans le classement et conserve
          tout son détail.
        </p>
      </div>

      {verrouillerStructure && (
        <p className="text-xs text-slate-500">
          Modifier un poids, un libellé ou le seuil est gratuit. Ajouter un critère ou
          reformuler sa consigne demandera une réévaluation.
        </p>
      )}
    </div>
  )
}
