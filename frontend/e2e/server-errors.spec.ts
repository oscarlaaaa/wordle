import { test, expect, type Page, type Route } from '@playwright/test'

// Answers the New game request with `reply` instead of sending it to the backend
async function newGameWith(page: Page, reply: (route: Route) => Promise<void>) {
  await page.route('**/api/v1/games', reply)
  await page.goto('/')
  await page.getByRole('button', { name: 'New game' }).click()
}

test('shows a readable message for an error that is not JSON', async ({ page }) => {
  await newGameWith(page, (route) => route.fulfill({ status: 502, contentType: 'text/html', body: '<h1>Bad Gateway</h1>' }))

  await expect(page.getByText('Something went wrong (error 502). Try again shortly.')).toBeVisible()
})

test('shows a readable message for a request validation error', async ({ page }) => {
  await newGameWith(page, (route) =>
    route.fulfill({ status: 422, json: { detail: [{ loc: ['body', 'length'], msg: 'Input should be less than or equal to 8' }] } }),
  )

  await expect(page.getByText('The request was not valid.')).toBeVisible()
})

test('says when the server cannot be reached', async ({ page }) => {
  await newGameWith(page, (route) => route.abort('connectionrefused'))

  await expect(page.getByText("Can't reach the server. Check your connection and try again.")).toBeVisible()
})
