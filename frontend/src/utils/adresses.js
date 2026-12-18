// Adresses lisibles des groupes et des évènements : /groups/queen-k3F9xQ2pLm.
//
// Le segment est fait du nom simplifié puis du code public (10 caractères, sans tiret).
// Seul le code compte : un lien reste bon après un changement de nom.

const LONGUEUR_NOM = 40
const CODE = /^[A-Za-z0-9]{10}$/

function simplifier(nom) {
  return (nom ?? '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .slice(0, LONGUEUR_NOM)
    .replace(/^-+|-+$/g, '')
}

export function segment(nom, code) {
  const simple = simplifier(nom)
  return simple ? `${simple}-${code}` : String(code)
}

// Code public contenu dans un segment d'adresse, ou null s'il n'y en a pas.
export function codeDe(valeur) {
  if (typeof valeur !== 'string') return null
  const code = valeur.slice(valeur.lastIndexOf('-') + 1)
  return CODE.test(code) ? code : null
}

export const segmentGroupe = (groupe) => segment(groupe.nom_grp, groupe.code_grp)

// Route d'une page du groupe ; `extra` peut changer le nom de la route, la query…
export function lienGroupe(groupe, extra = {}) {
  return {
    name: 'group',
    ...extra,
    params: { groupe: segmentGroupe(groupe), ...extra.params },
  }
}

// Route d'une section d'un évènement (`evenement.titre` sert de nom).
export function lienEvenement(groupe, evenement, section = 'infos') {
  return {
    name: 'event',
    params: {
      groupe: segmentGroupe(groupe),
      evenement: segment(evenement.titre, evenement.code_event),
      section,
    },
  }
}
