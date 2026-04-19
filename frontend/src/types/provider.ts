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

// Stored credential lanes for the V1 settings surface
export const KNOWN_PROVIDERS = [
  { slug: 'openai', label: 'OpenAI / Codex' },
  { slug: 'claude', label: 'Claude' },
] as const;
