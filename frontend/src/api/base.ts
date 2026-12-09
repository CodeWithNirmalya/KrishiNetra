const configuredApiBase = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim();

function normalizeApiBase(value: string | undefined): string {
  if (!value) return '/api/v1';

  const withoutTrailingSlash = value.replace(/\/+$/, '');
  if (/\/api\/v1$/i.test(withoutTrailingSlash)) return withoutTrailingSlash;
  return `${withoutTrailingSlash}/api/v1`;
}

export const API_BASE = normalizeApiBase(configuredApiBase);
