# oh-my-codex Team Orchestration Analysis - Executive Summary

**Project**: StockPilot Team Architecture Research  
**Date**: 2026-04-10  
**Status**: Complete

---

## Quick Answer

**Can StockPilot use oh-my-codex's team orchestration?**

**NO** — oh-my-codex is designed for Codex CLI workers with file-based task distribution. StockPilot uses Claude Code subagents with an event-driven API. Direct porting would require rewriting most of the infrastructure.

**What should StockPilot adopt?**

- **Lease-based task claiming** (prevent conflicts)
- **Explicit dependency model** (task ordering)
- **Phase-aware role assignment** (agent matching)
- **Nudge system** (idle detection)

---

## Key Findings

### Architecture Comparison

```
oh-my-codex                          oh-my-claudecode
─────────────────────────────────────────────────────────────

Workers: Codex CLI processes         Workers: Claude subagents
Transport: JSON files + Rust bridge  Transport: SendMessage API
Claiming: Lease-based (UUID, TTL)    Claiming: Owner-based
Dependencies: Explicit (blocked_by)  Dependencies: Implicit
Phases: 5 rigid stages               Phases: Flexible stages
Scaling: File I/O bottleneck         Scaling: O(1) messaging
```

### oh-my-codex Strengths

1. **Lease-Based Claiming** — UUID tokens with 15-min TTL prevent simultaneous claims
2. **Dependency Tracking** — `blocked_by` / `depends_on` arrays enable complex workflows
3. **Delivery Guarantees** — Explicit dispatch tracking: pending → notified → delivered
4. **Verification Loop** — Built-in fix phase recovers from failures (max 3 retries)
5. **Role Awareness** — Recommends agent types per phase (analyst, planner, executor, etc.)

### oh-my-codex Limitations

1. **Codex-Specific** — Tightly coupled to Codex CLI process model
2. **File I/O Overhead** — JSON locking doesn't scale past ~20 workers
3. **Rigid 5-Phase Pipeline** — Not flexible for ad-hoc workflows
4. **Polling-Based** — Workers poll for messages (not event-driven)
5. **No Subagent Support** — Can't use Claude Code's native subagent API

---

## Task Claiming System (Best Pattern)

oh-my-codex uses a **lease-based claiming** model that's superior to simple owner assignment:

```typescript
// Task with claim lease
{
  id: "42",
  status: "in_progress",
  owner: "worker-1",
  claim: {
    owner: "worker-1",
    token: "uuid-v4",
    leasedUntil: "2026-04-10T15:30:00Z"  // 15min from claim
  },
  version: 5  // optimistic locking
}

// On claim:
// 1. Check lease expiry (if expired, auto-reclaim)
// 2. Acquire file lock
// 3. Verify version hasn't changed
// 4. Update owner, token, lease, status, version++
// 5. Release lock
// 6. If conflict, retry after backoff
```

**Benefits**:
- Prevents zombie tasks (lease expires automatically)
- Conflicts detected & retried (not lost)
- Version numbers enable optimistic locking
- Safe without central coordination

---

## Recommended Architecture for StockPilot

### Layer 1: Task Management
- Create tasks with dependencies (blocked_by, depends_on)
- Compute readiness (all dependencies completed?)
- Track status (pending → in_progress → completed/failed)

### Layer 2: Claiming & Leasing
- Extend oh-my-claudecode's task model with claim leases
- Add `claim: { owner, token, leasedUntil }`
- Add `version` for optimistic locking
- Implement lease expiry handling (auto-reclaim)

### Layer 3: Agent Coordination (oh-my-claudecode style)
- Use SendMessage API (event-driven, scalable)
- Use TaskUpdate for claiming (with lease logic)
- Automatic message queueing (no polling)
- Idle nudging (monitor + remind via SendMessage)

### Layer 4: Workflow Orchestration
- Flexible stages (RALPLAN → exec → verify)
- Not locked to 5 phases (adapt per task)
- Verification loop (ralph-style)
- Error recovery (retry with backoff)

---

## Implementation Priority

### Phase 1: Task Model Extension (Immediate)
```typescript
interface TaskClaim {
  owner: string;           // Who claimed it
  token: string;           // UUID lease token
  leasedUntil: string;     // ISO timestamp
}

interface TeamTask {
  // ... existing fields
  claim?: TaskClaim;       // New: lease system
  blockedBy?: string[];    // New: dependencies
  dependsOn?: string[];    // New: reverse deps
  version?: number;        // New: optimistic locking
}
```

### Phase 2: Claiming Logic (Week 1)
- TaskUpdate hook: check lease validity
- Conflict detection: compare versions
- Auto-reclaim: if lease expired
- Retry logic: exponential backoff

### Phase 3: Dependency Resolution (Week 2)
- Compute readiness before claiming
- Block tasks if dependencies pending
- Unblock when dependencies complete

### Phase 4: Nudge System (Week 3)
- Monitor agent idle time (mode state)
- Send reminders via SendMessage
- Configurable thresholds

---

## Code References

**oh-my-codex Source Locations**:
- Task claiming: `/tmp/oh-my-codex/src/team/state/tasks.ts:56-113`
- Lease system: `/tmp/oh-my-codex/src/team/contracts.ts` (TeamTask interface)
- Phase machine: `/tmp/oh-my-codex/src/team/orchestrator.ts:28-119`
- Mailbox: `/tmp/oh-my-codex/src/team/state/mailbox.ts:63-100`
- Dispatch: `/tmp/oh-my-codex/src/team/state/dispatch.ts:1-100`

**Full Analysis**: See `docs/RESEARCH_omx_architecture.md`

---

## Conclusion

oh-my-codex demonstrates **excellent patterns for distributed task coordination** (leasing, versioning, dependencies). However, **the implementation is tightly coupled to Codex CLI and file-based state**, making it unsuitable for direct adoption.

**Best approach**: Extract the **claiming semantics** (leases, versions, dependencies) and layer them on top of **oh-my-claudecode's event-driven messaging**.

This gives StockPilot:
- **Safety**: Lease-based preventing conflicts
- **Scalability**: Event-driven (not file I/O)
- **Flexibility**: Stages, not rigid phases
- **Clarity**: Explicit dependencies

---

**Next Steps**:
1. Review full analysis: `docs/RESEARCH_omx_architecture.md`
2. Extend TaskCreate/TaskUpdate to support claims
3. Implement lease-based claiming logic
4. Add dependency resolution
5. Build nudge system on SendMessage
