# oh-my-codex vs oh-my-claudecode: Multi-Agent Orchestration Analysis
## For StockPilot Team Architecture Planning

---

## FINDINGS

## Findings
- **Files**: 
  - `/tmp/oh-my-codex/src/team/orchestrator.ts:1-164` — Phase state machine (plan→prd→exec→verify→fix)
  - `/tmp/oh-my-codex/src/team/state.ts:1-100` — Stateful team management with task distribution
  - `/tmp/oh-my-codex/src/cli/team.ts:1-150` — Main team CLI entry point and worker coordination
  - `/tmp/oh-my-codex/src/team/state/tasks.ts:1-120` — Task claiming with lease-based conflict resolution
  - `/tmp/oh-my-codex/src/team/state/mailbox.ts:1-100` — Point-to-point message delivery with deduplication
  - `/tmp/oh-my-codex/crates/omx-runtime-core/src/engine.rs:1-120` — Rust runtime engine coordinating dispatch, mailbox, authority
  - `/tmp/oh-my-codex/crates/omx-mux/src/tmux.rs` — tmux session/pane lifecycle management
  
- **Root cause**: oh-my-codex implements a **file-based, phase-driven team orchestration layer** for Codex CLI workers, with explicit task claiming, lease management, and a rigid 5-phase pipeline. It's fundamentally different from oh-my-claudecode's event-driven, SendMessage-based subagent model.

- **Evidence**: 
  - Task claiming uses UUID lease tokens with 15-minute TTL to prevent conflicts (tasks.ts:98-108)
  - Dispatch requests transition through states: pending → notified → delivered → failed (contracts.ts:25-46)
  - Phase state machine enforces strict transitions: plan→prd→exec→verify with fix loop (orchestrator.ts:28-34)
  - Mailbox deduplication on (from_worker, to_worker, body) tuple (mailbox.ts:89-94)
  - Runtime engine uses Rust for authority leases, dispatch logs, and mailbox logs (engine.rs:77-100)

---

## Impact
- **Scope**: Multi-module, cross-language architecture (TypeScript + Rust)
- **Risk**: HIGH for StockPilot adoption — direct port would require rewriting worker bootstrap, dispatch mechanics, and state management for Claude Code subagents
- **Affected areas**: 
  - Team initialization and worker spawning
  - Task distribution and claiming
  - Inter-agent communication
  - Phase-based workflow
  - Verification and error recovery

---

## Architecture Deep Dive

### oh-my-codex Team Lifecycle

```
1. INIT: Leader spawns N Codex workers in tmux panes
         ↓
2. BOOTSTRAP: Each worker receives AGENTS.md overlay with:
   - Worker identity (name, role, team name)
   - Paths to inbox, mailbox, task directory
   - Leader CWD for context
   ↓
3. TASK DISTRIBUTION: Tasks created in .omx/team/{name}/tasks/{id}.json
   - Status: pending → in_progress → completed/failed
   - Claim: { owner, token, leased_until }
   - Dependencies: blocked_by[], depends_on[]
   ↓
4. WORKER DISPATCH: Workers claim tasks with lease
   - GET task from disk
   - Atomically set owner + lease token + status→in_progress
   - Lease TTL: 15 minutes (prevents zombie claims)
   - If claim conflicts, retry or mark as blocked
   ↓
5. COMMUNICATION:
   - Mailbox: .omx/team/{name}/mailbox/{worker}.json
   - Messages: from_worker → to_worker with delivery tracking
   - Dispatch: Track notification + delivery with retries
   ↓
6. PHASE TRANSITIONS:
   team-plan → team-prd → team-exec → team-verify →
     ↓
     team-fix (max 3 retries on failures) → back to team-exec
     ↓
     complete / failed
   ↓
7. VERIFY: Leader checks task completion, triggers fix phase if needed
```

### Key Contracts

#### TeamTask
```typescript
{
  id: string;                  // Numeric string
  subject: string;             // Task title
  description: string;         // Full task description
  status: 'pending' | 'blocked' | 'in_progress' | 'completed' | 'failed';
  owner?: string;              // Worker claiming it
  role?: string;               // Suggested agent type
  blocked_by?: string[];       // Dependency task IDs
  depends_on?: string[];       // This task blocks...
  claim?: {
    owner: string;             // Who claimed it
    token: string;             // UUID lease token
    leased_until: string;      // ISO timestamp (15min from claim)
  };
  version: number;             // Optimistic locking
  created_at: string;
  completed_at?: string;
}
```

#### TeamDispatchRequest
```typescript
{
  request_id: string;          // UUID
  kind: 'inbox' | 'mailbox' | 'nudge';
  to_worker: string;           // Target worker name
  trigger_message: string;     // What to send
  status: 'pending' | 'notified' | 'delivered' | 'failed';
  attempt_count: number;       // Retry tracking
  transport_preference: 'hook_preferred_with_fallback' | 'transport_direct' | 'prompt_stdin';
  created_at: string;
  notified_at?: string;
  delivered_at?: string;
}
```

### Communication Mechanisms

#### 1. Task Claiming (File-based, Atomic)
```
Worker:
  1. Read task from disk
  2. Check status == 'pending' or lease expired
  3. Acquire lock on task file
  4. Write: { status: 'in_progress', owner: worker_name, claim: {...}, version: +1 }
  5. Release lock
  
Leader:
  1. Monitor .omx/team/{name}/tasks/ for file changes
  2. Track claim expiry times
  3. If claim expired, reclaim or mark blocked
```

#### 2. Mailbox (JSON Files + Bridge)
```
Sender (e.g., Worker A):
  1. Acquire lock on .omx/team/{name}/mailbox/worker-b.json
  2. Check for duplicate (from_worker, to_worker, body)
  3. Append message with message_id, created_at, status='pending'
  4. Release lock
  
Receiver (Worker B):
  1. Poll mailbox for messages
  2. For each message:
     - Update notified_at
     - Process message
     - Update delivered_at
  
Fallback (Rust Bridge):
  - If file I/O fails, use Rust runtime bridge
  - Bridge handles DispatchRecord + MailboxRecord serialization
```

#### 3. Nudge System (Idle Detection)
```
Leader nudge-tracker:
  1. Periodically read tmux pane content
  2. Check for idle keywords/patterns
  3. If idle > threshold:
     - Send nudge dispatch request
     - Add to mailbox: "You appear idle, take next task"
  
Worker:
  - Receives nudge
  - Re-evaluates task queue
  - Claims next pending task
```

### Phase Transitions & Agent Roles

| Phase | Agents | Purpose | Output |
|-------|--------|---------|--------|
| **team-plan** | analyst, planner | Break down task into subtasks | Task list with dependencies |
| **team-prd** | product-manager, analyst | Define requirements & acceptance criteria | PRD with scope/metrics |
| **team-exec** | executor, designer, test-engineer | Implement and test | Working code + tests |
| **team-verify** | verifier, quality-reviewer, security-reviewer | Validate correctness | Pass/fail with evidence |
| **team-fix** | executor, build-fixer, debugger | Fix failures | Fixed code for re-verification |

---

## Comparison: oh-my-codex vs oh-my-claudecode

### Execution Model

| Aspect | oh-my-codex | oh-my-claudecode |
|--------|------------|------------------|
| **Agent Type** | Codex CLI processes | Claude Code subagents (native API) |
| **Lifecycle** | Spawned by leader, run independently in tmux panes | Auto-created by SendMessage, managed by harness |
| **Communication** | JSON files on disk + Rust bridge | SendMessage API (automatic delivery) |
| **Message Delivery** | Poll-based, retry-tracked | Event-driven, automatic acknowledgment |
| **Scaling** | File I/O overhead grows with worker count | O(1) message delivery via harness |

### Task Management

| Aspect | oh-my-codex | oh-my-claudecode |
|--------|------------|------------------|
| **Storage** | JSON files in `.omx/team/{name}/tasks/` | Shared task list in `~/.claude/tasks/{team}/` |
| **Claiming** | Lease-based (UUID token, 15min TTL) | Owner-based (direct assignment) |
| **Conflict Resolution** | Optimistic locking with version numbers | TaskUpdate ownership check |
| **Dependencies** | blocked_by / depends_on arrays | Task metadata fields |
| **Readiness Check** | computeTaskReadiness() function | Implicit in task status |

### Workflow/Phases

| Aspect | oh-my-codex | oh-my-claudecode |
|--------|------------|------------------|
| **Pipeline** | 5 rigid phases: plan→prd→exec→verify→fix | Flexible stages (RALPLAN→team-exec→ralph-verify) |
| **Phase Transitions** | State machine with validation | Stage-based with skippable stages |
| **Error Handling** | Built-in fix loop (max 3 retries) | Ralph-style verification loop |
| **Recovery** | Automatic re-entry to team-exec | Manual or script-driven |

### State Persistence

| Aspect | oh-my-codex | oh-my-claudecode |
|--------|------------|------------------|
| **Location** | `.omx/` directory (JSON files) | `~/.claude/` (teams + modes) |
| **Resumption** | Read team-state.json, resume from phase | Read mode state, resume pipeline |
| **Durability** | File-based, survives process crash | JSON + mode system, survives session |
| **Visibility** | Direct file inspection | Task list API + LSP |

### Inter-Agent Communication

| Aspect | oh-my-codex | oh-my-claudecode |
|--------|------------|------------------|
| **Mailbox** | Point-to-point JSON files with dedup | SendMessage (automatic delivery + queueing) |
| **Broadcast** | Nudge system (leader→all workers) | SendMessage with `to: "*"` |
| **Acknowledgment** | Explicit delivery tracking (pending→notified→delivered) | Automatic (system handles) |
| **Retry** | Manual dispatch request retry logic | Harness handles retries |

---

## Strengths of oh-my-codex

1. **Lease-Based Claiming** — UUID tokens + TTL prevent task conflicts elegantly
2. **Explicit Dependency Model** — blocked_by/depends_on arrays enable complex workflows
3. **Multi-Transport** — JSON files + Rust bridge + native Codex hooks (redundancy)
4. **Phase-Aware Roles** — Recommends agent types per phase (good UX)
5. **Comprehensive Delivery Tracking** — Every dispatch request is trackable
6. **Verification Loop** — Built-in fix phase recovers from failures
7. **Worktree Isolation** — Each worker gets isolated git branch (clean integration)
8. **Rust Runtime** — Type-safe, fast, handles authority/dispatch/mailbox

## Limitations of oh-my-codex

1. **Codex-Specific** — Tightly coupled to Codex CLI process model
2. **File I/O Overhead** — JSON file locking doesn't scale past ~10-20 concurrent workers
3. **Rigid 5-Phase Pipeline** — Not flexible for ad-hoc workflows
4. **tmux Dependency** — Requires tmux; Windows support is secondary
5. **No External Coordination** — All state local to `.omx/`, no distributed backing store
6. **Polling-Based Dispatch** — Not real-time; workers poll for messages
7. **No Native Subagent Support** — Can't directly use Claude Code's subagent API

---

## Strengths of oh-my-claudecode

1. **Event-Driven** — SendMessage is non-blocking, immediate notification
2. **Scalable** — Message delivery is O(1), not bounded by file I/O
3. **Subagent API** — Native integration with Claude Code's agent model
4. **Flexible Stages** — Can skip, order, or customize pipeline stages
5. **Task List API** — Standard interface for task management
6. **Durable State** — Mode system survives session restarts
7. **LSP Integration** — Full IDE integration for team monitoring
8. **Simple Model** — SendMessage + TaskUpdate is straightforward

## Limitations of oh-my-claudecode

1. **No Lease System** — Owner-based claiming can lead to stale assignments
2. **No Explicit Dependencies** — Task ordering is implicit in metadata
3. **Fixed Roles** — Limited agent type catalog compared to oh-my-codex
4. **No Fix Loop** — Relies on external ralph stage for verification
5. **No Worktree Isolation** — Worker isolation is filesystem-based, not git-based
6. **No Delivery Guarantees** — SendMessage doesn't track delivery beyond queueing
7. **Session-Dependent** — Team lifecycle tied to leading agent session

---

## Viability Assessment for StockPilot

### Can we use oh-my-codex directly?

**NO** — Fundamental incompatibilities:
- StockPilot uses Claude Code subagents, not Codex CLI
- oh-my-codex's file-based dispatch won't work with subagent API
- Rust runtime bridge assumes Codex CLI environment
- Worker bootstrap injects Codex-specific AGENTS.md overlays

### What can we borrow from oh-my-codex?

**YES** — Specific patterns:

1. **Lease-Based Claiming**
   ```typescript
   // Adapt for oh-my-claudecode
   interface TaskClaim {
     owner: string;
     leaseToken: string;
     leasedUntil: Date;
   }
   
   // Instead of owner-based, use owner + claim
   // Allows lease expiry → reclaim by another agent
   ```

2. **Dependency Model**
   ```typescript
   interface TaskDependency {
     blockedBy: string[];    // This task waits for...
     dependsOn: string[];    // This task blocks...
   }
   
   // Compute readiness before claiming
   ```

3. **Phase-Aware Roles**
   ```typescript
   // Map roles to phases, recommend agent types
   getPhaseAgents(phase: 'planning' | 'execution' | 'verification'): string[]
   ```

4. **Nudge System**
   - Monitor agent idle time
   - Send reminder messages via SendMessage
   - Trigger task re-evaluation

### Recommended Architecture for StockPilot

```
┌─────────────────────────────────────────────────────┐
│ StockPilot Team Orchestration (Claude Code)         │
├─────────────────────────────────────────────────────┤
│                                                     │
│ Layer 1: Task Management                            │
│ ├─ Task creation (user input)                       │
│ ├─ Dependency resolution (blocked_by, depends_on)  │
│ ├─ Readiness computation (all dependencies met?)    │
│ └─ Status tracking (pending→in_progress→done)       │
│                                                     │
│ Layer 2: Claiming & Leasing (oh-my-codex pattern)  │
│ ├─ Claim with UUID token + 30min TTL               │
│ ├─ Optimistic locking (version-based)              │
│ ├─ Lease expiry handling (auto-reclaim)            │
│ └─ Conflict detection & retry                       │
│                                                     │
│ Layer 3: Agent Coordination (oh-my-claudecode style)
│ ├─ SendMessage API for point-to-point messages     │
│ ├─ Task claiming via TaskUpdate                    │
│ ├─ Event delivery (automatic harness queueing)     │
│ └─ Idle nudging (monitor + remind)                 │
│                                                     │
│ Layer 4: Workflow Orchestration                     │
│ ├─ Stage-based execution (RALPLAN→exec→verify)    │
│ ├─ Flexible phase model (not rigid like OMX)      │
│ ├─ Verification loop (ralph-style)                 │
│ └─ Error recovery (retry or escalate)              │
│                                                     │
└─────────────────────────────────────────────────────┘
```

### Implementation Plan

1. **Extend oh-my-claudecode's task model**
   - Add `claim: { owner, token, leasedUntil }`
   - Add `blockedBy`, `dependsOn` arrays
   - Add `version` for optimistic locking

2. **Implement lease-based claiming**
   - TaskUpdate hook checks lease validity
   - Auto-reclaim on lease expiry
   - Conflict detection with version check

3. **Add role-aware task routing**
   - Route tasks to agents by skill/role
   - Phase-aware suggestions (planning vs execution)
   - Fallback to executor if no matching role

4. **Implement nudge system**
   - Monitor agent activity via mode state
   - Send reminder messages via SendMessage
   - Configurable idle thresholds

5. **Build verification loop**
   - Use ralph-style iteration (already in OMC)
   - Add fix phase with retry limit
   - Escalate to leader on repeated failures

---

## Conclusion

**oh-my-codex is NOT suitable for direct adoption in StockPilot.**

However, its **task claiming and lease system is a valuable pattern** that should be incorporated into oh-my-claudecode to improve robustness.

### Key Takeaway

Combine the best of both worlds:
- **oh-my-claudecode's transport** (SendMessage, event-driven, scalable)
- **oh-my-codex's claiming semantics** (leases, version numbers, dependency tracking)
- **StockPilot's flexible workflow** (not locked to 5 phases)

This hybrid approach provides:
- Safety (lease-based preventing conflicts)
- Scalability (event-driven messaging)
- Flexibility (stage-based workflow)
- Clarity (dependency model)
