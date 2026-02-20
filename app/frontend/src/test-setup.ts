/**
 * Vitest global test setup.
 *
 * Imports @testing-library/jest-dom to extend Vitest's expect with DOM
 * matchers such as toBeInTheDocument(), toBeVisible(), toBeDisabled(), etc.
 *
 * @testing-library/react automatically cleans up after each test when
 * the environment is jsdom, so no explicit afterEach cleanup is needed.
 */
import '@testing-library/jest-dom/vitest'
