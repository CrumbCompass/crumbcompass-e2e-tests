/**
 * Authentication UI End-to-End Tests
 *
 * Tests the complete authentication user flows from the browser perspective:
 * - User registration
 * - Login
 * - Logout
 * - Protected routes
 */

import { test, expect } from '@playwright/test';

// Test configuration
const FRONTEND_URL = process.env.FRONTEND_URL || 'http://localhost:5173';

test.describe('Authentication Flows', () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to homepage before each test
    await page.goto(FRONTEND_URL);
  });

  // ============================================
  // User Registration Flow
  // ============================================

  test('user can register new account', async ({ page }) => {
    // Generate unique email for this test
    const timestamp = Date.now();
    const testEmail = `test-${timestamp}@crumbcompass.com`;
    const testPassword = 'REDACTED-test-password';
    const testUsername = `testuser${timestamp}`;

    // Click on "Sign Up" or "Register" button/link
    await page.click('text=/Sign Up|Register/i');

    // Wait for registration form to appear
    await expect(page).toHaveURL(/\/(register|signup)/i);

    // Fill in registration form
    await page.fill('input[type="email"], input[name="email"]', testEmail);
    await page.fill('input[type="password"], input[name="password"]', testPassword);
    await page.fill('input[name="username"]', testUsername);

    // Submit form
    await page.click('button[type="submit"]');

    // Wait for successful registration (redirect or success message)
    await page.waitForTimeout(2000);

    // Should redirect to dashboard or home page
    await expect(page).not.toHaveURL(/\/(register|signup)/i);

    // Should show user is logged in (check for profile/logout button)
    const isLoggedIn = await page.isVisible('text=/Logout|Profile|Account/i');
    expect(isLoggedIn).toBeTruthy();
  });

  test('registration shows error for duplicate email', async ({ page }) => {
    // Try to register with existing email (test@crumbcompass.com)
    await page.click('text=/Sign Up|Register/i');

    await page.fill('input[type="email"]', 'test@crumbcompass.com');
    await page.fill('input[type="password"]', 'REDACTED-test-password');
    await page.fill('input[name="username"]', 'duplicateuser');

    await page.click('button[type="submit"]');

    // Should show error message
    await expect(page.locator('text=/already exists|duplicate|taken/i')).toBeVisible();
  });

  test('registration validates password strength', async ({ page }) => {
    await page.click('text=/Sign Up|Register/i');

    await page.fill('input[type="email"]', 'newuser@example.com');
    await page.fill('input[type="password"]', 'weak'); // Too short
    await page.fill('input[name="username"]', 'newuser');

    // Should show validation error (might be client-side or after submit)
    const errorVisible = await page.isVisible('text=/password.*strong|too short|at least/i');

    // Either validation prevents submit or error appears after
    expect(errorVisible || await page.isVisible('button[type="submit"][disabled]')).toBeTruthy();
  });

  // ============================================
  // Login Flow
  // ============================================

  test('user can login with valid credentials', async ({ page }) => {
    // Click login button
    await page.click('text=/Log In|Login|Sign In/i');

    // Wait for login form
    await expect(page).toHaveURL(/\/(login|signin)/i);

    // Fill credentials (using existing test user)
    await page.fill('input[type="email"]', 'e2e-user@example.com');
    await page.fill('input[type="password"]', 'REDACTED-test-password');

    // Submit
    await page.click('button[type="submit"]');

    // Wait for redirect
    await page.waitForTimeout(2000);

    // Should be logged in
    await expect(page).not.toHaveURL(/\/(login|signin)/i);

    // Check for logged-in indicators
    const profileVisible = await page.isVisible('text=/Profile|Account|Logout/i');
    expect(profileVisible).toBeTruthy();
  });

  test('login shows error for wrong password', async ({ page }) => {
    await page.click('text=/Log In|Login|Sign In/i');

    await page.fill('input[type="email"]', 'e2e-user@example.com');
    await page.fill('input[type="password"]', 'WrongPassword123!');

    await page.click('button[type="submit"]');

    // Should show error message
    await expect(page.locator('text=/invalid|incorrect|wrong/i')).toBeVisible();
  });

  test('login shows error for non-existent user', async ({ page }) => {
    await page.click('text=/Log In|Login|Sign In/i');

    await page.fill('input[type="email"]', 'nonexistent@example.com');
    await page.fill('input[type="password"]', 'Password123!');

    await page.click('button[type="submit"]');

    // Should show error
    await expect(page.locator('text=/not found|doesn\'t exist|invalid/i')).toBeVisible();
  });

  // ============================================
  // Logout Flow
  // ============================================

  test('user can logout', async ({ page }) => {
    // First login
    await page.goto(`${FRONTEND_URL}/login`);
    await page.fill('input[type="email"]', 'e2e-user@example.com');
    await page.fill('input[type="password"]', 'REDACTED-test-password');
    await page.click('button[type="submit"]');

    await page.waitForTimeout(2000);

    // Click logout
    await page.click('text=/Logout|Sign Out/i');

    // Wait for logout to complete
    await page.waitForTimeout(1000);

    // Should show login/register options again
    const loginVisible = await page.isVisible('text=/Log In|Login|Sign In/i');
    expect(loginVisible).toBeTruthy();
  });

  // ============================================
  // Protected Routes
  // ============================================

  test('protected routes redirect to login when not authenticated', async ({ page }) => {
    // Try to access a protected route without logging in
    await page.goto(`${FRONTEND_URL}/profile`);

    // Wait for potential redirect
    await page.waitForTimeout(2000);

    // Should redirect to login page
    await expect(page).toHaveURL(/\/(login|signin)/i);
  });

  test('authenticated users can access protected routes', async ({ page }) => {
    // Login first
    await page.goto(`${FRONTEND_URL}/login`);
    await page.fill('input[type="email"]', 'e2e-user@example.com');
    await page.fill('input[type="password"]', 'REDACTED-test-password');
    await page.click('button[type="submit"]');

    await page.waitForTimeout(2000);

    // Navigate to protected route
    await page.goto(`${FRONTEND_URL}/profile`);

    await page.waitForTimeout(1000);

    // Should NOT redirect to login
    await expect(page).not.toHaveURL(/\/(login|signin)/i);

    // Should show profile content
    await expect(page).toHaveURL(/\/profile/i);
  });

  // ============================================
  // Session Persistence
  // ============================================

  test('session persists after page reload', async ({ page }) => {
    // Login
    await page.goto(`${FRONTEND_URL}/login`);
    await page.fill('input[type="email"]', 'e2e-user@example.com');
    await page.fill('input[type="password"]', 'REDACTED-test-password');
    await page.click('button[type="submit"]');

    await page.waitForTimeout(2000);

    // Reload page
    await page.reload();

    await page.waitForTimeout(1000);

    // Should still be logged in
    const isLoggedIn = await page.isVisible('text=/Logout|Profile/i');
    expect(isLoggedIn).toBeTruthy();
  });
});
