import { afterEach, describe, expect, it, vi } from 'vitest'
import { evenementsApi } from '@/services/evenements'
import { groupesApi } from '@/services/groupes'
import { notificationsApi } from '@/services/notifications'
import { codeEvenement } from '@/tests/donnees'
import { ADRESSE_QUEEN, QUEEN, monterPage } from '@/tests/monter'

const AIR = { ...QUEEN, code_grp: 'Ai2Rb4Kc6D', nom_grp: 'Air' }

let page

afterEach(() => {
  page.demonter()
  vi.restoreAllMocks()
})

describe('accueil', () => {
  it('liste mes groupes et leur prochain évènement', async () => {
    const prochain = {
      code_event: codeEvenement(5),
      type: 'concert',
      titre: 'x',
      date_debut: '2030-11-15',
    }
    page = await monterPage('/home', {
      groupes: [{ ...QUEEN, prochain_evenement: prochain }, AIR],
    })
    const cartes = [...page.racine.querySelectorAll('.group-card:not(.create-card)')]
    expect(cartes.map((c) => c.querySelector('h3').textContent)).toEqual(['Queen', 'Air'])
    expect(cartes[0].textContent).toContain('Concert ven. 15 nov')
    expect(cartes[1].textContent).toContain('Aucun événement')
  })

  it('accepte une invitation depuis la boîte de réception', async () => {
    const air = { ...AIR, mon_role: 'membre' }
    vi.spyOn(groupesApi, 'accepter').mockResolvedValue(air)
    page = await monterPage('/home', {
      invitations: [
        {
          id_invit: 9,
          code_grp: AIR.code_grp,
          nom_grp: 'Air',
          url_photo: null,
          invite_par: 'Zoé',
        },
      ],
    })
    expect(page.racine.querySelector('.badge').textContent).toBe('1')
    await page.cliquer(page.racine.querySelector('[aria-label="Boîte de réception"]'))
    expect(page.texte()).toContain('Invité par Zoé')
    await page.cliquer('Accepter')

    expect(groupesApi.accepter).toHaveBeenCalledWith('jeton', 9)
    // La page du groupe est chargée à la demande.
    await vi.waitFor(
      () => expect(page.router.currentRoute.value.fullPath).toBe('/groups/air-Ai2Rb4Kc6D'),
      {
        timeout: 4000,
      },
    )
    expect(page.racine.querySelector('.badge')).toBeNull()
  })

  it('affiche les rappels, les marque lus et ouvre le groupe', async () => {
    vi.spyOn(notificationsApi, 'marquerLues').mockResolvedValue(null)
    page = await monterPage('/home', {
      notifications: [
        {
          id_notif: 1,
          type: 'sans_reponse',
          lue: false,
          code_event: codeEvenement(5),
          titre: 'Concert à La Cave',
          date_debut: '2030-11-15',
          code_grp: QUEEN.code_grp,
          nom_grp: 'Queen',
        },
      ],
    })
    expect(page.racine.querySelector('.badge').textContent).toBe('1')
    await page.cliquer(page.racine.querySelector('[aria-label="Boîte de réception"]'))
    expect(notificationsApi.marquerLues).toHaveBeenCalledOnce()
    const rappel = page.racine.querySelector('.notifications a')
    expect(rappel.textContent).toContain('Concert à La Cave · Vendredi 15 novembre · Queen')
    expect(rappel.className).toContain('nouvelle')
    expect(rappel.getAttribute('href')).toBe(ADRESSE_QUEEN)
    await page.cliquer(page.racine.querySelector('.close-btn'))
    expect(page.racine.querySelector('.badge')).toBeNull()
  })

  it('déconnecte depuis le menu du profil', async () => {
    page = await monterPage('/home')
    await page.cliquer(page.racine.querySelector('[aria-label="Mon profil"]'))
    await page.cliquer('Se déconnecter')
    expect(page.auth.token).toBeNull()
    expect(page.router.currentRoute.value.name).toBe('login')
  })
})

describe('création de groupe', () => {
  it("crée le groupe puis passe à l'invitation des musiciens", async () => {
    vi.spyOn(groupesApi, 'creer').mockResolvedValue({
      ...QUEEN,
      code_grp: 'Mu3Se5Xy7Z',
      nom_grp: 'Muse',
    })
    vi.spyOn(groupesApi, 'membres').mockResolvedValue({ membres: [], invitations: [] })
    page = await monterPage('/groups/new')
    await page.saisir('#nom-groupe', '  Muse ')
    await page.envoyer('.wizard form')

    expect(groupesApi.creer).toHaveBeenCalledWith('jeton', 'Muse')
    await vi.waitFor(
      () =>
        expect(page.router.currentRoute.value.fullPath).toBe('/groups/muse-Mu3Se5Xy7Z/musiciens'),
      { timeout: 4000 },
    )
    expect(page.racine.querySelector('h1').textContent).toBe('Gère les musiciens')
  })

  it('limite chaque liste du tableau de bord à 5 dates', async () => {
    const dates = Array.from({ length: 7 }, (_, i) => ({
      code_grp: QUEEN.code_grp,
      nom_grp: 'Queen',
      code_event: codeEvenement(10 + i),
      titre: `Répétition ${i}`,
      type: 'repetition',
      date_debut: `2030-11-${10 + i}`,
      date_fin: `2030-11-${10 + i}`,
      heure_debut: '20:00',
      heure_fin: '22:00',
      toute_journee: false,
      lieu: 'Studio',
      ma_reponse: 'present',
    }))
    page = await monterPage('/home', {
      tableau: { prochaines: dates, a_repondre: [], a_apporter: [] },
    })
    const prochaines = () => page.racine.querySelectorAll('.carte li')
    expect(prochaines()).toHaveLength(5)
    await page.cliquer('Voir tout (7)')
    expect(prochaines()).toHaveLength(7)
    await page.cliquer('Voir moins')
    expect(prochaines()).toHaveLength(5)
  })

  it('montre mes prochaines dates et répond depuis le tableau de bord', async () => {
    const date = {
      code_grp: QUEEN.code_grp,
      nom_grp: 'Queen',
      code_event: codeEvenement(5),
      titre: 'Concert à La Cave',
      type: 'concert',
      date_debut: '2030-11-15',
      date_fin: '2030-11-15',
      heure_debut: '20:00',
      heure_fin: '23:00',
      toute_journee: false,
      lieu: 'La Cave',
      ma_reponse: null,
    }
    vi.spyOn(evenementsApi, 'repondre').mockResolvedValue({})
    page = await monterPage('/home', {
      tableau: {
        prochaines: [date],
        a_repondre: [date],
        a_apporter: [{ id_equipement: 3, nom_equipement: 'Ampli', charge: false, evenement: date }],
      },
    })
    const texte = page.texte()
    expect(texte).toContain('À répondre')
    expect(texte).toContain('Une date attend ta réponse.')
    expect(texte).toContain('Queen · Ven 15 nov · 20h – 23h')
    expect(texte).toContain('Ampli')
    await page.cliquer('Je viens')
    expect(evenementsApi.repondre).toHaveBeenCalledWith(
      'jeton',
      QUEEN.code_grp,
      codeEvenement(5),
      'present',
    )
    expect(page.texte()).not.toContain('À répondre')
    expect(page.racine.querySelector('.ma-reponse').textContent.trim()).toBe('Je viens')
  })
})
