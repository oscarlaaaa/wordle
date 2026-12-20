import { test, expect } from '@playwright/test'

import { guess, openGame, row } from './fixtures/helpers'

test('keeps the game after a refresh', async ({ page }) => {
  await openGame(page, 'e2e-refresh')
  await guess(page, 'speed')
  await expect(row(page, 0).first()).toHaveClass(/incorrect/)

  await page.reload()

  await expect(row(page, 0)).toHaveText(['s', 'p', 'e', 'e', 'd'], { ignoreCase: true })
  await expect(row(page, 1)).toHaveText(['', '', '', '', ''])
})
