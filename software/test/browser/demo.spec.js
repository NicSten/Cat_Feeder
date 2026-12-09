import { test, expect } from '@playwright/test';

test('self-contained demo supports feeding, settings and offline/fault scenarios without API access', async ({ page }, info) => {
  const errors = [], requests = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', req => { if (req.url().startsWith('http')) requests.push(req.url()); });
  await page.goto('/demo');
  await expect(page.getByText('INTERACTIVE DEMO', { exact: true })).toBeVisible();
  await expect(page.locator('#device-name')).toHaveText('Kitchen feeder');
  await expect(page.locator('#login')).toBeHidden();
  await page.locator('#feed-button').click();
  await expect(page.locator('#command-state')).toHaveText('Completed', { timeout: 15_000 });
  await expect(page.locator('#history')).toContainText('No food was dispensed.');
  await page.locator('#settings-panel summary').click();
  await page.getByLabel('Meal time', { exact: true }).first().fill('08:15');
  await page.getByRole('button', { name: 'Save settings', exact: true }).click();
  await expect(page.locator('#settings-sync')).toHaveText('Applied on device', { timeout: 15_000 });
  await expect(page.locator('#message')).toHaveText('');
  await expect(page.getByLabel('Meal time', { exact: true }).first()).toHaveValue('08:15');
  await page.locator('#settings-panel summary').click();
  await page.screenshot({ path: `test-results/demo-${info.project.name}.png`, fullPage: true });
  await page.getByLabel('Try a scenario').selectOption('offline');
  await expect(page.locator('#online')).toHaveText('Offline');
  await expect(page.locator('#feed-button')).toBeDisabled();
  await page.getByLabel('Try a scenario').selectOption('fault');
  await expect(page.locator('#fault')).toContainText('Simulated rotor fault');
  await expect(page.locator('#feed-button')).toBeDisabled();
  await page.getByLabel('Try a scenario').selectOption('online');
  await expect(page.locator('#feed-button')).toBeEnabled();
  await expect(page.locator('#push')).toBeDisabled();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect(requests.every(url => new URL(url).pathname === '/demo')).toBe(true);
  expect(errors).toEqual([]);
});

test('loaded standalone demo keeps working after the network is disconnected', async ({ page, context }) => {
  const errors = []; page.on('pageerror', error => errors.push(error.message));
  await page.goto('/demo');
  await expect(page.locator('#device-name')).toHaveText('Kitchen feeder');
  await context.setOffline(true);
  await page.locator('#feed-button').click();
  await expect(page.locator('#command-state')).toHaveText('Completed', { timeout: 15_000 });
  await context.setOffline(false);
  await page.getByRole('button', { name: 'Reset demo', exact: true }).click();
  await expect(page.locator('#command-state')).toHaveText('Nothing pending');
  expect(errors).toEqual([]);
});
