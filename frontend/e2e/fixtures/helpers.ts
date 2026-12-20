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

// The grid's rows (the keyboard's rows have no tiles), and the tiles of row n
export const rows = (page: Page) => page.locator('.row:has(.tile)')
export const row = (page: Page, n: number) => rows(page).nth(n).locator('.tile')

// Tiles of guesses the server has scored, so their count shows how many guesses were accepted
export const scoredTiles = (page: Page) => page.locator('.tile.incorrect, .tile.misplaced, .tile.correct')
export const key = (page: Page, letter: string) => page.locator('.keyboard button', { hasText: new RegExp(`^${letter}$`) })
