import type { Context } from 'hono'

/**
 * POST /v1/auth/test
 * Body: { codex_token: string }
 * Validates the supplied token by hitting the OpenAI models endpoint.
 * Returns: { valid: boolean }
 */
export async function testAuth(c: Context): Promise<Response> {
  let body: { codex_token?: unknown }
  try {
    body = (await c.req.json()) as { codex_token?: unknown }
  } catch {
    return c.json({ error: 'Invalid JSON body' }, 400)
  }

  const token = body.codex_token
  if (!token || typeof token !== 'string') {
    return c.json({ valid: false, error: 'codex_token is required' }, 400)
  }

  const valid = await validateOpenAIToken(token)
  return c.json({ valid })
}

async function validateOpenAIToken(token: string): Promise<boolean> {
  try {
    const res = await fetch('https://api.openai.com/v1/models', {
      method: 'GET',
      headers: { Authorization: `Bearer ${token}` },
      signal: AbortSignal.timeout(8000),
    })
    return res.ok
  } catch {
    return false
  }
}
