import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '@/services/api'
import { activiteApi } from '@/services/activite'
import { evenementsApi } from '@/services/evenements'
import { groupesApi } from '@/services/groupes'
import { musiqueApi } from '@/services/musique'
import { repertoiresApi } from '@/services/repertoires'
import { codeEvenement, concert, repertoire } from '@/tests/donnees'
import { ADRESSE_QUEEN, PAUL, QUEEN, monterPage } from '@/tests/monter'

const MEMBRE = [{ ...QUEEN, mon_role: 'membre' }]
let page

beforeEach(() => {
  vi.spyOn(groupesApi, 'detail').mockResolvedValue(QUEEN)
})

afterEach(() => {
  page.demonter()
  vi.restoreAllMocks()
})

describe('aperçu du groupe', () => {
  beforeEach(() => {
    vi.spyOn(evenementsApi, 'aVenir').mockResolvedValue([concert()])
  })

  it('affiche les évènements et envoie ma réponse', async () => {
    const present = concert({
      presents: [{ id_user: 1, nom_user: 'Paul' }],
      sans_reponse: [{ id_user: 2, nom_user: 'Arthur' }],
      ma_reponse: 'present',
    })
    vi.spyOn(evenementsApi, 'repondre').mockResolvedValue(present)
    page = await monterPage(ADRESSE_QUEEN)
    expect(page.racine.querySelector('.event-card').textContent).toContain('La Cave')
    // Une seule entrée vers la page de l'évènement, qui a ses propres onglets.
    expect(page.racine.querySelectorAll('.event-card .event-preparer')).toHaveLength(1)
    await page.cliquer('Je viens')

    expect(evenementsApi.repondre.mock.calls[0].slice(0, 4)).toEqual([
      'jeton',
      QUEEN.code_grp,
      codeEvenement(5),
      'present',
    ])
    expect(page.bouton('Je viens').getAttribute('aria-pressed')).toBe('true')
    expect(page.racine.querySelector('.event-stats').textContent).toContain('1/2')
  })

  it("répond « Je ne peux pas » avec un commentaire ; « Peut-être » n'existe plus", async () => {
    const moi = { id_user: 1, nom_user: 'Paul' }
    const reponse = { sans_reponse: [], ma_reponse: 'absent' }
    vi.spyOn(evenementsApi, 'repondre')
      .mockResolvedValueOnce(concert({ ...reponse, absents: [moi] }))
      .mockResolvedValue(
        concert({ ...reponse, absents: [{ ...moi, commentaire: 'Je finis tard' }] }),
      )
    page = await monterPage(ADRESSE_QUEEN)
    expect(page.bouton('+ Ajouter un commentaire')).toBeUndefined()
    expect(page.bouton('Peut-être')).toBeUndefined()
    await page.cliquer('Je ne peux pas')
    await page.cliquer('+ Ajouter un commentaire')
    await page.saisir('.saisie input', 'Je finis tard')
    await page.envoyer('.saisie')

    expect(evenementsApi.repondre).toHaveBeenLastCalledWith(
      'jeton',
      QUEEN.code_grp,
      codeEvenement(5),
      'absent',
      'Je finis tard',
    )
    expect(page.racine.querySelector('.commentaires li').textContent).toContain('Paul')
    expect(page.racine.querySelector('.event-stats').textContent).toContain('1/1')
  })

  it('supprime un évènement après confirmation', async () => {
    vi.spyOn(evenementsApi, 'supprimer').mockResolvedValue(null)
    page = await monterPage(ADRESSE_QUEEN)
    evenementsApi.aVenir.mockResolvedValue([])
    await page.cliquer(page.racine.querySelector('[aria-label="Supprimer Concert à La Cave"]'))
    expect(evenementsApi.supprimer).not.toHaveBeenCalled()
    await page.cliquer(page.racine.querySelector('.confirmation-modale .danger'))

    expect(evenementsApi.supprimer.mock.calls[0].slice(0, 3)).toEqual([
      'jeton',
      QUEEN.code_grp,
      codeEvenement(5),
    ])
    expect(page.texte()).toContain('Aucun évènement prévu')
  })

  it('un admin relance ceux qui n’ont pas répondu', async () => {
    vi.spyOn(evenementsApi, 'relancer').mockResolvedValue({ nb_relances: 1 })
    page = await monterPage(ADRESSE_QUEEN)
    await page.cliquer('Relancer')
    expect(evenementsApi.relancer).toHaveBeenCalledWith('jeton', QUEEN.code_grp, codeEvenement(5))
    expect(page.texte()).toContain('Rappel envoyé à 1 musicien pour')
    page.demonter()
    page = await monterPage(ADRESSE_QUEEN, { groupes: MEMBRE })
    expect(page.bouton('Relancer')).toBeUndefined()
  })

  it('supprime une date récurrente et les suivantes', async () => {
    const dates = [5, 6, 7].map((id, i) =>
      concert({ code_event: codeEvenement(id), id_serie: 5, date_debut: `2030-11-${15 + 7 * i}` }),
    )
    evenementsApi.aVenir.mockResolvedValue(dates)
    vi.spyOn(evenementsApi, 'supprimer').mockResolvedValue(null)
    page = await monterPage(ADRESSE_QUEEN)
    await page.cliquer(page.racine.querySelectorAll('.btn-delete')[1])
    expect(evenementsApi.supprimer).not.toHaveBeenCalled()
    await page.cliquer('Cette date et les suivantes')
    expect(evenementsApi.supprimer).toHaveBeenCalledWith(
      'jeton',
      QUEEN.code_grp,
      codeEvenement(6),
      true,
    )
    expect(page.racine.querySelectorAll('.event-card')).toHaveLength(1)
    expect(page.racine.querySelector('.supprimer-serie')).toBeNull()
  })

  it('un admin fixe une date', async () => {
    vi.spyOn(evenementsApi, 'creer').mockResolvedValue(concert())
    page = await monterPage(ADRESSE_QUEEN)
    evenementsApi.aVenir.mockResolvedValue([concert(), concert({ code_event: codeEvenement(6) })])
    await page.cliquer('+ Fixer une date')
    await page.cliquer('Concert')
    await page.envoyer('.event-form')

    expect(evenementsApi.creer.mock.calls[0][2]).toMatchObject({
      type: 'concert',
      heure_debut: '19:00',
      heure_fin: '22:00',
    })
    expect(page.racine.querySelector('.event-form')).toBeNull()
    expect(page.racine.querySelectorAll('.event-card')).toHaveLength(2)
  })

  it("les options rares du formulaire ne s'affichent que sur demande", async () => {
    vi.spyOn(evenementsApi, 'creer').mockResolvedValue(concert())
    page = await monterPage(ADRESSE_QUEEN)
    await page.cliquer('+ Fixer une date')
    const formulaire = page.racine.querySelector('.event-form')
    expect(formulaire.querySelectorAll('input[type="date"]')).toHaveLength(1)
    expect(formulaire.querySelector('select')).toBeNull()

    await page.cliquer("+ Plus d'options")
    await page.cliquer(formulaire.querySelector('.options input[type="checkbox"]'))
    expect(formulaire.querySelectorAll('input[type="date"]')).toHaveLength(2)
    expect(formulaire.querySelector('select')).not.toBeNull()

    await page.envoyer('.event-form')
    expect(evenementsApi.creer.mock.calls[0][2]).toMatchObject({ date_fin: null })
  })

  it('un membre ne peut ni créer ni supprimer', async () => {
    page = await monterPage(ADRESSE_QUEEN, { groupes: MEMBRE })
    expect(page.bouton('+ Fixer une date')).toBeUndefined()
    expect(page.racine.querySelector('[aria-label^="Supprimer"]')).toBeNull()
  })

  it("affiche l'erreur de chargement", async () => {
    evenementsApi.aVenir.mockRejectedValue(new ApiError('Serveur en panne.', 500))
    page = await monterPage(ADRESSE_QUEEN)
    expect(page.racine.querySelector('[role="alert"]').textContent).toContain('Serveur en panne.')
  })

  it("un groupe dont je ne fais pas partie n'est pas affiché", async () => {
    page = await monterPage('/groups/autre-groupe-Zz9Yy8Xx7W')
    expect(page.texte()).toContain('Groupe introuvable')
    expect(evenementsApi.aVenir).not.toHaveBeenCalled()
  })
})

describe('onglet Répertoires', () => {
  beforeEach(() => {
    vi.spyOn(repertoiresApi, 'lister').mockResolvedValue([
      repertoire(),
      repertoire({ id_rep: 2, nom_rep: 'Jazz', morceaux: [] }),
    ])
  })

  it('affiche les morceaux, leurs liens et leurs pièces jointes', async () => {
    page = await monterPage(`${ADRESSE_QUEEN}?tab=repertoires`)
    const ligne = page.racine.querySelector('tbody tr')
    expect(ligne.textContent).toContain('Innuendo')
    expect(ligne.textContent).toContain('YouTube')
    expect(ligne.textContent).toContain('partition.pdf')
    await page.saisir('select', '2')
    expect(page.texte()).toContain('Aucun morceau pour le moment')
  })

  it('filtre et trie un long répertoire', async () => {
    const titres = ['Zombie', 'Écho', 'Angie', 'Creep', 'Hurt', 'Yellow', 'Beat It', 'Dreams']
    const morceaux = titres.map((titre_song, i) => ({
      ...repertoire().morceaux[0],
      id_song: i + 1,
      titre_song,
      position: i + 1,
    }))
    repertoiresApi.lister.mockResolvedValue([repertoire({ morceaux })])
    page = await monterPage(`${ADRESSE_QUEEN}?tab=repertoires`)
    const titresAffiches = () =>
      [...page.racine.querySelectorAll('tbody .song-title')].map((td) => td.textContent.trim())

    await page.saisir('.filtre input', 'echo')
    expect(titresAffiches()).toEqual(['Écho'])
    await page.saisir('.filtre input', 'xyz')
    expect(page.texte()).toContain('Aucun morceau ne correspond à « xyz »')

    await page.saisir('.filtre input', '')
    await page.cliquer('Titre')
    expect(titresAffiches().slice(0, 3)).toEqual(['Angie', 'Beat It', 'Creep'])
    await page.cliquer('Titre')
    expect(titresAffiches()[0]).toBe('Zombie')
    await page.cliquer('Titre')
    expect(titresAffiches()).toEqual(titres)
  })

  it('ajoute un morceau avec une pièce jointe', async () => {
    const bijou = { id_song: 2, titre_song: 'Bijou', compositeur: 'Queen', pieces_jointes: [] }
    const pj = { id_pj: 4, nom_fichier: 'tab.txt', type_mime: 'text/plain', taille: 3 }
    vi.spyOn(repertoiresApi, 'ajouterMorceau').mockResolvedValue(bijou)
    vi.spyOn(repertoiresApi, 'ajouterPiecesJointes').mockResolvedValue([pj])
    page = await monterPage(`${ADRESSE_QUEEN}?tab=repertoires`)
    await page.cliquer('+ Ajouter un morceau')
    await page.saisir('#titre-morceau', ' Bijou ')
    await page.saisir('#artiste-morceau', 'Queen')
    await page.saisir('#duree-morceau', '2:28')
    const champ = page.racine.querySelector('#pj-morceau')
    Object.defineProperty(champ, 'files', { value: [new File(['abc'], 'tab.txt')] })
    Object.defineProperty(champ, 'value', { value: '', writable: true })
    champ.dispatchEvent(new Event('change'))
    await page.envoyer('.manual-form')

    expect(repertoiresApi.ajouterMorceau.mock.calls[0]).toEqual([
      'jeton',
      QUEEN.code_grp,
      1,
      expect.objectContaining({ titre_song: 'Bijou', lien_youtube: null, duree: 148 }),
    ])
    expect(page.texte()).toContain('Bijou ajouté au répertoire avec 1 pièce jointe.')
    expect(page.racine.querySelectorAll('tbody tr')[1].textContent).toContain('tab.txt')
  })

  it("change la durée d'un morceau", async () => {
    vi.spyOn(repertoiresApi, 'modifierMorceau').mockResolvedValue({ id_song: 1, duree: 400 })
    page = await monterPage(`${ADRESSE_QUEEN}?tab=repertoires`)
    await page.cliquer('6:30')
    await page.saisir('tbody .edition input', '6:99')
    await page.envoyer('tbody .edition')
    expect(page.racine.querySelector('tbody [role="alert"]').textContent).toContain('3:45')
    await page.saisir('tbody .edition input', '6:40')
    await page.envoyer('tbody .edition')
    expect(repertoiresApi.modifierMorceau).toHaveBeenCalledWith('jeton', QUEEN.code_grp, 1, 1, {
      duree: 400,
    })
    expect(page.bouton('6:40')).toBeDefined()
  })

  it('modifie un morceau dans une fenêtre', async () => {
    vi.spyOn(repertoiresApi, 'modifierMorceau').mockResolvedValue({
      ...repertoire().morceaux[0],
      titre_song: 'Innuendo (live)',
    })
    page = await monterPage(`${ADRESSE_QUEEN}?tab=repertoires`)
    await page.cliquer(page.racine.querySelector('.song-actions .declencheur'))
    await page.cliquer('Modifier')
    await page.saisir('#titre-morceau-modif', 'Innuendo (live)')
    await page.envoyer('.modifier-morceau form')
    expect(repertoiresApi.modifierMorceau).toHaveBeenCalledWith(
      'jeton',
      QUEEN.code_grp,
      1,
      1,
      expect.objectContaining({
        titre_song: 'Innuendo (live)',
        lien_youtube: 'https://youtu.be/x',
        duree: 390,
      }),
    )
    expect(page.racine.querySelector('.modifier-morceau')).toBeNull()
    expect(page.racine.querySelector('tbody tr').textContent).toContain('Innuendo (live)')
  })

  it('renomme puis supprime un répertoire', async () => {
    vi.spyOn(repertoiresApi, 'renommer').mockResolvedValue({ nom_rep: 'Hard rock' })
    vi.spyOn(repertoiresApi, 'supprimer').mockResolvedValue(null)
    page = await monterPage(`${ADRESSE_QUEEN}?tab=repertoires`)
    await page.cliquer('Renommer')
    await page.saisir('.renommer input', ' Hard rock ')
    await page.envoyer('.renommer')
    expect(repertoiresApi.renommer).toHaveBeenCalledWith('jeton', QUEEN.code_grp, 1, 'Hard rock')
    expect(page.racine.querySelector('option').textContent).toContain('Hard rock')

    await page.cliquer('Supprimer le répertoire')
    expect(repertoiresApi.supprimer).not.toHaveBeenCalled()
    await page.cliquer(page.racine.querySelector('.confirmation-modale .danger'))
    expect(repertoiresApi.supprimer).toHaveBeenCalledWith('jeton', QUEEN.code_grp, 1)
    expect(page.racine.querySelector('select').value).toBe('2')
  })

  it("propose un morceau d'un autre répertoire et le réutilise", async () => {
    repertoiresApi.lister.mockResolvedValue([
      repertoire(),
      repertoire({ id_rep: 2, nom_rep: 'Jazz', morceaux: [] }),
    ])
    vi.spyOn(repertoiresApi, 'reutiliserMorceau').mockResolvedValue({
      ...repertoire().morceaux[0],
      position: 1,
    })
    vi.spyOn(repertoiresApi, 'ajouterMorceau')
    page = await monterPage(`${ADRESSE_QUEEN}?tab=repertoires`)
    await page.saisir('select', '2')
    await page.cliquer('+ Ajouter un morceau')
    await page.saisir('#titre-morceau', 'inuendo')
    expect(page.racine.querySelector('.propositions').textContent).toContain('dans Rock')
    await page.cliquer('Réutiliser')
    expect(repertoiresApi.reutiliserMorceau).toHaveBeenCalledWith('jeton', QUEEN.code_grp, 2, 1)
    expect(repertoiresApi.ajouterMorceau).not.toHaveBeenCalled()
    expect(page.racine.querySelector('tbody tr').textContent).toContain('Innuendo')
    expect(page.racine.querySelector('#titre-morceau')).toBeNull()
  })

  it('remplit le formulaire depuis la recherche Apple Music', async () => {
    vi.spyOn(musiqueApi, 'rechercher').mockResolvedValue([
      {
        titre: 'Lithium',
        artiste: 'Nirvana',
        album: 'Nevermind',
        duree: 257,
        pochette: 'https://is1-ssl.mzstatic.com/x.jpg',
        lien_apple: 'https://music.apple.com/fr/album/lithium/1?i=2',
      },
    ])
    vi.spyOn(repertoiresApi, 'ajouterMorceau').mockResolvedValue({
      id_song: 9,
      titre_song: 'Lithium',
      pieces_jointes: [],
    })
    page = await monterPage(`${ADRESSE_QUEEN}?tab=repertoires`)
    await page.cliquer('+ Ajouter un morceau')
    await page.saisir('#titre-morceau', 'lithium')
    await page.cliquer('Rechercher')
    expect(musiqueApi.rechercher).toHaveBeenCalledWith('jeton', 'lithium')
    await page.cliquer(page.racine.querySelector('.resultats button'))
    expect(page.racine.querySelector('#duree-morceau').value).toBe('4:17')
    await page.envoyer('.manual-form')
    expect(repertoiresApi.ajouterMorceau.mock.calls[0][3]).toEqual(
      expect.objectContaining({
        titre_song: 'Lithium',
        compositeur: 'Nirvana',
        duree: 257,
        lien_apple: 'https://music.apple.com/fr/album/lithium/1?i=2',
        url_img: 'https://is1-ssl.mzstatic.com/x.jpg',
      }),
    )
  })

  it("cherche un morceau à partir du seul nom de l'artiste", async () => {
    vi.spyOn(musiqueApi, 'rechercher').mockResolvedValue([
      { titre: 'Lithium', artiste: 'Nirvana', album: null, duree: null, pochette: null },
    ])
    page = await monterPage(`${ADRESSE_QUEEN}?tab=repertoires`)
    await page.cliquer('+ Ajouter un morceau')
    await page.saisir('#artiste-morceau', '  Nirvana ')
    await page.cliquer('Rechercher')
    expect(musiqueApi.rechercher).toHaveBeenCalledWith('jeton', 'Nirvana')
    await page.cliquer(page.racine.querySelector('.resultats button'))
    expect(page.racine.querySelector('#titre-morceau').value).toBe('Lithium')
  })

  it('retire un morceau et crée un répertoire', async () => {
    vi.spyOn(repertoiresApi, 'retirerMorceau').mockResolvedValue(null)
    vi.spyOn(repertoiresApi, 'creer').mockResolvedValue({ id_rep: 3, nom_rep: 'Pop', morceaux: [] })
    page = await monterPage(`${ADRESSE_QUEEN}?tab=repertoires`)
    await page.cliquer(page.racine.querySelector('.song-actions .declencheur'))
    await page.cliquer(page.racine.querySelector('.menu .danger'))
    expect(page.texte()).toContain('Aucun morceau pour le moment')
    await page.cliquer('Annuler')
    expect(page.racine.querySelector('tbody tr').textContent).toContain('Innuendo')
    expect(repertoiresApi.retirerMorceau).not.toHaveBeenCalled()

    await page.cliquer(page.racine.querySelector('.song-actions .declencheur'))
    await page.cliquer(page.racine.querySelector('.menu .danger'))
    expect(page.texte()).toContain('Innuendo retiré du répertoire.')

    await page.saisir('#nouveau-repertoire', 'Pop')
    await page.envoyer('.create-repertoire')
    expect(page.racine.querySelector('select').value).toBe('3')
    expect(page.texte()).toContain('Répertoire créé.')
    page.demonter()
    expect(repertoiresApi.retirerMorceau.mock.calls[0].slice(0, 4)).toEqual([
      'jeton',
      QUEEN.code_grp,
      1,
      1,
    ])
  })
})

describe('onglet Membres', () => {
  const membres = () => ({
    membres: [
      { ...PAUL, role: 'admin' },
      { id_user: 2, nom_user: 'Arthur', email_user: 'arthur@example.test', role: 'membre' },
    ],
    invitations: [{ id_invit: 7, email_invit: 'zoe@example.test', nom_user: null }],
  })

  beforeEach(() => {
    vi.spyOn(groupesApi, 'membres').mockImplementation(async () => membres())
  })

  it('invite, nomme admin et retire un musicien', async () => {
    vi.spyOn(groupesApi, 'inviter').mockResolvedValue({
      id_invit: 8,
      email_invit: 'bob@example.test',
      nom_user: null,
    })
    vi.spyOn(groupesApi, 'changerRole').mockResolvedValue({ role: 'admin' })
    vi.spyOn(groupesApi, 'retirerMembre').mockResolvedValue(null)
    page = await monterPage(`${ADRESSE_QUEEN}?tab=membres`)
    expect(page.racine.querySelectorAll('.member-row')).toHaveLength(3)

    await page.saisir('#invite-email', 'bob@example.test')
    await page.envoyer('.invite-form')
    expect(groupesApi.inviter).toHaveBeenCalledWith('jeton', QUEEN.code_grp, 'bob@example.test')

    await page.cliquer('Nommer admin')
    expect(groupesApi.changerRole).toHaveBeenCalledWith('jeton', QUEEN.code_grp, 2, 'admin')

    await page.cliquer(page.racine.querySelectorAll('.member-row .btn-danger')[0])
    await page.cliquer(page.racine.querySelector('.confirmation-modale button')) // Annuler
    expect(groupesApi.retirerMembre).not.toHaveBeenCalled()
    await page.cliquer(page.racine.querySelectorAll('.member-row .btn-danger')[0])
    await page.cliquer(page.racine.querySelector('.confirmation-modale .danger'))
    expect(groupesApi.retirerMembre).toHaveBeenCalledWith('jeton', QUEEN.code_grp, 2)
  })

  it('un admin change le nom et la description du groupe', async () => {
    vi.spyOn(groupesApi, 'modifier').mockResolvedValue({
      ...QUEEN,
      nom_grp: 'Queen II',
      description_grp: 'Rock',
    })
    page = await monterPage(`${ADRESSE_QUEEN}?tab=membres`)
    await page.saisir('#nom-groupe', 'Queen II')
    await page.saisir('#description-groupe', 'Rock')
    await page.envoyer('.identite')
    expect(groupesApi.modifier).toHaveBeenCalledWith('jeton', QUEEN.code_grp, {
      nom: 'Queen II',
      description: 'Rock',
    })
    expect(page.racine.querySelector('.group-header').textContent).toContain('Queen II')
    expect(page.racine.querySelector('.group-header').textContent).toContain('Rock')
  })

  it('un membre change ses propres rôles de musicien', async () => {
    vi.spyOn(groupesApi, 'changerFonctions').mockResolvedValue({
      fonctions: ['Chant', 'Thérémine'],
    })
    page = await monterPage(`${ADRESSE_QUEEN}?tab=membres`, { groupes: MEMBRE })
    const boutons = [...page.racine.querySelectorAll('.fonctions button')]
    expect(boutons).toHaveLength(1) // seulement sur sa propre ligne
    await page.cliquer('+ Ajouter un rôle')
    await page.cliquer('Chant')
    await page.saisir('.fonctions input', ' Thérémine ')
    await page.envoyer('.edition')

    const envoi = ['jeton', QUEEN.code_grp, 1, ['Chant', 'Thérémine']]
    expect(groupesApi.changerFonctions).toHaveBeenCalledWith(...envoi)
    expect(page.racine.querySelector('.member-row .fonctions').textContent).toContain('Thérémine')
  })

  it('un membre voit la liste sans pouvoir la gérer', async () => {
    page = await monterPage(`${ADRESSE_QUEEN}?tab=membres`, { groupes: MEMBRE })
    expect(page.texte()).toContain('Arthur')
    expect(page.racine.querySelector('.invite-form')).toBeNull()
    expect(page.racine.querySelector('.identite')).toBeNull()
    expect(page.racine.querySelector('.member-row .btn-danger')).toBeNull()
  })
})

describe('onglet Activité', () => {
  it('affiche le journal du groupe par jour', async () => {
    vi.spyOn(activiteApi, 'lister').mockResolvedValue([
      {
        id_activite: 2,
        action: 'setlist_modifiee',
        cible: 'Concert à La Cave',
        auteur: 'Arthur',
        date: new Date().toISOString(),
      },
      {
        id_activite: 1,
        action: 'membre_rejoint',
        cible: null,
        auteur: null,
        date: new Date().toISOString(),
      },
    ])
    page = await monterPage(`${ADRESSE_QUEEN}?tab=activite`)
    expect(activiteApi.lister).toHaveBeenCalledWith('jeton', QUEEN.code_grp, 0)
    expect(page.texte()).toContain("Aujourd'hui")
    expect(page.texte()).toContain('Arthur a modifié la setlist de « Concert à La Cave »')
    expect(page.texte()).toContain('Un ancien membre a rejoint le groupe')
    expect(page.bouton('Voir plus')).toBeUndefined()
  })
})
