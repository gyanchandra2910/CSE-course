#!/usr/bin/env python3
"""Exp07: From Decode to Retirement. Gyan Chandra.
Portable educational cycle model. Runtime dependency: Python 3.9+ standard library.
"""
import argparse
import csv
import json
from collections import Counter, deque
from dataclasses import asdict, dataclass, field
from pathlib import Path
from tempfile import TemporaryDirectory


@dataclass
class Config:
    decode_width: int = 6
    allocate_width: int = 6
    retire_width: int = 4
    rob_size: int = 24
    prf_size: int = 32
    iq_size: int = 12
    lq_size: int = 6
    sq_size: int = 4
    checkpoint_size: int = 2
    architectural_registers: int = 24
    decode_buffer_size: int = 12
    issue_width: int = 6
    add_latency: int = 1
    mul_latency: int = 4
    load_latency: int = 20
    store_latency: int = 1
    branch_latency: int = 1
    redirect_delay: int = 2
    max_cycles: int = 10000

    def validate(self):
        for key, value in asdict(self).items():
            if not isinstance(value, int) or value < 1:
                raise ValueError(f'{key} must be a positive integer')
        if self.prf_size <= self.architectural_registers:
            raise ValueError('PRF must exceed the initially mapped architectural register count')


@dataclass
class Dynamic:
    uid: int
    pc: int
    instruction: dict
    decode: int
    allocate: int = -1
    execute: int = -1
    complete: int = -1
    retire: int = -1
    squash: int = -1
    rob_entry: int = -1
    physical_sources: list = field(default_factory=list)
    physical_destination: int = -1
    old_destination: int = -1
    old_reclaimed: int = -1
    result: object = None
    done: bool = False
    snapshot: object = None
    resolved: bool = False

    @property
    def op(self):
        return self.instruction['op']

    @property
    def sources(self):
        return self.instruction.get('src', [])

    @property
    def destination(self):
        return self.instruction.get('dst', -1)


def instruction_text(ins):
    op = ins['op']
    regs = ', '.join(f'R{x}' for x in ins.get('src', []))
    if op == 'LOAD':
        return f"LOAD R{ins['dst']}, [{ins['address']}]"
    if op == 'STORE':
        return f"STORE [{ins['address']}], {regs}"
    if op == 'BRANCH':
        return f"BRANCH {ins['target']} (pred={ins['predicted']}, actual={ins['actual']})"
    return f"{op} R{ins['dst']}, {regs}"


class Machine:
    """Order: complete/recover, retire/reclaim, issue, rename/allocate, decode.
    New allocations cannot issue until the next cycle. Latency L completes at issue+L.
    IQ releases at issue; ROB/LQ/SQ at retirement; checkpoints at resolution;
    old destinations at overwriter retirement; wrong-path destinations at squash.
    """
    def __init__(self, stream, config=None, name='custom'):
        self.config = config or Config()
        self.config.validate()
        self.name = name
        self.stream = stream
        self.program = stream['instructions']
        self.labels = {ins['label']: i for i, ins in enumerate(self.program) if 'label' in ins}
        self.labels['END'] = len(self.program)
        self._validate_stream()
        self.rat = list(range(self.config.architectural_registers))
        self.committed = self.rat.copy()
        self.free = set(range(self.config.architectural_registers, self.config.prf_size))
        self.ready = [True] * self.config.prf_size
        self.values = [i + 1 for i in range(self.config.prf_size)]
        self.memory = dict(stream.get('memory', {}))
        self.rob = deque()
        self.rob_slots = set(range(self.config.rob_size))
        self.iq = set()
        self.lq = set()
        self.sq = set()
        self.checkpoints = set()
        self.buffer = deque()
        self.records = []
        self.pc = 0
        self.cycle = 0
        self.redirect_until = -1
        self.states = []
        self.events = []
        self.stalls = []
        self.recoveries = []
        self.reclaims = []
        self.invariant_checks = 0

    def _validate_stream(self):
        for ins in self.program:
            if ins['op'] not in ('ADD', 'MUL', 'LOAD', 'STORE', 'BRANCH'):
                raise ValueError(f"Unsupported instruction {ins['op']}")
            if ins['op'] in ('ADD', 'MUL', 'LOAD') and 'dst' not in ins:
                raise ValueError('Writer has no destination')
            if ins['op'] in ('ADD', 'MUL') and len(ins.get('src', [])) != 2:
                raise ValueError('Arithmetic requires two source registers')
            if ins['op'] == 'STORE' and len(ins.get('src', [])) != 1:
                raise ValueError('STORE requires one value source')
            for r in ins.get('src', []) + ([ins['dst']] if 'dst' in ins else []):
                if r < 0 or r >= self.config.architectural_registers:
                    raise ValueError(f'R{r} outside architectural register range')
            if ins['op'] == 'BRANCH' and ins['target'] not in self.labels:
                raise ValueError('Unknown branch target')

    def event(self, text):
        self.events.append(f'C{self.cycle:03}: {text}')

    def capacity(self):
        return {'ROB': self.config.rob_size, 'PRF': self.config.prf_size,
                'IQ': self.config.iq_size, 'LQ': self.config.lq_size,
                'SQ': self.config.sq_size, 'CHECKPOINT': self.config.checkpoint_size}

    def occupancy(self):
        return {'ROB': len(self.rob), 'PRF_FREE': len(self.free), 'IQ': len(self.iq),
                'LQ': len(self.lq), 'SQ': len(self.sq), 'CHECKPOINT': len(self.checkpoints)}

    def snapshot(self):
        return {'cycle': self.cycle, **self.occupancy(), 'ROB_IDS': list(self.rob),
                'IQ_IDS': sorted(self.iq), 'LQ_IDS': sorted(self.lq),
                'SQ_IDS': sorted(self.sq), 'CHECKPOINT_IDS': sorted(self.checkpoints),
                'RAT': self.rat.copy(), 'COMMITTED_RAT': self.committed.copy(),
                'FREE_REGISTERS': sorted(self.free), 'DECODE_BUFFER_IDS': list(self.buffer)}

    def get(self, uid):
        return self.records[uid]

    def blockers(self, ins):
        blockers = []
        if not self.rob_slots:
            blockers.append('ROB')
        if 'dst' in ins and not self.free:
            blockers.append('PRF')
        if len(self.iq) >= self.config.iq_size:
            blockers.append('IQ')
        if ins['op'] == 'LOAD' and len(self.lq) >= self.config.lq_size:
            blockers.append('LQ')
        if ins['op'] == 'STORE' and len(self.sq) >= self.config.sq_size:
            blockers.append('SQ')
        if ins['op'] == 'BRANCH' and len(self.checkpoints) >= self.config.checkpoint_size:
            blockers.append('CHECKPOINT')
        return blockers

    def stall_cause(self, blockers, blocked):
        head = self.get(self.rob[0]) if self.rob else None
        if head is None:
            head_reason = 'no older ROB instruction'
        elif not head.done:
            if head.execute >= 0:
                due = head.execute + self.latency(head)
                head_reason = f'D{head.uid} {head.op} is oldest and completes at C{due}'
            else:
                waiting = [p for p in head.physical_sources if not self.ready[p]]
                head_reason = (f'D{head.uid} {head.op} is oldest and waits for {waiting}' if waiting else
                               f'D{head.uid} {head.op} is oldest and has not issued yet; '
                               f'allocation C{head.allocate} permits issue from C{head.allocate+1}')
        else:
            head_reason = f'completed entries remain behind the retirement-width limit ({self.config.retire_width}/cycle)'
        causes = []
        for resource in blockers:
            if resource in ('ROB', 'PRF', 'LQ', 'SQ'):
                reason = {'ROB':'all ROB slots occupied until in-order retirement',
                          'PRF':'all speculative destination versions allocated; old mappings release at overwriter retirement',
                          'LQ':'all load entries occupied until retirement or squash',
                          'SQ':'all store entries occupied until retirement or squash'}[resource]
                causes.append(f'{resource} unavailable -> {reason} -> {head_reason}')
            elif resource == 'IQ':
                waiting = [self.get(uid) for uid in sorted(self.iq)]
                unavailable = sorted({p for r in waiting for p in r.physical_sources if not self.ready[p]})
                producers = [self.get(uid) for uid in self.rob if self.get(uid).physical_destination in unavailable]
                origin = ', '.join(f'D{r.uid} {r.op} (issue C{r.execute}, due C{r.execute+self.latency(r) if r.execute>=0 else "waiting"})' for r in producers)
                causes.append(f'IQ unavailable -> waiting instructions cannot issue; unready sources {unavailable} -> {origin or "issue width exhausted"}')
            else:
                pending = [self.get(uid) for uid in sorted(self.checkpoints)]
                detail = ', '.join(f'D{r.uid} sources {r.physical_sources}' for r in pending)
                producers = [self.get(uid) for uid in self.rob if self.get(uid).physical_destination in
                             {p for b in pending for p in b.physical_sources if not self.ready[p]}]
                origin = ', '.join(f'D{r.uid} {r.op}' for r in producers)
                causes.append(f'CHECKPOINT unavailable -> two or configured number of unresolved branches ({detail}) -> {origin or "branch resolution pending"}')
        return '; '.join(causes)

    def reclaim(self, physical, owner, reason):
        assert physical not in self.free, ('double free', physical, owner)
        self.free.add(physical)
        self.ready[physical] = True
        self.reclaims.append({'cycle': self.cycle, 'physical': physical, 'instruction': owner, 'reason': reason})
        self.event(f'reclaim P{physical} due to {reason}, D{owner}')

    def latency(self, r):
        return {'ADD':self.config.add_latency, 'MUL':self.config.mul_latency,
                'LOAD':self.config.load_latency, 'STORE':self.config.store_latency,
                'BRANCH':self.config.branch_latency}[r.op]

    def recover(self, branch):
        before = self.snapshot()
        younger = list(self.rob)[list(self.rob).index(branch.uid)+1:]
        for uid in reversed(younger):
            r = self.get(uid)
            r.squash = self.cycle
            self.iq.discard(uid)
            self.lq.discard(uid)
            self.sq.discard(uid)
            self.checkpoints.discard(uid)
            self.rob_slots.add(r.rob_entry)
            if r.physical_destination >= 0:
                self.reclaim(r.physical_destination, uid, 'wrong-path squash')
        self.rob = deque(uid for uid in self.rob if uid not in set(younger))
        decoded_only = list(self.buffer)
        for uid in decoded_only:
            self.get(uid).squash = self.cycle
        self.buffer.clear()
        self.rat = branch.snapshot.copy()
        self.checkpoints.discard(branch.uid)
        self.pc = self.labels[branch.instruction['target']] if branch.instruction['actual'] else branch.pc+1
        self.redirect_until = self.cycle + self.config.redirect_delay
        after = self.snapshot()
        self.recoveries.append({'cycle': self.cycle, 'branch': branch.uid,
                                'wrong_allocated': younger, 'wrong_decoded_only': decoded_only,
                                'correct_pc': self.pc, 'resume_decode_cycle': self.redirect_until,
                                'before': before, 'after': after})
        self.event(f'mispredict D{branch.uid}: squash {younger}; clear decoded {decoded_only}; '
                   f'restore RAT; redirect PC={self.pc}; decode resumes C{self.redirect_until}')
        return len(younger), len(decoded_only)

    def complete_phase(self):
        completed = 0
        squashed = 0
        decoded_squashed = 0
        for uid in list(self.rob):
            r = self.get(uid)
            if r.squash >= 0 or r.execute < 0 or r.done:
                continue
            if r.execute + self.latency(r) != self.cycle:
                continue
            r.complete = self.cycle
            r.done = True
            completed += 1
            if r.physical_destination >= 0:
                self.values[r.physical_destination] = r.result
                self.ready[r.physical_destination] = True
            self.event(f'complete D{uid} {r.op}')
            if r.op == 'BRANCH':
                r.resolved = True
                if r.instruction['predicted'] != r.instruction['actual']:
                    s, ds = self.recover(r)
                    squashed += s
                    decoded_squashed += ds
                    break
                self.checkpoints.discard(uid)
                self.event(f'branch D{uid} prediction correct; checkpoint released')
        return completed, squashed, decoded_squashed

    def retire_phase(self):
        retired = 0
        for _ in range(self.config.retire_width):
            if not self.rob or not self.get(self.rob[0]).done:
                break
            uid = self.rob.popleft()
            r = self.get(uid)
            assert r.squash < 0
            r.retire = self.cycle
            self.rob_slots.add(r.rob_entry)
            if r.physical_destination >= 0:
                self.committed[r.destination] = r.physical_destination
                self.reclaim(r.old_destination, uid, 'overwriter retired')
                r.old_reclaimed = self.cycle
            if r.op == 'STORE':
                self.memory[r.instruction['address']] = r.result
            self.lq.discard(uid)
            self.sq.discard(uid)
            self.event(f'retire D{uid} {r.op}; release ROB{r.rob_entry}')
            retired += 1
        return retired

    def issue_phase(self):
        issued = 0
        for uid in sorted(self.iq):
            r = self.get(uid)
            if not all(self.ready[p] for p in r.physical_sources):
                continue
            # Addresses are explicit in this lab. Forward the newest older store
            # value, or wait for that store's value instead of reading stale memory.
            older_stores = [self.get(x) for x in self.rob if x < uid and
                            self.get(x).op == 'STORE' and r.op == 'LOAD' and
                            self.get(x).instruction['address'] == r.instruction['address']]
            if older_stores and older_stores[-1].execute < 0:
                continue
            r.execute = self.cycle
            source_values = [self.values[p] for p in r.physical_sources]
            if r.op == 'ADD':
                r.result = source_values[0] + source_values[1]
            elif r.op == 'MUL':
                r.result = source_values[0] * source_values[1]
            elif r.op == 'LOAD':
                r.result = older_stores[-1].result if older_stores else self.memory.get(r.instruction['address'], 0)
            elif r.op == 'STORE':
                r.result = source_values[0]
            self.iq.remove(uid)
            self.event(f'issue D{uid} {r.op}; due C{self.cycle+self.latency(r)}')
            issued += 1
            if issued == self.config.issue_width:
                break
        return issued

    def allocate_phase(self):
        allocated = 0
        blockers = []
        blocked_uid = -1
        cause = ''
        for _ in range(self.config.allocate_width):
            if not self.buffer:
                break
            uid = self.buffer[0]
            r = self.get(uid)
            blockers = self.blockers(r.instruction)
            if blockers:
                blocked_uid = uid
                cause = self.stall_cause(blockers, r)
                self.stalls.append({'cycle':self.cycle, 'instruction':uid, 'static_pc':r.pc,
                                    'blocking_resources':blockers, **self.occupancy(), 'cause':cause})
                self.event(f'allocation stalled D{uid}: {"+".join(blockers)}; {cause}')
                break
            self.buffer.popleft()
            r.allocate = self.cycle
            r.physical_sources = [self.rat[s] for s in r.sources]
            r.rob_entry = min(self.rob_slots)
            self.rob_slots.remove(r.rob_entry)
            if r.destination >= 0:
                r.old_destination = self.rat[r.destination]
                r.physical_destination = min(self.free)
                self.free.remove(r.physical_destination)
                self.ready[r.physical_destination] = False
                self.rat[r.destination] = r.physical_destination
            if r.op == 'BRANCH':
                r.snapshot = self.rat.copy()
                self.checkpoints.add(uid)
            if r.op == 'LOAD':
                self.lq.add(uid)
            if r.op == 'STORE':
                self.sq.add(uid)
            self.iq.add(uid)
            self.rob.append(uid)
            self.event(f'allocate D{uid} I{r.pc} {instruction_text(r.instruction)}; '
                       f'src={r.physical_sources}; dst=P{r.physical_destination}; old=P{r.old_destination}; ROB{r.rob_entry}')
            allocated += 1
        return allocated, blockers, blocked_uid, cause

    def decode_phase(self):
        decoded = 0
        if self.cycle < self.redirect_until:
            return decoded, 'REDIRECT_RECOVERY'
        for _ in range(self.config.decode_width):
            if self.pc >= len(self.program):
                break
            if len(self.buffer) >= self.config.decode_buffer_size:
                break
            ins = self.program[self.pc]
            uid = len(self.records)
            r = Dynamic(uid, self.pc, ins, self.cycle)
            self.records.append(r)
            self.buffer.append(uid)
            self.event(f'decode D{uid} I{self.pc} {instruction_text(ins)}')
            self.pc = self.labels[ins['target']] if ins['op'] == 'BRANCH' and ins['predicted'] else self.pc+1
            decoded += 1
        reason = 'DECODE_BUFFER_FULL' if self.pc < len(self.program) and len(self.buffer) >= self.config.decode_buffer_size else ''
        return decoded, reason

    def check_invariants(self):
        c = self.config
        assert len(self.rob) <= c.rob_size
        assert len(self.rob_slots) + len(self.rob) == c.rob_size
        assert len({self.get(uid).rob_entry for uid in self.rob}) == len(self.rob)
        assert len(self.iq) <= c.iq_size and len(self.lq) <= c.lq_size and len(self.sq) <= c.sq_size
        assert len(self.checkpoints) <= c.checkpoint_size
        assert len(self.buffer) <= c.decode_buffer_size
        active = set(self.rob)
        assert self.iq <= active and self.lq <= active and self.sq <= active and self.checkpoints <= active
        assert all(self.get(u).execute < 0 for u in self.iq)
        assert all(self.get(u).op == 'LOAD' for u in self.lq)
        assert all(self.get(u).op == 'STORE' for u in self.sq)
        assert all(self.get(u).op == 'BRANCH' and not self.get(u).resolved for u in self.checkpoints)
        live = set(self.rat) | set(self.committed)
        for uid in self.rob:
            r = self.get(uid)
            live.update(r.physical_sources)
            if r.physical_destination >= 0:
                live.add(r.physical_destination)
                live.add(r.old_destination)
            if uid in self.checkpoints:
                live.update(r.snapshot)
            assert r.retire < 0 and r.squash < 0
        assert not live & self.free, ('live register freed', live & self.free)
        assert live | self.free == set(range(c.prf_size)), ('leaked register', set(range(c.prf_size))-(live|self.free))
        assert len(set(self.rat)) == len(self.rat)
        assert len(set(self.committed)) == len(self.committed)
        assert all(self.get(u).allocate < 0 and self.get(u).squash < 0 for u in self.buffer)
        self.invariant_checks += 1

    def run(self):
        while self.pc < len(self.program) or self.buffer or self.rob:
            if self.cycle >= self.config.max_cycles:
                raise RuntimeError('Model did not drain: deadlock or insufficient max_cycles')
            completed, squashed, decoded_squashed = self.complete_phase()
            completed_before_retire = sum(self.get(uid).done for uid in self.rob)
            retired = self.retire_phase()
            issued = self.issue_phase()
            allocated, blockers, blocked_uid, cause = self.allocate_phase()
            decoded, frontend_reason = self.decode_phase()
            done_waiting = sum(self.get(uid).done for uid in self.rob)
            head = self.get(self.rob[0]) if self.rob else None
            self.states.append({'cycle':self.cycle, **self.occupancy(), 'decode_buffer':len(self.buffer),
                                'decoded':decoded, 'allocated':allocated, 'issued':issued, 'completed':completed,
                                'retired':retired, 'squashed':squashed, 'decoded_squashed':decoded_squashed,
                                'allocation_stalled':bool(blockers), 'blocking_resources':'+'.join(blockers),
                                'blocked_uid':blocked_uid, 'stall_cause':cause,
                                'frontend_reason':frontend_reason, 'completed_in_rob':done_waiting,
                                'completed_before_retire':completed_before_retire,
                                'rob_head':head.uid if head else -1, 'head_op':head.op if head else '',
                                'head_completed':head.done if head else False,
                                'rat':' '.join(f'R{i}=P{p}' for i,p in enumerate(self.rat))})
            self.check_invariants()
            self.cycle += 1
        assert len(self.free) == self.config.prf_size-self.config.architectural_registers
        regs = [self.values[p] for p in self.committed]
        expected_regs, expected_memory, expected_retired = sequential_reference(self.stream, self.config.architectural_registers)
        assert regs == expected_regs, ('architectural state mismatch', self.name, regs, expected_regs)
        assert self.memory == expected_memory, ('memory mismatch', self.name)
        assert sum(r.retire >= 0 for r in self.records) == expected_retired
        self.final_registers = regs
        self.reference_pass = True
        return self

    def summary(self):
        count = Counter(x['blocking_resources'] for x in self.states if x['allocation_stalled'])
        first = self.stalls[0] if self.stalls else {}
        return {'name':self.name, 'cycles':self.cycle, 'retired':sum(r.retire>=0 for r in self.records),
                'ipc':sum(r.retire>=0 for r in self.records)/self.cycle,
                'allocated':sum(r.allocate>=0 for r in self.records),
                'squashed_allocated':sum(r.allocate>=0 and r.squash>=0 for r in self.records),
                'allocation_stall_cycles':sum(x['allocation_stalled'] for x in self.states),
                'frontend_full_cycles':sum(x['frontend_reason']=='DECODE_BUFFER_FULL' for x in self.states),
                'frontend_stall_cycles':sum(x['frontend_reason']=='DECODE_BUFFER_FULL' and x['decoded']==0 for x in self.states),
                'first_frontend_stop_cycle':next((x['cycle'] for x in self.states if x['frontend_reason']=='DECODE_BUFFER_FULL' and x['decoded']==0),-1),
                'first_stall_cycle':first.get('cycle',-1),
                'first_blocking_resources':'+'.join(first.get('blocking_resources',[])),
                'max_rob':max(x['ROB'] for x in self.states),
                'max_completed_in_rob':max(x['completed_in_rob'] for x in self.states),
                'min_free_prf':min(x['PRF_FREE'] for x in self.states),
                'max_iq':max(x['IQ'] for x in self.states),
                'max_lq':max(x['LQ'] for x in self.states),
                'max_sq':max(x['SQ'] for x in self.states),
                'max_checkpoints':max(x['CHECKPOINT'] for x in self.states),
                'recoveries':len(self.recoveries), 'stall_counts':dict(count),
                'reference_pass':self.reference_pass, 'invariant_checks':self.invariant_checks,
                'config':asdict(self.config)}

    def write(self, out):
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        save_json(out/'input_stream.json', self.stream)
        save_json(out/'config.json', asdict(self.config))
        save_json(out/'summary.json', self.summary())
        save_json(out/'recoveries.json', self.recoveries)
        save_json(out/'final_state.json', {'architectural_registers':self.final_registers,
                  'memory':self.memory, 'RAT':self.rat, 'free_physical':sorted(self.free)})
        save_csv(out/'cycle_state.csv', self.states)
        instruction_rows=[]
        for r in self.records:
            instruction_rows.append({'dynamic_id':r.uid,'static_pc':r.pc,'instruction':instruction_text(r.instruction),
                 'op':r.op, 'architectural_sources':','.join(f'R{x}' for x in r.sources),
                 'architectural_destination':f'R{r.destination}' if r.destination>=0 else '',
                 'physical_sources':','.join(f'P{x}' for x in r.physical_sources),
                 'physical_destination':f'P{r.physical_destination}' if r.physical_destination>=0 else '',
                 'old_destination':f'P{r.old_destination}' if r.old_destination>=0 else '',
                 'ROB_entry':r.rob_entry, 'decode_cycle':r.decode, 'allocation_cycle':r.allocate,
                 'execution_cycle':r.execute,'completion_cycle':r.complete,'retirement_cycle':r.retire,
                 'squash_cycle':r.squash,'old_destination_reclaim_cycle':r.old_reclaimed})
        save_csv(out/'instruction_lifecycle.csv', instruction_rows)
        save_csv(out/'allocation_stalls.csv', self.stalls)
        save_csv(out/'register_reclaims.csv', self.reclaims)
        text='\n'.join(self.events)+'\n'
        (out/'execution_log.txt').write_text(text,encoding='utf-8')
        lines=[f'I{i:02}: {instruction_text(ins)}'+(f"  label={ins['label']}" if 'label' in ins else '')
               for i,ins in enumerate(self.program)]
        (out/'instruction_stream.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')


def save_json(path, data):
    Path(path).write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')


def save_csv(path, rows):
    with Path(path).open('w',newline='',encoding='utf-8') as f:
        if not rows:
            f.write('no_events\n')
            return
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k:json.dumps(v) if isinstance(v,(list,dict)) else v for k,v in row.items()})


def sequential_reference(stream, registers=24):
    """Separate in-order architectural interpreter, ignoring all speculative timing."""
    regs=list(range(1,registers+1))
    memory=dict(stream.get('memory',{}))
    program=stream['instructions']
    labels={ins['label']:i for i,ins in enumerate(program) if 'label' in ins}
    labels['END']=len(program)
    pc=0
    retired=0
    while pc<len(program):
        retired+=1
        if retired>100000:
            raise ValueError('Reference stream does not terminate')
        ins=program[pc]
        src=[regs[r] for r in ins.get('src',[])]
        op=ins['op']
        if op=='ADD': regs[ins['dst']]=src[0]+src[1]
        elif op=='MUL': regs[ins['dst']]=src[0]*src[1]
        elif op=='LOAD': regs[ins['dst']]=memory.get(ins['address'],0)
        elif op=='STORE': memory[ins['address']]=src[0]
        elif op=='BRANCH' and ins['actual']:
            pc=labels[ins['target']]
            continue
        pc+=1
    return regs,memory,retired


def alu(op,dst,a,b,**kw):
    return {'op':op,'dst':dst,'src':[a,b],**kw}


def load(dst,address,**kw):
    return {'op':'LOAD','dst':dst,'address':address,**kw}


def store(src,address,**kw):
    return {'op':'STORE','src':[src],'address':address,**kw}


def branch(target,predicted=False,actual=False,src=None,**kw):
    return {'op':'BRANCH','target':target,'predicted':predicted,'actual':actual,'src':src or [],**kw}


def workloads():
    rename=[alu('ADD',1,20,21),alu('ADD',2,22,23),alu('MUL',4,1,2),
            alu('ADD',1,5,6),alu('ADD',8,1,9),alu('ADD',2,10,11)]
    for _ in range(5):
        rename.extend([alu('ADD',1,20,21),alu('MUL',4,1,2),alu('ADD',2,22,23),alu('ADD',8,1,2)])
    ll=[load(1,'A')]+[alu('MUL' if i%9==0 else 'ADD',2+i%8,20,21) for i in range(79)]
    return {
       'rename':{'instructions':rename},
       'load_queue':{'instructions':[load(1+i%7,f'A{i}') for i in range(14)],'memory':{f'A{i}':100+i for i in range(14)}},
       'store_queue':{'instructions':[load(1,'A')]+[store(1,f'S{i}') for i in range(12)],'memory':{'A':100}},
       'checkpoint':{'instructions':[load(1,'A')]+[branch('END',src=[1]) for _ in range(8)],'memory':{'A':100}},
       'long_latency':{'instructions':ll,'memory':{'A':100}},
       'lifetime_A':{'instructions':[alu('ADD',1,2,3),alu('ADD',1,4,5),alu('ADD',6,1,7)]},
       'lifetime_B':{'instructions':[alu('ADD',1,2,3),alu('MUL',8,1,9),alu('ADD',1,4,5),alu('ADD',6,1,7)]},
       'branch_recovery':{'instructions':[
           alu('ADD',1,2,3),alu('ADD',4,5,6),branch('WRONG',True,False,[1,4]),
           alu('ADD',7,1,8),alu('ADD',9,4,10),alu('MUL',11,7,12),alu('ADD',13,14,15),branch('END',True,True),
           load(15,'A',label='WRONG'),store(1,'W'),alu('MUL',11,1,12),
           alu('ADD',7,1,8),alu('ADD',9,4,10),alu('ADD',13,14,15),branch('END',False,False,[15]),alu('ADD',16,17,18)],
           'memory':{'A':100,'W':777}},
       'own_iq':{'instructions':[load(1,'A')]+[alu('ADD',2,1,3) for _ in range(30)],'memory':{'A':100}},
       'retire_pressure':{'instructions':[load(1,'A')]+[alu('ADD',2+i%8,20,21) for i in range(95)],'memory':{'A':100}},
    }


def experiment_specs():
    return [
      ('I1_rename','rename',{}),
      ('I2_load_queue','load_queue',{}),
      ('I2_store_queue','store_queue',{}),
      ('I2_checkpoint','checkpoint',{}),
      ('I3_long_latency','long_latency',{}),
      ('I4_retire4','retire_pressure',{}),
      ('I4_retire2','retire_pressure',{'retire_width':2}),
      ('I5_rob24','long_latency',{'rob_size':24}),
      ('I5_rob48','long_latency',{'rob_size':48}),
      ('I5_rob96','long_latency',{'rob_size':96}),
      ('I5_prf32','long_latency',{'prf_size':32}),
      ('I5_prf48','long_latency',{'prf_size':48}),
      ('I5_prf64','long_latency',{'prf_size':64}),
      ('I6_lifetime_A','lifetime_A',{}),
      ('I6_lifetime_B','lifetime_B',{}),
      ('I7_branch_recovery','branch_recovery',{}),
      ('I8_own_IQ','own_iq',{'prf_size':64}),
      ('I8_control_PRF32','own_iq',{}),
    ]


def run_all(out):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    builtins=workloads()
    predictions={
        'I5_rob24':'PRF: 24 initial mappings leave eight spare versions; ROB enlargement cannot reclaim them.',
        'I5_rob48':'PRF: unchanged PRF should remain the first limit despite 48 ROB slots.',
        'I5_rob96':'PRF: unchanged PRF should remain the first limit despite 96 ROB slots.',
        'I5_prf32':'PRF: eight spare versions will fill while the oldest load prevents retirement.',
        'I5_prf48':'ROB and PRF together: 24 spare destinations equal 24 ROB slots for this all-writing stream.',
        'I5_prf64':'ROB: 40 spare destinations exceed the 24 ROB entries.',
        'I8_own_IQ':'IQ: with PRF64, one older load leaves many dependent ADDs waiting in the 12-entry IQ.',
        'I8_falsifier':'The prediction is false if the first stall has IQ below 12, or if ROB, PRF, LQ, SQ or checkpoints block first.',
        'I8_control_PRF32':'PRF: eight spare versions should mask the 12-entry IQ limit.',
    }
    save_json(out/'predictions_before_final_suite.json',predictions)
    all_results=[]
    for name,work,override in experiment_specs():
        machine=Machine(builtins[work],Config(**override),name).run()
        machine.write(out/name)
        result=machine.summary()
        all_results.append(result)
        print(f"{name:22} cycles={result['cycles']:3} retired={result['retired']:3} "
              f"IPC={result['ipc']:.3f} stalls={result['allocation_stall_cycles']:3} "
              f"first={result['first_blocking_resources'] or 'none'}@{result['first_stall_cycle']} reference=PASS")
    save_json(out/'all_summaries.json',all_results)
    save_csv(out/'experiment_summary.csv',[{k:v for k,v in x.items() if k not in ('config','stall_counts')} for x in all_results])
    print(f'ALL {len(all_results)} EXPERIMENTS COMPLETED; architectural reference and per-cycle invariants PASS')
    return all_results


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-dir',default='exp07_results')
    p.add_argument('--input',type=Path,help='Custom JSON instruction stream')
    p.add_argument('--rob',type=int,default=24)
    p.add_argument('--prf',type=int,default=32)
    p.add_argument('--retire-width',type=int,default=4)
    p.add_argument('--self-test',action='store_true',help='Run the built-in experiments in a temporary directory')
    args=p.parse_args()
    if args.self_test:
        with TemporaryDirectory(prefix='exp07-self-test-') as output:
            run_all(output)
    elif args.input:
        stream=json.loads(args.input.read_text(encoding='utf-8'))
        m=Machine(stream,Config(rob_size=args.rob,prf_size=args.prf,retire_width=args.retire_width)).run()
        m.write(args.output_dir)
        print(json.dumps(m.summary(),indent=2))
    else:
        run_all(args.output_dir)


if __name__=='__main__':
    main()
