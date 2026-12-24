import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

const csv = (rows: [string, string, number][]) => 'gender,decision\n' + rows.map(([g, d, n]) => `${g},${d}\n`.repeat(n)).join('')
const upload = (page: Page, name: string, text: string) => page.locator('input[type=file]').setInputFiles({ name, mimeType: 'text/csv', buffer: Buffer.from(text) })
const serious = async (page: Page) => {
  await page.waitForTimeout(600)
  const found = (await new AxeBuilder({ page }).analyze()).violations.filter(v => v.impact === 'serious' || v.impact === 'critical')
  expect(found.map(v => `${v.id}: ${v.nodes[0].target}`)).toEqual([])
}
const noSideScroll = async (page: Page) => expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0)
const press = async (page: Page, name: RegExp) => { await page.getByRole('button', { name }).first().focus(); await page.keyboard.press('Enter') }

for (const [width, theme, lang] of [[1440, 'dark', 'en'], [1440, 'light', 'ur'], [360, 'dark', 'ur'], [360, 'light', 'en']] as const) {
  test(`sample by keyboard at ${width}px, ${theme}, ${lang}`, async ({ page }) => {
    await page.addInitScript(([th, l]) => { localStorage.setItem('theme', th); localStorage.setItem('lang', l) }, [theme, lang])
    await page.setViewportSize({ width, height: 800 })
    const errors: string[] = []
    page.on('pageerror', e => errors.push(e.message))
    page.on('console', m => m.type() === 'error' && errors.push(m.text()))
    await page.goto('/')
    await serious(page); await noSideScroll(page)
    await press(page, /600/)
    await press(page, /^(Yes, investigate|ہاں، جانچ کریں)$/)
    await expect(page).toHaveURL(/\/check\//)
    await expect(page.locator('.verdict.unfair')).toBeVisible()
    await expect(page.locator('.row')).toHaveCount(4)
    await serious(page); await noSideScroll(page)
    await page.getByRole('radio').nth(1).press('Enter')
    await expect(page.locator('.chg').first()).toBeVisible()
    await page.locator('.list button').first().press('Enter')
    await expect(page.locator('.person .twin')).toBeVisible()
    await serious(page); await noSideScroll(page)
    await page.screenshot({ path: `e2e-shots/${width}-${theme}-${lang}.png`, fullPage: true })
    await page.keyboard.press('Escape')
    await page.keyboard.press('Control+k')
    await expect(page.locator('dialog.pal')).toBeVisible()
    await page.keyboard.press('Escape')
    await press(page, /^(Record decision|فیصلہ درج کریں)$/)
    const drawer = page.locator('dialog.draw')
    await drawer.locator('input:not([type=radio])').nth(0).fill('Test reviewer')
    await drawer.locator('input:not([type=radio])').nth(1).fill('Keyboard test on synthetic data')
    await drawer.locator('button.pri').press('Enter')
    await expect(drawer.locator('.saved')).toBeVisible()
    await serious(page)
    await page.reload()
    await expect(page.locator('.verdict.unfair')).toBeVisible()
    expect(errors).toEqual([])
  })
}

test('a wrong file type and an unusable file are explained', async ({ page }) => {
  await page.goto('/')
  await upload(page, 'loans.xlsx', 'x')
  await expect(page.getByRole('alert')).toContainText('not a CSV')
  await upload(page, 'a.csv', 'a,b\n1,2\n2,3\n3,4\n')
  await expect(page.getByRole('alert')).toContainText('No usable group column')
  await serious(page)
})

for (const [label, rows, verdict] of [
  ['no gap', [['female', 'Approved', 4000], ['female', 'Rejected', 4000], ['male', 'Approved', 4000], ['male', 'Rejected', 4000]], '.verdict.nogap'],
  ['a group too small', [['female', 'Approved', 3], ['female', 'Rejected', 9], ['male', 'Approved', 60], ['male', 'Rejected', 40]], '.verdict.unsure'],
] as const) {
  test(`your own file: ${label}`, async ({ page }) => {
    await page.goto('/')
    await upload(page, 'mine.csv', csv(rows as unknown as [string, string, number][]))
    await page.getByRole('button', { name: 'Yes, investigate' }).click()
    await expect(page.locator(verdict)).toBeVisible()
    await expect(page.getByText('no model to change or flip')).toBeVisible()
    await expect(page.getByRole('radio', { name: /Flip/ })).toHaveCount(0)
    if (label === 'a group too small') await expect(page.locator('.verdict')).toContainText('fewer than 30')
    await serious(page)
  })
}

test('a model that cannot be reached is explained', async ({ page }) => {
  await page.goto('/')
  await upload(page, 'mine.csv', csv([['female', 'Approved', 40], ['female', 'Rejected', 40], ['male', 'Approved', 40], ['male', 'Rejected', 40]]))
  await page.getByLabel('Your model').selectOption('url')
  await page.getByLabel('URL').fill('http://localhost:1/score')
  await page.getByRole('button', { name: 'Yes, investigate' }).click()
  await expect(page.getByRole('alert')).toContainText('did not connect')
})

test('steps replay, pause and continue without moving the finding off screen', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/')
  await page.getByRole('button', { name: /600/ }).click()
  await page.getByRole('button', { name: 'Yes, investigate' }).click()
  await expect(page.locator('.verdict')).toBeVisible()
  const now = page.locator('.agent li.now b')
  await page.getByRole('button', { name: 'Replay' }).click()
  await expect(now).toHaveText('Compare approvals')
  await expect(now).toHaveText('Flip and rescore')
  await page.getByRole('button', { name: 'Pause' }).click()
  await page.getByRole('button', { name: 'Continue' }).click()
  await expect(now).toHaveText('Compare similar people')
})

for (const lang of ['en', 'ur'] as const) {
  test(`the setup question fits a phone and passes the checks, ${lang}`, async ({ page }) => {
    await page.addInitScript(l => localStorage.setItem('lang', l), lang)
    await page.setViewportSize({ width: 360, height: 800 })
    await page.goto('/')
    await upload(page, 'mine.csv', 'gender,income,repaid,decision\n' + 'female,100,yes,Approved\nfemale,200,,Rejected\nmale,300,no,Approved\nmale,400,,Rejected\n'.repeat(20))
    await expect(page.locator('form.ask')).toBeVisible()
    await serious(page); await noSideScroll(page)
    await page.screenshot({ path: `e2e-shots/setup-360-${lang}.png`, fullPage: true })
  })
}
