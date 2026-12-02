import { expect, test } from '@playwright/test'

test('sends a message and displays the reply from the offline API', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('textbox', { name: 'Message' }).fill('Hello from the browser')
  await page.getByRole('button', { name: 'Send' }).click()

  await expect(page.getByText('Hello from the browser', { exact: true })).toBeVisible()
  await expect(page.getByText('(fake model) You said: Hello from the browser', { exact: true })).toBeVisible()
})

test('shows the request ID after a 503 and accepts the next message', async ({ page }) => {
  await page.route('**/api/chat', route => route.fulfill({
    status: 503,
    headers: { 'x-request-id': 'chat-outage-01' },
    json: { detail: 'Model temporarily unavailable' },
  }), { times: 1 })

  await page.goto('/')
  const message = page.getByRole('textbox', { name: 'Message' })
  const send = page.getByRole('button', { name: 'Send' })
  await message.fill('First attempt')
  await send.click()
  await expect(page.getByRole('alert')).toHaveText(
    'Model temporarily unavailable (status 503, request chat-outage-01)',
  )

  await message.fill('Try again')
  await send.click()
  await expect(page.getByText('(fake model) You said: Try again', { exact: true })).toBeVisible()
  await expect(page.getByRole('alert')).toHaveCount(0)
})
