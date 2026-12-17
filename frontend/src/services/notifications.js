// Rappels de la boîte de réception (voir backend/notifications.py).
import { apiFetch } from '@/services/api'

export const notificationsApi = {
  lister: (token) => apiFetch('/api/notifications', { token }),
  marquerLues: (token) => apiFetch('/api/notifications/lues', { method: 'POST', token }),
}
