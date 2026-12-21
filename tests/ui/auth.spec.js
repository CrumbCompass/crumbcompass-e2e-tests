/**
 * Login and sign-up in the browser (STATUS I-3).
 *
 * Runs against the web dev server (:5173) and a backend whose auth is a real
 * Supabase Auth: in CI that is a throwaway local Supabase started with the
 * Supabase CLI (see .github/workflows/e2e.yml), never the live project.
 *
 * Expects two accounts to exist (CI creates them through the API before the
 * run): a normal user and an admin (TEST_USER_* / TEST_ADMIN_* env vars,
 * defaults below match tests/conftest.py).
 */

import { test, expect } from '@playwright/test';

// Test passwords are never stored in this public repo: set them in the environment.
const requiredEnv = (name) => {
  const value = process.env[name];
  if (!value) throw new Error(`${name} is not set (see .env.example)`);
  return value;
};
const randomPassword = () => `Aa1!${crypto.randomUUID()}`;

const user = {
  email: process.env.TEST_USER_EMAIL || 'e2e-user@example.com',
  password: requiredEnv('TEST_USER_PASSWORD'),
};
const admin = {
  email: process.env.TEST_ADMIN_EMAIL || 'e2e-admin@example.com',
  password: requiredEnv('TEST_ADMIN_PASSWORD'),
};

const nav = (page) => page.getByRole('navigation', { name: 'Main navigation' });

async function logIn(page, { email, password }) {
  await page.goto('/login');
  await page.getByLabel('Email:').fill(email);
  await page.getByLabel('Password:').fill(password);
  await page.getByRole('button', { name: 'Log In' }).click();
}

async function fillSignUp(page, { username, email, password, confirm = password }) {
  await page.goto('/signup');
  await page.getByLabel('Username:').fill(username);
  await page.getByLabel('Email:').fill(email);
  await page.getByLabel('Password:', { exact: true }).fill(password);
  await page.getByLabel('Confirm Password:').fill(confirm);
}

test.describe('sign up', () => {
  test('a new account is logged in straight away', async ({ page }) => {
    const id = crypto.randomUUID().slice(0, 8);
    await fillSignUp(page, {
      username: `e2e${id}`,
      email: `e2e-${id}@example.com`,
      password: randomPassword(),
    });
    await page.getByRole('button', { name: /sign up|create/i }).click();

    await expect(page).toHaveURL(/\/$/);
    await expect(nav(page).getByRole('link', { name: 'View Profile' })).toBeVisible();
  });

  test('passwords that differ are refused before anything is sent', async ({ page }) => {
    await fillSignUp(page, {
      username: 'mismatch',
      email: 'mismatch@example.com',
      password: randomPassword(),
      confirm: randomPassword(),
    });
    await page.getByRole('button', { name: /sign up|create/i }).click();

    await expect(page.getByText("Passwords don't match")).toBeVisible();
    await expect(page).toHaveURL(/\/signup$/);
  });

  test('an email that already has an account is refused', async ({ page }) => {
    await fillSignUp(page, {
      username: `dup${Date.now()}`,
      email: user.email,
      password: randomPassword(),
    });
    await page.getByRole('button', { name: /sign up|create/i }).click();

    await expect(page.getByText('Email already registered')).toBeVisible();
    await expect(page).toHaveURL(/\/signup$/);
  });
});

test.describe('log in', () => {
  test('a user lands on the homepage, logged in', async ({ page }) => {
    await logIn(page, user);

    await expect(page).toHaveURL(/\/$/);
    await expect(nav(page).getByRole('link', { name: 'View Profile' })).toBeVisible();
    await expect(nav(page).getByRole('link', { name: 'Log in' })).toHaveCount(0);
  });

  test('an admin lands on the admin dashboard', async ({ page }) => {
    await logIn(page, admin);

    await expect(page).toHaveURL(/\/admin-dashboard/);
    await expect(nav(page).getByRole('link', { name: 'Admin Dashboard' })).toBeVisible();
  });

  test('a wrong password shows an error and stays on the login page', async ({ page }) => {
    await logIn(page, { email: user.email, password: 'WrongPassword123!' });

    await expect(page.getByRole('alert')).toBeVisible();
    await expect(page).toHaveURL(/\/login$/);
  });

  test('an unknown email shows an error', async ({ page }) => {
    await logIn(page, { email: `nobody-${Date.now()}@example.com`, password: 'Password123!' });

    await expect(page.getByRole('alert')).toBeVisible();
    await expect(page).toHaveURL(/\/login$/);
  });

  test('the session survives a page reload', async ({ page }) => {
    await logIn(page, user);
    await expect(nav(page).getByRole('link', { name: 'View Profile' })).toBeVisible();

    await page.reload();

    await expect(nav(page).getByRole('link', { name: 'View Profile' })).toBeVisible();
  });
});

test.describe('profile and log out', () => {
  test('the profile page sends a visitor who is not logged in to login', async ({ page }) => {
    await page.goto('/profile');

    await expect(page).toHaveURL(/\/login$/);
  });

  test('a logged-in user sees their profile and can log out', async ({ page }) => {
    await logIn(page, user);
    await nav(page).getByRole('link', { name: 'View Profile' }).click();

    await expect(page).toHaveURL(/\/profile$/);
    await expect(page.getByRole('main').getByText(user.email).first()).toBeVisible();

    await page.getByRole('button', { name: 'Log Out' }).click();

    await expect(nav(page).getByRole('link', { name: 'Log in' })).toBeVisible();
  });
});
