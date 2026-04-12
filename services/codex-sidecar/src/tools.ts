/**
 * Forwards a Codex tool_call event to the backend's internal tool invocation endpoint.
 * Uses X-Sidecar-Token for authentication (same shared secret).
 */
export async function forwardToolCall(
  callbackUrl: string,
  toolName: string,
  args: Record<string, unknown>,
  userId: string,
): Promise<unknown> {
  const token = process.env.SIDECAR_TOKEN ?? ''
  const res = await fetch(callbackUrl, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Sidecar-Token': token,
    },
    body: JSON.stringify({ tool: toolName, args, user_id: userId }),
  })
  if (!res.ok) {
    const body = await res.text()
    throw new Error(`Tool callback failed (${res.status}): ${body}`)
  }
  return res.json() as Promise<unknown>
}
