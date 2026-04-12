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

// Well-known provider slugs
export const KNOWN_PROVIDERS = [
  { slug: 'anthropic', label: 'Anthropic (Claude)' },
  { slug: 'openai', label: 'OpenAI' },
  { slug: 'vllm', label: 'vLLM (로컬)' },
  { slug: 'cohere', label: 'Cohere' },
] as const;
