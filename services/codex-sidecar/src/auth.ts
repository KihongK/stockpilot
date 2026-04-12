import type { MiddlewareHandler } from 'hono'

/**
 * Verifies X-Sidecar-Token header matches SIDECAR_TOKEN env var.
 * Applied to all /v1/* routes.
 */
export const authMiddleware: MiddlewareHandler = async (c, next) => {
  const expected = process.env.SIDECAR_TOKEN
  if (!expected) {
    return c.json({ error: 'SIDECAR_TOKEN not configured on server' }, 500)
  }
  const token = c.req.header('X-Sidecar-Token')
  if (!token || token !== expected) {
    return c.json({ error: 'Unauthorized: invalid or missing X-Sidecar-Token' }, 401)
  }
  await next()
}
