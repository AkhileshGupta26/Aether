import { test, expect } from './fixtures';

test.describe('Aether workspace - full build flow', () => {
  test('auth gate redirects unauthenticated users', async ({ page }) => {
    await page.goto('/dashboard');
    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByTestId('sign-in-google-button')).toBeVisible();
    await expect(page.getByTestId('sign-in-github-button')).toBeVisible();
  });

  test('dashboard renders and creates a project', async ({ authedPage: page }) => {
    await page.goto('/dashboard');
    await expect(page.getByTestId('new-project-button')).toBeVisible();

    await page.getByTestId('new-project-button').click();
    await page.getByTestId('new-project-name-input').fill('E2E Hello');
    await page.getByTestId('new-project-description-input').fill('Playwright test');
    await page.getByTestId('new-project-submit').click();

    await expect(page).toHaveURL(/\/project\/[0-9a-f-]{36}$/);
    await expect(page.getByTestId('intent-bar-textarea')).toBeVisible();
    await expect(page.getByTestId('status-badge')).toContainText(/idle/i);
  });

  test('Cmd/Ctrl+Enter submits build', async ({ authedPage: page }) => {
    await page.goto('/dashboard');
    await page.getByTestId('new-project-button').click();
    await page.getByTestId('new-project-name-input').fill('KB Test');
    await page.getByTestId('new-project-submit').click();

    await page.getByTestId('intent-bar-textarea').fill('a blank page');
    const mod = process.platform === 'darwin' ? 'Meta' : 'Control';
    await page.getByTestId('intent-bar-textarea').press(`${mod}+Enter`);

    await expect(page.getByTestId('build-with-aether-button')).toBeDisabled();
    await expect(page.getByTestId('status-badge')).toContainText(/building/i, {
      timeout: 5_000,
    });
  });

  test('Cmd/Ctrl+B toggles agent log drawer', async ({ authedPage: page }) => {
    await page.goto('/dashboard');
    await page.getByTestId('new-project-button').click();
    await page.getByTestId('new-project-name-input').fill('Drawer Test');
    await page.getByTestId('new-project-submit').click();

    const drawer = page.getByTestId('agent-log-stream');
    await expect(drawer).toBeVisible();
    const collapsed = await drawer.evaluate((el) => el.getBoundingClientRect().height);

    const mod = process.platform === 'darwin' ? 'Meta' : 'Control';
    await page.keyboard.press(`${mod}+b`);

    await expect
      .poll(async () => drawer.evaluate((el) => el.getBoundingClientRect().height), {
        timeout: 2_000,
      })
      .toBeGreaterThan(collapsed + 100);
  });

  test.describe('end-to-end build (expensive)', () => {
    test.skip(() => !process.env.E2E_FULL, 'set E2E_FULL=1 to run real build');

    test('prompt -> agents stream -> preview renders', async ({ authedPage: page }) => {
      test.setTimeout(6 * 60_000);

      await page.goto('/dashboard');
      await page.getByTestId('new-project-button').click();
      await page.getByTestId('new-project-name-input').fill('E2E Build');
      await page.getByTestId('new-project-submit').click();

      await page
        .getByTestId('intent-bar-textarea')
        .fill(
          'a single page that shows "Hello Aether" in a large heading and has a button that toggles the heading color between emerald and indigo',
        );
      await page.getByTestId('build-with-aether-button').click();

      await expect(page.getByTestId('status-badge')).toContainText(/building/i, {
        timeout: 10_000,
      });

      await expect(page.getByTestId('agent-log-stream')).toContainText(/architect/i, {
        timeout: 30_000,
      });

      const fileCount = await page
        .getByTestId('file-tree')
        .locator('[data-testid^="file-tree-item-"]')
        .count();
      expect(fileCount).toBeGreaterThanOrEqual(5);

      await expect(page.getByTestId('status-badge')).toContainText(/success/i, {
        timeout: 5 * 60_000,
      });

      const iframe = page.getByTestId('preview-pane').locator('iframe');
      await expect(iframe).toHaveAttribute('src', /^https?:\/\/.+/);
      await expect(iframe).toHaveAttribute(
        'sandbox',
        /allow-scripts.*allow-same-origin.*allow-forms|allow-same-origin.*allow-scripts.*allow-forms/,
      );
    });
  });
});
