import { test, expect } from '@playwright/test'

import { guess, openGame, scoredTiles } from './fixtures/helpers'

test('rejects a made-up word without using a turn', async ({ page }) => {
  await openGame(page, 'e2e-invalid')

  await guess(page, 'zzzzz')

  await expect(page.getByText('Not a valid word')).toBeVisible()
  await expect(scoredTiles(page)).toHaveCount(0)
})
