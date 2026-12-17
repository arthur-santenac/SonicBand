import { describe, expect, it } from 'vitest'
import {
  catalogueMorceaux,
  corpsEvenement,
  erreurFormulaire,
  filtrerCatalogue,
  libelleDateLongue,
  libelleHeure,
  libelleHoraire,
  libelleJours,
  libelleType,
  listeNoms,
  nbMorceauxTexte,
  nbMusiciens,
  nombreDates,
  resumeProchainEvenement,
  resumeRepertoires,
  titreEvenement,
} from '../evenements'

describe('libelleJours', () => {
  it('affiche un seul jour', () => {
    expect(libelleJours({ date_debut: '2026-11-13', date_fin: '2026-11-13' })).toBe('Ven 13 nov')
  })

  it('affiche plusieurs jours du même mois', () => {
    expect(libelleJours({ date_debut: '2026-11-14', date_fin: '2026-11-15' })).toBe(
      'Sam 14 – Dim 15 nov',
    )
  })

  it('affiche plusieurs jours sur deux mois', () => {
    expect(libelleJours({ date_debut: '2026-11-30', date_fin: '2026-12-01' })).toBe(
      'Lun 30 nov – Mar 1 déc',
    )
  })
})

describe('libelleHoraire', () => {
  it('formate les heures comme la maquette', () => {
    expect(libelleHoraire({ heure_debut: '21:00', heure_fin: '23:30' })).toBe('21h – 23h30')
  })

  it('affiche toute la journée', () => {
    expect(libelleHoraire({ toute_journee: true })).toBe('Toute la journée')
  })
})

describe('resumeProchainEvenement', () => {
  it("résume l'évènement pour l'accueil", () => {
    expect(resumeProchainEvenement({ type: 'repetition', date_debut: '2026-11-13' })).toBe(
      'Répétition ven. 13 nov',
    )
    expect(resumeProchainEvenement(null)).toBe('Aucun événement')
  })
})

describe('listeNoms', () => {
  it('liste les noms ou « Personne »', () => {
    expect(listeNoms([{ nom_user: 'Paul' }, { nom_user: 'Arthur' }])).toBe('Paul, Arthur')
    expect(listeNoms([])).toBe('Personne')
  })
})

describe('nbMusiciens', () => {
  it('compte tous les musiciens, quelle que soit leur réponse', () => {
    const ev = { presents: [{}, {}], peut_etre: [{}], absents: [{}], sans_reponse: [{}, {}, {}] }
    expect(nbMusiciens(ev)).toBe(7)
  })
})

describe('évènement récurrent', () => {
  const f = { dateDebut: '2027-03-01', dateFin: '2027-03-01', touteJournee: true, semaines: 1 }

  it("compte les dates, même au changement d'heure", () => {
    expect(nombreDates({ ...f, jusquAu: '2027-03-29' })).toBe(5)
    expect(nombreDates({ ...f, jusquAu: '2027-03-30', semaines: 2 })).toBe(3)
    expect(nombreDates({ ...f, semaines: null })).toBe(0)
  })

  it('refuse une répétition impossible', () => {
    const erreur = (champs) => erreurFormulaire({ ...f, ...champs }, '2027-01-01')
    expect(erreur({ jusquAu: '2027-03-29' })).toBe('')
    expect(erreur({ jusquAu: '' })).toContain("jusqu'à quelle date")
    expect(erreur({ jusquAu: '2028-03-29' })).toContain('52 fois')
    expect(erreur({ dateFin: '2027-03-08', jusquAu: '2027-03-29' })).toContain('intervalle')
    expect(corpsEvenement({ ...f, jusquAu: '2027-03-29' })).toMatchObject({
      semaines: 1,
      jusqu_au: '2027-03-29',
    })
  })
})

describe('formulaire « Fixer une date »', () => {
  const base = {
    type: 'repetition',
    dateDebut: '2026-12-04',
    dateFin: '2026-12-04',
    touteJournee: false,
    heureDebut: '19:00',
    heureFin: '22:00',
    lieu: ' Studio Nord ',
  }

  it('accepte un formulaire valide', () => {
    expect(erreurFormulaire(base, '2026-11-30')).toBe('')
    expect(corpsEvenement(base)).toEqual({
      type: 'repetition',
      date_debut: '2026-12-04',
      date_fin: null,
      toute_journee: false,
      heure_debut: '19:00',
      heure_fin: '22:00',
      lieu: 'Studio Nord',
    })
  })

  it('refuse une date passée ou des heures inversées', () => {
    expect(erreurFormulaire(base, '2026-12-05')).toMatch('déjà passée')
    expect(erreurFormulaire({ ...base, heureFin: '18:00' }, '2026-11-30')).toMatch("L'heure de fin")
    expect(erreurFormulaire({ ...base, dateFin: '2026-12-03' }, '2026-11-30')).toMatch(
      'jour de fin',
    )
  })

  it("autorise une fin avant le début sur plusieurs jours et n'envoie pas d'heures toute la journée", () => {
    const nuit = { ...base, dateFin: '2026-12-05', heureDebut: '20:00', heureFin: '02:00' }
    expect(erreurFormulaire(nuit, '2026-11-30')).toBe('')
    const journee = corpsEvenement({ ...base, touteJournee: true, lieu: '' })
    expect(journee).not.toHaveProperty('heure_debut')
    expect(journee.lieu).toBeNull()
  })
})

describe('type « autre »', () => {
  it('affiche le nom choisi', () => {
    expect(libelleType('autre', 'Enregistrement')).toBe('Enregistrement')
    expect(libelleType('concert', 'Concert à La Cave')).toBe('Concert')
    expect(titreEvenement({ type: 'autre', titre: 'Séance photo', lieu: 'Parc' })).toBe(
      'Séance photo',
    )
    expect(titreEvenement({ type: 'concert', titre: 'x', lieu: 'La Cave' })).toBe(
      'Concert à La Cave',
    )
    expect(
      resumeProchainEvenement({ type: 'autre', titre: 'Enregistrement', date_debut: '2026-12-04' }),
    ).toBe('Enregistrement ven. 4 déc')
  })

  it('exige un nom et l’envoie à l’API', () => {
    const f = {
      type: 'autre',
      titre: ' ',
      dateDebut: '2026-12-04',
      dateFin: '2026-12-04',
      touteJournee: true,
      lieu: '',
    }
    expect(erreurFormulaire(f, '2026-11-30')).toMatch('nom')
    expect(corpsEvenement({ ...f, titre: ' Enregistrement ' }).titre).toBe('Enregistrement')
  })
})

describe('dates longues et heures', () => {
  it('formate pour l’en-tête d’un évènement', () => {
    expect(libelleDateLongue({ date_debut: '2026-11-14', date_fin: '2026-11-14' })).toBe(
      'Samedi 14 novembre',
    )
    expect(libelleDateLongue({ date_debut: '2026-11-14', date_fin: '2026-11-15' })).toBe(
      'Samedi 14 novembre – dimanche 15 novembre',
    )
    expect(libelleHeure('18:30')).toBe('18h30')
    expect(nbMorceauxTexte(1)).toBe('1 morceau')
    expect(nbMorceauxTexte(5)).toBe('5 morceaux')
  })
})

describe('catalogue des morceaux pour la setlist', () => {
  const repertoires = [
    {
      id_rep: 1,
      nom_rep: 'Rock',
      morceaux: [
        { id_song: 10, titre_song: 'Smells Like Teen Spirit', compositeur: 'Nirvana' },
        { id_song: 11, titre_song: 'Black Dog', compositeur: 'Led Zeppelin' },
      ],
    },
    {
      id_rep: 2,
      nom_rep: 'Reprises Nirvana',
      morceaux: [{ id_song: 10, titre_song: 'Smells Like Teen Spirit', compositeur: 'Nirvana' }],
    },
    {
      id_rep: 3,
      nom_rep: 'Jazz',
      morceaux: [{ id_song: 12, titre_song: 'Valérie', compositeur: 'Amy Winehouse' }],
    },
  ]

  it('regroupe un morceau présent dans plusieurs répertoires', () => {
    const catalogue = catalogueMorceaux(repertoires)
    expect(catalogue.map((m) => m.titre_song)).toEqual([
      'Black Dog',
      'Smells Like Teen Spirit',
      'Valérie',
    ])
    expect(catalogue[1].repertoires).toEqual(['Rock', 'Reprises Nirvana'])
  })

  it('filtre par répertoire, par texte sans accents et sans les morceaux déjà ajoutés', () => {
    const catalogue = catalogueMorceaux(repertoires)
    const titres = (opts) => filtrerCatalogue(catalogue, opts).map((m) => m.titre_song)
    expect(titres({ idRep: 2 })).toEqual(['Smells Like Teen Spirit'])
    expect(titres({ recherche: 'valerie' })).toEqual(['Valérie'])
    expect(titres({ recherche: 'zeppelin' })).toEqual(['Black Dog'])
    expect(titres({ exclus: new Set([10, 11]) })).toEqual(['Valérie'])
  })
})

describe('ajouter un répertoire entier', () => {
  it('compte les morceaux qui restent à ajouter', () => {
    const repertoires = [
      { id_rep: 1, nom_rep: 'Rock', morceaux: [{ id_song: 1 }, { id_song: 2 }] },
      { id_rep: 2, nom_rep: 'Jazz', morceaux: [] },
    ]
    expect(resumeRepertoires(repertoires, new Set([2]))).toEqual([
      { id_rep: 1, nom_rep: 'Rock', total: 2, restants: 1 },
      { id_rep: 2, nom_rep: 'Jazz', total: 0, restants: 0 },
    ])
  })
})
