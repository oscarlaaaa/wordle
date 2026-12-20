import { test, expect } from '@playwright/test'

test('shows an error for an unknown game', async ({ page }) => {
  await page.goto('/?game=does-not-exist')

  await expect(page.getByText('Game not found')).toBeVisible()
  await expect(page).not.toHaveURL(/game=/)
})
