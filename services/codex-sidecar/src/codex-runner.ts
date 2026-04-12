import { type ChildProcess, type SpawnOptions, spawn as nodeSpawn } from 'node:child_process'
import { mkdtemp, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { forwardToolCall } from './tools.js'

export interface CodexRunOptions {
  system: string
  messages: Array<{ role: string; content: string }>
  tools: unknown[]
  userToken: string
  callbackUrl: string
  userId: string
}

export interface CodexResult {
  text: string
  tool_calls: unknown[]
  usage: { input_tokens: number; output_tokens: number }
}

type SpawnFn = (cmd: string, args: string[], opts: SpawnOptions) => ChildProcess

/**
 * Runs a single codex exec invocation.
 * spawnFn is injectable for unit testing.
 */
export async function runCodex(
  opts: CodexRunOptions,
  spawnFn: SpawnFn = nodeSpawn,
): Promise<CodexResult> {
  const tmpDir = await mkdtemp(join(tmpdir(), 'codex-'))
  try {
    // Write per-request config so each invocation uses the user's token
    const config = { openaiApiKey: opts.userToken, model: 'codex-mini-latest' }
    await writeFile(join(tmpDir, 'config.json'), JSON.stringify(config), 'utf8')

    const stdinPayload = JSON.stringify({
      system: opts.system,
      messages: opts.messages,
      tools: opts.tools,
      callback_url: opts.callbackUrl,
      user_id: opts.userId,
    })

    return await _spawnCodex(tmpDir, stdinPayload, opts.callbackUrl, opts.userId, spawnFn)
  } finally {
    await rm(tmpDir, { recursive: true, force: true })
  }
}

function _spawnCodex(
  configDir: string,
  stdinData: string,
  callbackUrl: string,
  userId: string,
  spawnFn: SpawnFn,
): Promise<CodexResult> {
  return new Promise((resolve, reject) => {
    const textChunks: string[] = []
    const toolCalls: unknown[] = []
    const stderrChunks: string[] = []
    let inputTokens = 0
    let outputTokens = 0

    const proc = spawnFn('codex', ['exec', '--quiet', '--json'], {
      env: {
        ...process.env,
        CODEX_CONFIG_DIR: configDir,
        // userToken is written to config.json; OPENAI_API_KEY as fallback
        OPENAI_API_KEY: process.env.OPENAI_API_KEY ?? '',
      },
      stdio: ['pipe', 'pipe', 'pipe'],
    })

    if (!proc.stdin || !proc.stdout || !proc.stderr) {
      reject(new Error('Failed to get stdio handles from spawned process'))
      return
    }

    proc.stdin.write(stdinData)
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
          // Non-JSON stdout — treat as plain text
          textChunks.push(line)
          continue
        }

        switch (event.type) {
          case 'text':
          case 'message':
            textChunks.push(String(event.content ?? event.text ?? ''))
            break
          case 'tool_call':
            toolCalls.push(event)
            if (callbackUrl && typeof event.name === 'string') {
              forwardToolCall(
                callbackUrl,
                event.name,
                (event.args ?? {}) as Record<string, unknown>,
                userId,
              ).catch((e: unknown) => {
                stderrChunks.push(`tool_call forward error: ${String(e)}`)
              })
            }
            break
          case 'usage':
            if (event.usage && typeof event.usage === 'object') {
              const u = event.usage as Record<string, number>
              inputTokens = u.input_tokens ?? 0
              outputTokens = u.output_tokens ?? 0
            }
            break
        }
      }
    })

    proc.stderr.on('data', (chunk: Buffer) => {
      stderrChunks.push(chunk.toString())
    })

    proc.on('close', (code) => {
      if (code !== 0 && textChunks.length === 0 && toolCalls.length === 0) {
        reject(new Error(`codex exited ${code}: ${stderrChunks.join('')}`))
        return
      }
      resolve({
        text: textChunks.join('\n'),
        tool_calls: toolCalls,
        usage: { input_tokens: inputTokens, output_tokens: outputTokens },
      })
    })

    proc.on('error', (err) => {
      reject(err)
    })
  })
}
