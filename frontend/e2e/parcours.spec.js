// Parcours principal, dans un vrai navigateur et contre la vraie API : deux musiciens
// s'inscrivent, l'un crée un groupe et invite l'autre, qui accepte ; une date est fixée,
// l'invité répond « Je viens » et l'admin le voit sans recharger (temps réel).
import { expect, test } from '@playwright/test'

const suffixe = Date.now()
// Pas de domaine d'exemple (example.com…) : le serveur refuse d'y envoyer le code.
const ADMIN = { nom: 'Alice E2E', email: `alice.${suffixe}@e2e.sonicband.fr` }
const INVITE = { nom: 'Bruno E2E', email: `bruno.${suffixe}@e2e.sonicband.fr` }
// API de Mailpit (docker-compose.e2e.yml), qui reçoit les e-mails du backend.
const MAILPIT = 'http://127.0.0.1:8025'
const MOT_DE_PASSE = 'motdepasse-e2e-solide'
const GROUPE = `Les Testeurs ${suffixe}`
const LIEU = 'Salle des tests'

// Code à 6 chiffres du dernier e-mail reçu par cette adresse.
async function codeRecu(email) {
  let code = null
  await expect
    .poll(
      async () => {
        const recherche = await fetch(
          `${MAILPIT}/api/v1/search?query=${encodeURIComponent(`to:${email}`)}`,
        )
        const [dernier] = (await recherche.json()).messages ?? []
        if (!dernier) return null
        const message = await (await fetch(`${MAILPIT}/api/v1/message/${dernier.ID}`)).json()
        code = message.Text.match(/\b\d{6}\b/)?.[0] ?? null
        return code
      },
      { timeout: 15_000 },
    )
    .not.toBeNull()
  return code
}

async function inscrire(page, { nom, email }) {
  await page.goto('/register')
  await page.getByLabel('Nom affiché', { exact: true }).fill(nom)
  await page.getByLabel('Adresse e-mail', { exact: true }).fill(email)
  await page.getByLabel('Mot de passe', { exact: true }).fill(MOT_DE_PASSE)
  await page.getByRole('button', { name: 'Créer mon compte' }).click()
  // Le compte n'existe qu'une fois l'adresse prouvée par le code reçu.
  await page.getByLabel('Code reçu par e-mail', { exact: true }).fill(await codeRecu(email))
  await page.getByRole('button', { name: 'Valider' }).click()
  await expect(page).toHaveURL(/\/home$/)
  await expect(page.getByRole('heading', { name: `Salut ${nom}` })).toBeVisible()
}

// Dans un mois, pour rester dans le futur quel que soit le jour du test.
function dansUnMois() {
  const d = new Date()
  d.setDate(d.getDate() + 30)
  return d.toISOString().slice(0, 10)
}

test('inscription, groupe, invitation, date et réponse', async ({ browser }) => {
  // Deux contextes : deux sessions indépendantes, comme deux navigateurs.
  const admin = await (await browser.newContext()).newPage()
  const invite = await (await browser.newContext()).newPage()

  await inscrire(admin, ADMIN)
  await inscrire(invite, INVITE)

  // L'admin crée le groupe et invite Bruno.
  await admin.locator('.create-card').click()
  await admin.getByLabel('Nom du groupe').fill(GROUPE)
  await admin.getByRole('button', { name: 'Créer le groupe' }).click()
  await expect(admin.getByRole('heading', { name: 'Gère les musiciens' })).toBeVisible()
  await admin.getByLabel('Inviter un musicien').fill(INVITE.email)
  await admin.getByRole('button', { name: 'Inviter', exact: true }).click()
  await expect(admin.getByText(`Invitation envoyée à ${INVITE.email}.`)).toBeVisible()
  await admin.getByRole('link', { name: 'Terminer' }).click()

  // Bruno accepte depuis sa boîte de réception.
  await invite.reload()
  await invite.getByRole('button', { name: 'Boîte de réception' }).click()
  await expect(invite.getByText(`Invité par ${ADMIN.nom}`)).toBeVisible()
  await invite.getByRole('button', { name: 'Accepter' }).click()
  await expect(invite.getByRole('heading', { name: GROUPE })).toBeVisible()

  // L'admin fixe un concert.
  const jour = dansUnMois()
  await admin.getByRole('button', { name: '+ Fixer une date' }).click()
  const formulaire = admin.getByRole('form', { name: 'Fixer une date' })
  await formulaire.getByRole('button', { name: 'Concert' }).click()
  await formulaire.getByLabel('Jour de début').fill(jour)
  await formulaire.getByLabel('Jour de fin').fill(jour)
  await formulaire.getByLabel('Emplacement').fill(LIEU)
  await formulaire.getByRole('button', { name: "Créer l'événement" }).click()
  const carteAdmin = admin.locator('.event-card', { hasText: LIEU })
  await expect(carteAdmin).toBeVisible()
  await expect(carteAdmin.getByLabel(/^0 sur 2 Présents/)).toBeVisible()

  // Bruno voit la date (temps réel) et répond « Je viens ».
  const carteInvite = invite.locator('.event-card', { hasText: LIEU })
  await expect(carteInvite).toBeVisible({ timeout: 10_000 })
  const jeViens = carteInvite.getByRole('button', { name: 'Je viens' })
  await jeViens.click()
  await expect(jeViens).toHaveAttribute('aria-pressed', 'true')

  // L'admin voit la réponse sans recharger la page.
  await expect(carteAdmin.getByLabel(`1 sur 2 Présents : ${INVITE.nom}`)).toBeVisible({
    timeout: 10_000,
  })

  // Sur l'accueil de Bruno, la date est dans ses prochaines dates, déjà répondue.
  await invite.goto('/home')
  const prochaines = invite.getByRole('article').filter({ hasText: 'Prochaines dates' })
  await expect(prochaines).toContainText(GROUPE)
  await expect(prochaines).toContainText('Je viens')
})
