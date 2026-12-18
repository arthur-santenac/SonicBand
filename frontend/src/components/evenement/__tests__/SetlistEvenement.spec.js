import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import SetlistEvenement from '@/components/evenement/SetlistEvenement.vue'
import { DELAI_REGROUPEMENT } from '@/composables/useTempsReel'
import { ApiError } from '@/services/api'
import { evenementsApi } from '@/services/evenements'
import { repertoiresApi } from '@/services/repertoires'
import { prevenir } from '@/services/tempsReel'

const CONFLIT = "La setlist a changé entre-temps : vérifie l'ordre et recommence."

const morceau = (id, titre, position) => ({
  id_song: id,
  titre_song: titre,
  compositeur: 'Queen',
  repertoires: [],
  position,
})

describe('SetlistEvenement, setlist modifiée par un autre admin', () => {
  let app, racine

  const titres = () =>
    [...racine.querySelectorAll('.setlist-item strong')].map((e) => e.textContent)
  const alerte = () => racine.querySelector('[role="alert"]')?.textContent.trim()

  beforeEach(async () => {
    vi.useFakeTimers()
    vi.spyOn(repertoiresApi, 'lister').mockResolvedValue([])
    vi.spyOn(evenementsApi, 'setlist')
      .mockResolvedValueOnce([morceau(1, 'Innuendo', 1), morceau(2, 'Bijou', 2)])
      .mockResolvedValue([morceau(2, 'Bijou', 1), morceau(3, 'Delilah', 2)])
    vi.spyOn(evenementsApi, 'ordonnerSetlist').mockRejectedValue(new ApiError(CONFLIT, 409))

    racine = document.createElement('div')
    app = createApp(SetlistEvenement, {
      codeGrp: 'Qn7Rt2Lp9X',
      evenement: { id_event: 5, code_event: 'Ev005Kd2Mx', type: 'concert', toute_journee: true },
      estAdmin: true,
    })
    app.use(createPinia())
    app.mount(racine)
    await vi.advanceTimersByTimeAsync(0)
  })

  afterEach(() => {
    app.unmount()
    vi.restoreAllMocks()
    vi.useRealTimers()
  })

  it('recharge la setlist et garde le message affiché', async () => {
    expect(titres()).toEqual(['Innuendo', 'Bijou'])
    racine.querySelector('[aria-label="Descendre Innuendo"]').click()
    await vi.advanceTimersByTimeAsync(0)

    expect(titres()).toEqual(['Bijou', 'Delilah'])
    expect(alerte()).toBe(CONFLIT)
  })

  it("garde le message quand le temps réel signale la modification de l'autre admin", async () => {
    racine.querySelector('[aria-label="Descendre Innuendo"]').click()
    prevenir({ type: 'maj', code_grp: 'Qn7Rt2Lp9X' })
    await vi.advanceTimersByTimeAsync(DELAI_REGROUPEMENT)

    expect(evenementsApi.setlist).toHaveBeenCalledTimes(3)
    expect(alerte()).toBe(CONFLIT)
  })
})
