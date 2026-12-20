import { test, expect } from '@playwright/test'

import { guess, openGame, row, key } from './fixtures/helpers'

test('shows feedback and grays out letters not in the word, then wins', async ({ page }) => {
  await openGame(page, 'e2e-win')

  await guess(page, 'plant')
  await expect(row(page, 0)).toHaveClass([/incorrect/, /incorrect/, /\bcorrect/, /\bcorrect/, /incorrect/])
  for (const letter of ['p', 'l', 't']) await expect(key(page, letter)).toHaveClass(/absent/)
  await expect(key(page, 'a')).not.toHaveClass(/absent/)

  await guess(page, 'CRANE')
  await expect(page.getByText('You won!')).toBeVisible()
  await expect(page.locator('.keyboard')).toHaveCount(0)
})
