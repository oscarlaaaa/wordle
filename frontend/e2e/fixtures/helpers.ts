import { expect, type Page } from '@playwright/test'

// Shared helpers for the end-to-end tests. The seeded games (see seed_db.py) all have the answer CRANE.

export async function guess(page: Page, word: string) {
  await page.keyboard.type(word)
  await page.keyboard.press('Enter')
}

// Open a seeded game and wait for its grid, so typing isn't lost while it loads
export async function openGame(page: Page, id: string) {
  await page.goto(`/?game=${id}`)
  await expect(page.locator('.tile').first()).toBeVisible()
}

export const row = (page: Page, n: number) => page.locator('.row:has(.tile)').nth(n).locator('.tile')
export const key = (page: Page, letter: string) => page.locator('.keyboard button', { hasText: new RegExp(`^${letter}$`) })
