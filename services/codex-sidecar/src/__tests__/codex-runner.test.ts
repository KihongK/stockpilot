import { EventEmitter } from 'node:events'
import type { ChildProcess, SpawnOptions } from 'node:child_process'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { runCodex, type CodexRunOptions } from '../codex-runner.js'

// Mock fs/promises so no real temp dirs are created
vi.mock('node:fs/promises', () => ({
  mkdtemp: vi.fn().mockResolvedValue('/tmp/codex-test-xyz'),
  rm: vi.fn().mockResolvedValue(undefined),
  writeFile: vi.fn().mockResolvedValue(undefined),
}))

// Mock os.tmpdir
vi.mock('node:os', () => ({
  tmpdir: vi.fn().mockReturnValue('/tmp'),
}))

type MockStdin = { write: ReturnType<typeof vi.fn>; end: ReturnType<typeof vi.fn> }

interface MockProc {
  proc: ChildProcess
  stdin: MockStdin
  stdout: EventEmitter
  stderr: EventEmitter
}

function makeMockProc(): MockProc {
  const stdin: MockStdin = { write: vi.fn(), end: vi.fn() }
  const stdout = new EventEmitter()
  const stderr = new EventEmitter()
  const proc = new EventEmitter() as unknown as ChildProcess
  Object.assign(proc, { stdin, stdout, stderr })
  return { proc, stdin, stdout, stderr }
}

/**
 * Creates a spawn mock that defers afterAttach via process.nextTick.
 * This ensures event listeners registered synchronously in _spawnCodex
 * are in place before any stdout/close events fire.
 */
function makeSpawnFn(proc: ChildProcess, afterAttach: () => void) {
  return vi.fn((_cmd: string, _args: string[], _opts: SpawnOptions) => {
    process.nextTick(afterAttach)
    return proc
  })
}

const defaultOpts: CodexRunOptions = {
  system: 'You are a helpful assistant.',
  messages: [{ role: 'user', content: 'hello' }],
  tools: [],
  userToken: 'test-token-123',
  callbackUrl: 'http://backend:8000/api/v1/internal/tools/invoke',
  userId: 'user-abc',
}

beforeEach(() => {
  vi.clearAllMocks()
})

describe('runCodex', () => {
  it('returns text from a text event on stdout', async () => {
    const { proc, stdout, stderr } = makeMockProc()
    const spawnFn = makeSpawnFn(proc, () => {
      stdout.emit('data', Buffer.from(JSON.stringify({ type: 'text', content: 'Hello!' }) + '\n'))
      stdout.emit(
        'data',
        Buffer.from(
          JSON.stringify({ type: 'usage', usage: { input_tokens: 10, output_tokens: 5 } }) + '\n',
        ),
      )
      stderr.emit('data', Buffer.from(''))
      proc.emit('close', 0)
    })

    const result = await runCodex(defaultOpts, spawnFn)
    expect(result.text).toBe('Hello!')
    expect(result.usage.input_tokens).toBe(10)
    expect(result.usage.output_tokens).toBe(5)
    expect(result.tool_calls).toHaveLength(0)
  })

  it('collects tool_call events', async () => {
    const { proc, stdout, stderr } = makeMockProc()
    const spawnFn = makeSpawnFn(proc, () => {
      const toolEvent = { type: 'tool_call', name: 'search_stocks', args: { query: 'AAPL' } }
      stdout.emit('data', Buffer.from(JSON.stringify(toolEvent) + '\n'))
      stderr.emit('data', Buffer.from(''))
      proc.emit('close', 0)
    })

    // Empty callbackUrl skips forwardToolCall network call
    const result = await runCodex({ ...defaultOpts, callbackUrl: '' }, spawnFn)
    expect(result.tool_calls).toHaveLength(1)
    expect((result.tool_calls[0] as { name: string }).name).toBe('search_stocks')
  })

  it('rejects on non-zero exit with no output', async () => {
    const { proc, stdout, stderr } = makeMockProc()
    const spawnFn = makeSpawnFn(proc, () => {
      stderr.emit('data', Buffer.from('Authentication error'))
      stdout.emit('data', Buffer.from(''))
      proc.emit('close', 1)
    })

    await expect(runCodex(defaultOpts, spawnFn)).rejects.toThrow('codex exited 1')
  })

  it('writes correct JSON payload to stdin', async () => {
    const { proc, stdin, stdout, stderr } = makeMockProc()
    const spawnFn = makeSpawnFn(proc, () => {
      stdout.emit('data', Buffer.from(JSON.stringify({ type: 'text', content: 'ok' }) + '\n'))
      stderr.emit('data', Buffer.from(''))
      proc.emit('close', 0)
    })

    await runCodex(defaultOpts, spawnFn)

    expect(stdin.write).toHaveBeenCalledOnce()
    const written = JSON.parse(stdin.write.mock.calls[0][0] as string) as Record<string, unknown>
    expect(written.system).toBe(defaultOpts.system)
    expect(written.user_id).toBe(defaultOpts.userId)
    expect(written.callback_url).toBe(defaultOpts.callbackUrl)
    expect(written.messages).toEqual(defaultOpts.messages)
    expect(stdin.end).toHaveBeenCalledOnce()
  })

  it('handles non-JSON stdout lines as plain text', async () => {
    const { proc, stdout, stderr } = makeMockProc()
    const spawnFn = makeSpawnFn(proc, () => {
      stdout.emit('data', Buffer.from('This is plain text output\n'))
      stderr.emit('data', Buffer.from(''))
      proc.emit('close', 0)
    })

    const result = await runCodex(defaultOpts, spawnFn)
    expect(result.text).toContain('This is plain text output')
  })

  it('resolves with partial output on non-zero exit if output exists', async () => {
    const { proc, stdout, stderr } = makeMockProc()
    const spawnFn = makeSpawnFn(proc, () => {
      stdout.emit('data', Buffer.from(JSON.stringify({ type: 'text', content: 'partial' }) + '\n'))
      stderr.emit('data', Buffer.from('some warning'))
      proc.emit('close', 1)
    })

    const result = await runCodex(defaultOpts, spawnFn)
    expect(result.text).toBe('partial')
  })

  it('passes spawn with correct command and flags', async () => {
    const { proc, stdout, stderr } = makeMockProc()
    const spawnFn = makeSpawnFn(proc, () => {
      stdout.emit('data', Buffer.from(JSON.stringify({ type: 'text', content: '' }) + '\n'))
      stderr.emit('data', Buffer.from(''))
      proc.emit('close', 0)
    })

    await runCodex(defaultOpts, spawnFn)

    expect(spawnFn).toHaveBeenCalledOnce()
    const [cmd, args] = spawnFn.mock.calls[0] as [string, string[], SpawnOptions]
    expect(cmd).toBe('codex')
    expect(args).toContain('exec')
    expect(args).toContain('--quiet')
    expect(args).toContain('--json')
  })
})
