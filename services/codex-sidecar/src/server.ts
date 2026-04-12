import { serve } from '@hono/node-server'
import { Hono } from 'hono'
import { authMiddleware } from './auth.js'
import { runCodex } from './codex-runner.js'
import { streamCodex } from './sse.js'
import { testAuth } from './auth-test.js'

const app = new Hono()

// Health check — no auth required
app.get('/health', (c) => c.json({ status: 'ok', service: 'codex-sidecar' }))

// All /v1/* routes require X-Sidecar-Token
app.use('/v1/*', authMiddleware)

// POST /v1/complete — blocking one-shot completion
app.post('/v1/complete', async (c) => {
  const body = (await c.req.json()) as {
    system?: string
    messages?: Array<{ role: string; content: string }>
    tools?: unknown[]
    user_token?: string
    callback_url?: string
    user_id?: string
  }
  const result = await runCodex({
    system: body.system ?? '',
    messages: body.messages ?? [],
    tools: body.tools ?? [],
    userToken: body.user_token ?? '',
    callbackUrl: body.callback_url ?? '',
    userId: body.user_id ?? '',
  })
  return c.json(result)
})

// POST /v1/chat — streaming SSE
app.post('/v1/chat', async (c) => {
  const body = (await c.req.json()) as {
    system?: string
    messages?: Array<{ role: string; content: string }>
    tools?: unknown[]
    user_token?: string
    callback_url?: string
    user_id?: string
  }
  return streamCodex(c, {
    system: body.system ?? '',
    messages: body.messages ?? [],
    tools: body.tools ?? [],
    userToken: body.user_token ?? '',
    callbackUrl: body.callback_url ?? '',
    userId: body.user_id ?? '',
  })
})

// POST /v1/auth/test — validate a user's Codex token
app.post('/v1/auth/test', testAuth)

const port = parseInt(process.env.PORT ?? '4001', 10)
serve({ fetch: app.fetch, port }, () => {
  console.log(`codex-sidecar listening on port ${port}`)
})

export default app
