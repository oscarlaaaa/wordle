import { test, expect } from '@playwright/test'

import { guess, openGame } from './fixtures/helpers'

test('rejects a made-up word without using a turn', async ({ page }) => {
  await openGame(page, 'e2e-invalid')

  await guess(page, 'zzzzz')

  await expect(page.getByText('Not a valid word')).toBeVisible()
  await expect(page.locator('.tile.incorrect, .tile.misplaced, .tile.correct')).toHaveCount(0)
})
