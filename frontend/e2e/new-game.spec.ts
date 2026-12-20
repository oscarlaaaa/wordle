import { test, expect } from '@playwright/test'

import { row } from './fixtures/helpers'

test('starts a new game of the chosen length', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('combobox').selectOption('6')
  await page.getByRole('button', { name: 'New game' }).click()

  await expect(page.locator('.row:has(.tile)')).toHaveCount(7) // 6 letters, 7 guesses
  await expect(row(page, 0)).toHaveCount(6)
  await expect(page).toHaveURL(/\?game=\w+/)
})
