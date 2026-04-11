# Implementation Guide: Adopting oh-my-codex Patterns for StockPilot

---

## Overview

This guide shows how to integrate oh-my-codex's **lease-based task claiming** and **dependency model** into oh-my-claudecode's team infrastructure.

---

## 1. Extend Task Model

### Current oh-my-claudecode Task
```typescript
interface Task {
  id: string;
  owner?: string;
  status: 'pending' | 'in_progress' | 'completed' | 'failed';
  // ... other fields
}
```

### Enhanced Task Model (Add from oh-my-codex)
```typescript
interface TaskClaim {
  owner: string;
  token: string;          // UUID v4
  leasedUntil: string;    // ISO timestamp (30 min from now)
}

interface EnhancedTask {
  id: string;
  owner?: string;
  status: 'pending' | 'blocked' | 'in_progress' | 'completed' | 'failed';
  
  // New: Lease-based claiming
  claim?: TaskClaim;
  version?: number;       // Optimistic locking counter
  
  // New: Dependencies (oh-my-codex style)
  blockedBy?: string[];   // Task IDs that block this one
  dependsOn?: string[];   // Task IDs that this one blocks
  
  // Existing fields
  created_at: string;
  completed_at?: string;
  // ... other fields
}
```

---

## 2. Implement Lease-Based Claiming

### ClaimTask Function
```typescript
interface ClaimTaskInput {
  taskId: string;
  agentName: string;
  expectedVersion?: number;  // For optimistic locking
}

interface ClaimTaskResult {
  ok: boolean;
  task?: EnhancedTask;
  claimToken?: string;
  error?: 'task_not_found' | 'blocked_dependency' | 'claim_conflict' | 'version_mismatch';
}

async function claimTask(input: ClaimTaskInput): Promise<ClaimTaskResult> {
  const task = await readTask(input.taskId);
  if (!task) return { ok: false, error: 'task_not_found' };
  
  // Check if dependencies are satisfied
  const readiness = await checkTaskReadiness(task);
  if (!readiness.ready) {
    return { ok: false, error: 'blocked_dependency' };
  }
  
  // Atomic claim operation (uses file lock)
  return withTaskLock(input.taskId, async () => {
    const current = await readTask(input.taskId);
    
    // Check version for optimistic locking
    if (input.expectedVersion !== undefined && current.version !== input.expectedVersion) {
      return { ok: false, error: 'version_mismatch' };
    }
    
    // If already in_progress, check lease expiry
    if (current.status === 'in_progress' && current.claim) {
      const leaseExpired = new Date(current.claim.leasedUntil) <= new Date();
      if (!leaseExpired) {
        return { ok: false, error: 'claim_conflict' };
      }
      // Lease expired, allow reclaim
    }
    
    // Update task with new claim
    const claimToken = generateUUID();
    const updated: EnhancedTask = {
      ...current,
      status: 'in_progress',
      owner: input.agentName,
      claim: {
        owner: input.agentName,
        token: claimToken,
        leasedUntil: new Date(Date.now() + 30 * 60 * 1000).toISOString()
      },
      version: (current.version ?? 0) + 1
    };
    
    await writeTask(updated);
    return { ok: true, task: updated, claimToken };
  });
}
```

---

## 3. Check Task Readiness

### Readiness Computation
```typescript
interface TaskReadiness {
  ready: boolean;
  blockedByTaskIds?: string[];
}

async function checkTaskReadiness(task: EnhancedTask): Promise<TaskReadiness> {
  // No dependencies = ready
  if (!task.blockedBy || task.blockedBy.length === 0) {
    return { ready: true };
  }
  
  // Check if all blocking tasks are completed
  const blockingTasks = await Promise.all(
    task.blockedBy.map(id => readTask(id))
  );
  
  const incompleteTasks = task.blockedBy.filter((_, idx) => {
    const t = blockingTasks[idx];
    return t?.status !== 'completed' && t?.status !== 'failed';
  });
  
  if (incompleteTasks.length > 0) {
    return { ready: false, blockedByTaskIds: incompleteTasks };
  }
  
  return { ready: true };
}
```

---

## 4. Handle Lease Expiry

### Lease Watcher (Run Periodically)
```typescript
async function recheckExpiredLeases() {
  const tasks = await listAllTasks();
  const now = new Date();
  
  for (const task of tasks) {
    if (task.status !== 'in_progress' || !task.claim) continue;
    
    const leaseExpired = new Date(task.claim.leasedUntil) <= now;
    if (!leaseExpired) continue;
    
    // Lease expired, mark as reclaimed available
    const updated: EnhancedTask = {
      ...task,
      status: 'pending',  // Back to pending
      claim: undefined,
      owner: undefined,
      version: (task.version ?? 0) + 1
    };
    
    await writeTask(updated);
    console.log(`[LEASE EXPIRED] Task ${task.id} reclaimed`);
  }
}

// Run every 5 minutes
setInterval(recheckExpiredLeases, 5 * 60 * 1000);
```

---

## 5. Integrate with SendMessage

### Agent Claims Task via TaskUpdate
```typescript
// In agent code (e.g., executor)
const claimResult = await claimTask({
  taskId: '42',
  agentName: 'executor-1'
});

if (claimResult.ok) {
  const { task, claimToken } = claimResult;
  console.log(`Claimed task ${task.id}, token: ${claimToken}`);
  // Now work on the task
  // Periodically renew lease (optional)
} else {
  console.log(`Failed to claim: ${claimResult.error}`);
  // Try another task or wait
}
```

### Leader Monitors & Nudges
```typescript
// Leader code (e.g., team lead)
async function monitorAndNudge() {
  const tasks = await listAllTasks();
  
  for (const task of tasks) {
    if (task.status !== 'pending') continue;
    
    // Found unclaimed pending task
    // Check readiness
    const readiness = await checkTaskReadiness(task);
    if (!readiness.ready) {
      // Still blocked, skip
      continue;
    }
    
    // Ready but unclaimed - nudge next idle agent
    const idleAgent = await findIdleAgent();
    if (idleAgent) {
      await sendMessage({
        to: idleAgent,
        message: `Task ${task.id} is ready: ${task.description}`
      });
    }
  }
}
```

---

## 6. Task Dependencies in Action

### Example: Workflow with Dependencies
```typescript
// Create task graph
const tasks: EnhancedTask[] = [
  {
    id: '1',
    subject: 'Design API schema',
    status: 'pending',
    version: 0,
    // No dependencies - can start immediately
  },
  {
    id: '2',
    subject: 'Implement API endpoints',
    status: 'pending',
    version: 0,
    blockedBy: ['1'],  // Blocked by task 1
  },
  {
    id: '3',
    subject: 'Write API tests',
    status: 'pending',
    version: 0,
    blockedBy: ['2'],  // Blocked by task 2
  },
  {
    id: '4',
    subject: 'Deploy to staging',
    status: 'pending',
    version: 0,
    blockedBy: ['3'],  // Blocked by task 3
  }
];

// Agent 1 claims task 1 (no dependencies)
await claimTask({ taskId: '1', agentName: 'designer' });

// Agent 2 tries task 2 → fails (task 1 not done)
await claimTask({ taskId: '2', agentName: 'executor' });
// Result: { ok: false, error: 'blocked_dependency' }

// After task 1 completes...
await updateTask({ id: '1', status: 'completed' });

// Agent 2 can now claim task 2
await claimTask({ taskId: '2', agentName: 'executor' });
// Result: { ok: true, task: {...}, claimToken: '...' }
```

---

## 7. Integration Points with oh-my-claudecode

### Task List API Extension
```typescript
// ~/.claude/tasks/{team}/001.json (Enhanced)
{
  "id": "1",
  "title": "Design API",
  "owner": "designer",
  "status": "in_progress",
  
  // NEW: Lease system
  "claim": {
    "owner": "designer",
    "token": "uuid-v4",
    "leasedUntil": "2026-04-10T15:30:00Z"
  },
  "version": 1,
  
  // NEW: Dependencies
  "blockedBy": [],
  "dependsOn": ["2", "3"],
  
  "created_at": "2026-04-10T14:00:00Z"
}
```

### SendMessage Enhancement
```typescript
// When agent receives task assignment
SendMessage({
  to: 'executor-1',
  message: {
    type: 'task_available',
    taskId: '2',
    subject: 'Implement API endpoints',
    blockedBy: ['1'],  // Show why it's blocked
    estimatedReadyAt: '2026-04-10T14:30:00Z'
  }
});
```

---

## 8. Verification & Error Handling

### Task Completion & Transition
```typescript
async function completeTask(input: {
  taskId: string;
  agent: string;
  result?: string;
  claimToken: string;
}) {
  const task = await readTask(input.taskId);
  
  // Verify claim ownership
  if (task.claim?.token !== input.claimToken) {
    throw new Error('Invalid claim token');
  }
  
  if (task.claim?.owner !== input.agent) {
    throw new Error('Task not owned by this agent');
  }
  
  // Update to completed
  const updated: EnhancedTask = {
    ...task,
    status: 'completed',
    result: input.result,
    completed_at: new Date().toISOString(),
    version: (task.version ?? 0) + 1
  };
  
  await writeTask(updated);
  
  // Unblock dependent tasks
  const dependentTasks = await findTasksBlockedBy(input.taskId);
  for (const dep of dependentTasks) {
    await sendMessage({
      to: 'leader',
      message: `Task ${dep.id} is now unblocked and ready: ${dep.subject}`
    });
  }
}
```

---

## 9. Nudge System (Idle Detection)

### Monitor Agent Activity
```typescript
async function nudgeIdleAgents() {
  const agents = await listActiveAgents();
  
  for (const agent of agents) {
    // Check last activity (from mode state)
    const lastTurn = await getAgentLastTurnTime(agent.name);
    const idleMs = Date.now() - lastTurn.getTime();
    
    if (idleMs > 5 * 60 * 1000) {  // 5 min idle threshold
      // Send nudge
      await sendMessage({
        to: agent.name,
        message: `You appear idle. Ready to take next task?`
      });
      
      // Also show available tasks
      const availableTasks = await listAvailableTasks();
      if (availableTasks.length > 0) {
        await sendMessage({
          to: agent.name,
          message: `Available tasks: ${availableTasks.map(t => `${t.id}: ${t.subject}`).join(', ')}`
        });
      }
    }
  }
}
```

---

## 10. Testing Strategy

### Unit Tests
```typescript
describe('Task Claiming', () => {
  it('prevents simultaneous claims', async () => {
    const task = { id: '1', status: 'pending', version: 0 };
    
    // Agent 1 claims
    const result1 = await claimTask({ 
      taskId: '1', 
      agentName: 'agent-1' 
    });
    expect(result1.ok).toBe(true);
    
    // Agent 2 tries to claim same task
    const result2 = await claimTask({ 
      taskId: '1', 
      agentName: 'agent-2' 
    });
    expect(result2.ok).toBe(false);
    expect(result2.error).toBe('claim_conflict');
  });
  
  it('allows reclaim after lease expiry', async () => {
    const task = {
      id: '1',
      status: 'in_progress',
      claim: {
        owner: 'agent-1',
        token: 'old-token',
        leasedUntil: new Date(Date.now() - 1000).toISOString()  // Expired
      }
    };
    
    // Simulate lease expiry
    mockTimeAdvance(2 * 60 * 1000);  // Fast-forward 2 min
    
    // Agent 2 can reclaim
    const result = await claimTask({ 
      taskId: '1', 
      agentName: 'agent-2' 
    });
    expect(result.ok).toBe(true);
    expect(result.claimToken).toBeDefined();
  });
});
```

### Integration Tests
```typescript
describe('Task Dependencies', () => {
  it('blocks tasks until dependencies complete', async () => {
    // Create dependent task
    const task2 = {
      id: '2',
      status: 'pending',
      blockedBy: ['1']
    };
    
    // Try to claim while blocked
    const result = await claimTask({ 
      taskId: '2', 
      agentName: 'executor' 
    });
    expect(result.ok).toBe(false);
    expect(result.error).toBe('blocked_dependency');
    
    // Mark task 1 as completed
    await completeTask({ 
      taskId: '1', 
      agent: 'executor',
      claimToken: 'valid-token'
    });
    
    // Now task 2 can be claimed
    const result2 = await claimTask({ 
      taskId: '2', 
      agentName: 'executor' 
    });
    expect(result2.ok).toBe(true);
  });
});
```

---

## 11. Deployment Checklist

- [ ] Extend task model with claim, version, blockedBy, dependsOn
- [ ] Implement claimTask() with optimistic locking
- [ ] Implement checkTaskReadiness() for dependency resolution
- [ ] Add lease watcher for expiry handling
- [ ] Update TaskUpdate hook to validate claims
- [ ] Add completeTask() with dependent task notifications
- [ ] Implement nudge system (idle detection)
- [ ] Add unit tests for claiming logic
- [ ] Add integration tests for dependencies
- [ ] Update documentation
- [ ] Deploy to staging
- [ ] Run smoke tests with 3-5 agents
- [ ] Monitor for lease conflicts

---

## References

- oh-my-codex task claiming: `/tmp/oh-my-codex/src/team/state/tasks.ts:56-113`
- oh-my-codex phase machine: `/tmp/oh-my-codex/src/team/orchestrator.ts`
- Full analysis: `docs/RESEARCH_omx_architecture.md`

