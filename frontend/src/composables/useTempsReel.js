// Recharge les données d'un composant quand elles changent sur le serveur.
//
//   useTempsReel(recharger, { codeGrp: () => props.codeGrp, occupe: () => envoi.value })
//
// - `recharger` est appelé (au plus une fois par rafale de changements) quand le
//   serveur signale une modification. Il doit recharger sans effacer l'affichage.
// - `codeGrp` (facultatif) : on ignore les changements qui concernent un autre groupe.
// - `occupe` (facultatif) : tant qu'il renvoie vrai (envoi en cours…), le rechargement
//   attend, pour ne pas mélanger l'ancienne et la nouvelle liste.
import { onScopeDispose, toValue, watch } from 'vue'
import { abonner } from '@/services/tempsReel'

export const DELAI_REGROUPEMENT = 300

export function concerne(evenement, codeGrp) {
  if (evenement?.type !== 'maj') return false
  if (evenement.code_grp == null || codeGrp == null) return true
  return evenement.code_grp === codeGrp
}

export function useTempsReel(recharger, { codeGrp = null, occupe = null } = {}) {
  let minuterie = null
  let enAttente = false

  function lancer() {
    minuterie = null
    if (occupe && toValue(occupe)) {
      enAttente = true
      return
    }
    enAttente = false
    recharger()
  }

  const desabonner = abonner((evenement) => {
    if (!concerne(evenement, toValue(codeGrp))) return
    clearTimeout(minuterie)
    minuterie = setTimeout(lancer, DELAI_REGROUPEMENT)
  })

  const arreterSurveillance = occupe
    ? watch(
        () => Boolean(toValue(occupe)),
        (estOccupe) => {
          if (!estOccupe && enAttente) lancer()
        },
      )
    : null

  onScopeDispose(() => {
    desabonner()
    clearTimeout(minuterie)
    arreterSurveillance?.()
  })
}
