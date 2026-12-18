import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { nextTick, ref } from 'vue'
import { createPinia, setActivePinia } from 'pinia'
import { attendre } from '@/tests/monter'
import { usePhotoGroupe, viderPhotos } from '@/composables/photoGroupe'
import { groupesApi } from '@/services/groupes'
import { useAuthStore } from '@/stores/auth'

beforeEach(() => {
  setActivePinia(createPinia())
  useAuthStore().token = 'jeton'
  let n = 0
  URL.createObjectURL = vi.fn(() => `blob:${++n}`)
  URL.revokeObjectURL = vi.fn()
})

afterEach(() => {
  viderPhotos()
  vi.restoreAllMocks()
})

describe('usePhotoGroupe', () => {
  it('télécharge chaque photo une seule fois', async () => {
    const photo = vi.spyOn(groupesApi, 'photo').mockResolvedValue(new Blob())
    const a = usePhotoGroupe('/api/groupes/1/photo')
    const b = usePhotoGroupe('/api/groupes/1/photo')
    await attendre()
    expect(photo).toHaveBeenCalledTimes(1)
    expect(photo).toHaveBeenCalledWith('jeton', '/api/groupes/1/photo')
    expect(a.value).toBe('blob:1')
    expect(b.value).toBe('blob:1')
  })

  it('suit le changement d’adresse et ignore une adresse vide', async () => {
    vi.spyOn(groupesApi, 'photo').mockResolvedValue(new Blob())
    const url = ref(null)
    const src = usePhotoGroupe(url)
    await attendre()
    expect(src.value).toBeNull()
    url.value = '/api/groupes/2/photo'
    await nextTick()
    await attendre()
    expect(src.value).toBe('blob:1')
  })

  it('garde l’initiale si le téléchargement échoue, puis retente', async () => {
    const photo = vi.spyOn(groupesApi, 'photo').mockRejectedValueOnce(new Error('404'))
    const src = usePhotoGroupe('/api/groupes/3/photo')
    await attendre()
    expect(src.value).toBeNull()
    photo.mockResolvedValue(new Blob())
    const nouvel = usePhotoGroupe('/api/groupes/3/photo')
    await attendre()
    expect(photo).toHaveBeenCalledTimes(2)
    expect(nouvel.value).toBe('blob:1')
  })

  it('libère les images à la déconnexion', async () => {
    vi.spyOn(groupesApi, 'photo').mockResolvedValue(new Blob())
    usePhotoGroupe('/api/groupes/4/photo')
    await attendre()
    viderPhotos()
    await attendre()
    expect(URL.revokeObjectURL).toHaveBeenCalledWith('blob:1')
  })
})
