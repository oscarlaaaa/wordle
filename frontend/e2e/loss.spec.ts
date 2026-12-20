import { test, expect } from '@playwright/test'

import { guess, openGame, scoredTiles } from './fixtures/helpers'

test('loses after the last guess and shows the answer', async ({ page }) => {
  await openGame(page, 'e2e-lose')

  for (let i = 0; i < 6; i++) {
    await guess(page, 'plant')
    await expect(scoredTiles(page)).toHaveCount(5 * (i + 1))
  }

  await expect(page.getByText('You lost! The word was CRANE.')).toBeVisible()
})
