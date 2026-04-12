import { streamSSE } from 'hono/streaming'
import type { Context } from 'hono'
import { spawn as nodeSpawn } from 'node:child_process'
import { mkdtemp, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import type { CodexRunOptions } from './codex-runner.js'
import { forwardToolCall } from './tools.js'

/**
 * Streams codex stdout as Server-Sent Events on the /v1/chat endpoint.
 * Each JSON line from codex becomes one SSE `data:` frame.
 */
export function streamCodex(c: Context, opts: CodexRunOptions): Response {
  return streamSSE(c, async (stream) => {
    const tmpDir = await mkdtemp(join(tmpdir(), 'codex-'))
    try {
      const config = { openaiApiKey: opts.userToken, model: 'codex-mini-latest' }
      await writeFile(join(tmpDir, 'config.json'), JSON.stringify(config), 'utf8')

      const stdinPayload = JSON.stringify({
        system: opts.system,
        messages: opts.messages,
        tools: opts.tools,
        callback_url: opts.callbackUrl,
        user_id: opts.userId,
      })

      await new Promise<void>((resolve, reject) => {
        const proc = nodeSpawn('codex', ['exec', '--quiet', '--json'], {
          env: {
            ...process.env,
            CODEX_CONFIG_DIR: tmpDir,
            OPENAI_API_KEY: process.env.OPENAI_API_KEY ?? '',
          },
          stdio: ['pipe', 'pipe', 'pipe'],
        })

        if (!proc.stdin || !proc.stdout || !proc.stderr) {
          reject(new Error('Failed to get stdio handles'))
          return
        }

        proc.stdin.write(stdinPayload)
        proc.stdin.end()

        let lineBuf = ''
        proc.stdout.on('data', (chunk: Buffer) => {
          lineBuf += chunk.toString()
          const lines = lineBuf.split('\n')
          lineBuf = lines.pop() ?? ''
          for (const line of lines) {
            if (!line.trim()) continue
            let event: Record<string, unknown>
            try {
              event = JSON.parse(line) as Record<string, unknown>
            } catch {
              event = { type: 'text', content: line }
            }

            if (event.type === 'tool_call' && typeof event.name === 'string') {
              forwardToolCall(
                opts.callbackUrl,
                event.name,
                (event.args ?? {}) as Record<string, unknown>,
                opts.userId,
              ).catch(() => {})
            }

            stream.writeSSE({ data: JSON.stringify(event) }).catch(() => {})
          }
        })

        proc.on('close', () => {
          stream.writeSSE({ data: '[DONE]' }).catch(() => {}).finally(() => resolve())
        })

        proc.on('error', reject)
      })
    } finally {
      await rm(tmpDir, { recursive: true, force: true })
    }
  }) as unknown as Response
}
