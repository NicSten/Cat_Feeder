import { test, expect } from '@playwright/test';
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
const owner = 'browser-test-owner-token-not-for-production';

test('login, actual simulator protocol, feed outcome, and responsive layout', async ({ page, request }, info) => {
  const errors = []; page.on('pageerror', error => errors.push(error.message));
  const dir = mkdtempSync(join(tmpdir(), 'feeder-sim-'));
  writeFileSync(join(dir, 'token'), owner, { mode: 0o600 });
  const name = `Kitchen ${info.project.name} ${Date.now()}`;
  const child = spawn(process.execPath, ['tools/simulator.js', '--server', 'http://127.0.0.1:3001', '--owner-token-file', join(dir, 'token'), '--journal', join(dir, 'journal.json'), '--name', name, '--once'], { stdio: 'ignore' });
  try {
    await expect.poll(async () => {
      const r = await request.get('/api/devices', { headers: { Authorization: `Bearer ${owner}` } });
      return (await r.json()).devices.some(d => d.name === name && d.online);
    }).toBe(true);
    await page.goto('/'); await expect(page.getByLabel('Owner access token')).toBeVisible();
    await page.getByLabel('Owner access token').fill(owner); await page.getByRole('button', { name: 'Connect', exact: true }).click();
    await page.getByRole('button', { name, exact: true }).click();
    await expect(page.locator('#device-name')).toHaveText(name);
    await expect(page.locator('#simulation')).toBeVisible();
    await expect(page.locator('#feed-button')).toBeEnabled();
    await page.locator('#settings-panel summary').click();
    await expect(page.locator('#settings-sync')).toHaveText('Device settings received');
    await page.getByLabel('Meal time', { exact: true }).first().fill('08:30');
    await page.getByLabel('Portions per meal', { exact: true }).first().fill('3');
    await page.getByLabel('Who may use the bowl?').selectOption('allow_list');
    await page.getByRole('button', { name: 'Add cat manually', exact: true }).click();
    await page.getByLabel('Cat name', { exact: true }).fill('Miso');
    await page.getByLabel('Microchip number', { exact: true }).fill('985141000123456');
    // A normal status poll must preserve an unsaved draft.
    await page.waitForTimeout(3200);
    await expect(page.getByLabel('Meal time', { exact: true }).first()).toHaveValue('08:30');
    await page.getByRole('button', { name: 'Save settings', exact: true }).click();
    await expect(page.locator('#settings-sync')).toHaveText('Applied on device', { timeout: 15_000 });
    await expect(page.getByLabel('Cat name', { exact: true })).toHaveValue('Miso');
    await page.getByRole('button', { name: 'Scan cat', exact: true }).click();
    await expect(page.getByLabel('Name this cat', { exact: true })).toBeVisible({ timeout: 10_000 });
    await page.getByLabel('Name this cat', { exact: true }).fill('Pepper');
    await page.getByRole('button', { name: 'Save cat', exact: true }).click();
    await expect(page.locator('#settings-sync')).toHaveText('Applied on device', { timeout: 15_000 });
    await expect(page.getByLabel('Cat name', { exact: true }).last()).toHaveValue('Pepper');
    await page.locator('#settings-panel summary').click();
    await page.getByLabel('Portions', { exact: true }).fill('2');
    await page.locator('#feed-button').click();
    await expect(page.locator('#command-state')).toHaveText('Completed', { timeout: 15_000 });
    await expect(page.locator('#command-detail')).toContainText('not measured');
    await expect(page.locator('#history')).toContainText('Simulated motor cycle only');
    await expect(page.getByRole('button', { name: 'Enable notifications' })).toBeDisabled();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    await page.screenshot({ path: `test-results/${info.project.name}.png`, fullPage: true });
    expect(errors).toEqual([]);
    await page.getByRole('button', { name: 'Sign out' }).click();
    await expect(page.getByLabel('Owner access token')).toBeVisible();
  } finally {
    child.kill('SIGTERM');
    await new Promise(resolve => child.exitCode !== null ? resolve() : child.once('exit', resolve));
    rmSync(dir, { recursive: true, force: true });
  }
});

test('offline devices cannot feed and device names are rendered as text', async ({ page, request }) => {
  const name = `<img src=x onerror=alert(1)> ${Date.now()}`;
  await request.post('/api/devices', { headers: { Authorization: `Bearer ${owner}` }, data: { name, simulated: false } });
  await page.goto('/'); await page.getByLabel('Owner access token').fill(owner); await page.getByRole('button', { name: 'Connect', exact: true }).click();
  await page.getByRole('button', { name, exact: true }).click();
  await expect(page.locator('#online')).toHaveText('Offline');
  await expect(page.locator('#feed-button')).toBeDisabled();
  expect(await page.locator('#device-name img').count()).toBe(0);
});
