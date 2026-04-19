export interface ProviderCredential {
  id: string;
  userId: string;
  provider: string;
  lastValidatedAt: string | null;
  createdAt: string;
}

export interface ProviderCredentialCreate {
  provider: string;
  token: string;
}

export interface ProviderTestResult {
  provider: string;
  valid: boolean;
  detail: string | null;
}

// V1 provider slugs: OpenAI/Codex-first with optional Claude/local lanes
export const KNOWN_PROVIDERS = [
  { slug: 'openai', label: 'OpenAI / Codex' },
  { slug: 'claude', label: 'Claude' },
  { slug: 'local', label: 'Local (OpenAI-compatible)' },
] as const;
