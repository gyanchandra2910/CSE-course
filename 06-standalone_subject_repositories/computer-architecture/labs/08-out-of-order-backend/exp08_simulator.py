#!/usr/bin/env python3
"""Exp08: When Ready Is Not Enough. Gyan Chandra.
One-file Python 3.9+ cycle-level backend model. Standard library only.
Default: run every experiment. --qa: run three independent verification passes.
"""
import argparse
import csv
import json
import random
import tempfile
import unittest
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path

COUNTS = {'ALU':3, 'IMUL':1, 'FP_ADD':2, 'FP_MUL':2, 'LOAD_AGU':2,
          'STORE_ADDR':1, 'STORE_DATA':1, 'BRANCH':1}
CLASSES = {'ADD':['ALU'], 'SUB':['ALU'], 'AND':['ALU'], 'OR':['ALU'], 'XOR':['ALU'],
           'IMUL':['IMUL'], 'FADD':['FP_ADD'], 'VADD':['FP_ADD'],
           'FMUL':['FP_MUL'], 'VMUL':['FP_MUL'], 'LOAD':['LOAD_AGU'],
           'STORE':['STORE_ADDR','STORE_DATA'], 'BRANCH':['BRANCH']}
LATENCIES = {'ALU':1, 'IMUL':4, 'FP_ADD':3, 'FP_MUL':4,
             'LOAD_AGU':5, 'STORE_ADDR':1, 'STORE_DATA':1, 'BRANCH':1}


@dataclass
class Config:
    dispatch_width: int = 6
    scheduler_capacity: int = 24
    issue_width: int = 6
    wakeup_width: int = 6
    resources: dict = field(default_factory=lambda: COUNTS.copy())
    pipelined: bool = True
    max_cycles: int = 10000

    def validate(self):
        for n in ('dispatch_width','scheduler_capacity','issue_width','wakeup_width','max_cycles'):
            if type(getattr(self,n)) is not int or getattr(self,n) < 1:
                raise ValueError(n + ' must be a positive integer')
        if set(self.resources) != set(COUNTS) or any(type(v) is not int or v < 1 for v in self.resources.values()):
            raise ValueError('Supply positive counts for every execution-resource class')
        if type(self.pipelined) is not bool: raise ValueError('pipelined must be true or false')


@dataclass
class Uop:
    uid: int
    ins: dict
    deps: list
    dispatch: int = -1
    slot: int = -1
    operand_ready: int = -1
    wake_ready: int = -1
    selected: int = -1
    issue: int = -1
    complete: int = -1
    awakened: list = field(default_factory=list)
    units: dict = field(default_factory=dict)

    @property
    def op(self): return self.ins['op']

    @property
    def resource(self): return CLASSES[self.op]

    @property
    def latency(self): return LATENCIES[self.resource[0]]


def instruction(op, dst=None, src=(), offset=0):
    d = {'op':op, 'src':list(src)}
    if dst is not None: d['dst'] = dst
    if op in ('LOAD','STORE'): d['offset'] = offset
    return d


def text_instruction(ins):
    op = ins['op']; src = ins.get('src',[])
    if op == 'LOAD': return f"LOAD {ins['dst']}, [{src[0]} + {ins.get('offset',0)}]"
    if op == 'STORE': return f"STORE [{src[0]} + {ins.get('offset',0)}], {src[1]}"
    if op == 'BRANCH': return 'BRANCH ' + ', '.join(src)
    return op + ' ' + ins['dst'] + ', ' + ', '.join(src)


def original_workload():
    # Exact 48-instruction stream in the assignment, including self-read R55.
    rows = [
        ('ADD','R20','R1','R2'), ('ADD','R21','R3','R4'), ('LOAD','R10','R20'), ('LOAD','R11','R21'),
        ('FMUL','F10','F2','F3'), ('FADD','F11','F4','F5'), ('ADD','R22','R20','R6'), ('IMUL','R23','R22','R7'),
        ('ADD','R24','R8','R9'), ('LOAD','R12','R24'), ('FMUL','F12','F10','F6'), ('FADD','F13','F11','F7'),
        ('ADD','R25','R22','R26'), ('LOAD','R14','R25'), ('IMUL','R27','R25','R28'), ('ADD','R29','R27','R30'),
        ('LOAD','R15','R29'), ('FMUL','F14','F12','F8'), ('FADD','F15','F13','F9'), ('ADD','R31','R15','R32'),
        ('LOAD','R16','R31'), ('IMUL','R33','R31','R34'), ('ADD','R35','R33','R36'), ('FADD','F16','F14','F15'),
        ('LOAD','R17','R35'), ('FMUL','F17','F16','F10'), ('ADD','R37','R35','R38'), ('LOAD','R18','R37'),
        ('FADD','F18','F17','F11'), ('IMUL','R39','R37','R40'), ('ADD','R41','R39','R42'), ('STORE',None,'R41','R18'),
        ('ADD','R43','R20','R44'), ('ADD','R45','R24','R46'), ('LOAD','R19','R43'), ('LOAD','R20','R45'),
        ('FMUL','F19','F18','F12'), ('FADD','F20','F19','F16'), ('ADD','R47','R43','R48'), ('IMUL','R49','R47','R50'),
        ('LOAD','R21','R49'), ('FADD','F21','F20','F17'), ('ADD','R51','R49','R52'), ('LOAD','R22','R51'),
        ('FMUL','F22','F21','F19'), ('ADD','R53','R51','R54'), ('STORE',None,'R53','R22'), ('ADD','R55','R55','R56')]
    return [instruction(row[0],row[1],row[2:]) for row in rows]


def dependency_versions():
    heavy = []; independent = []; last_int = None; last_fp = None
    for i, ins in enumerate(original_workload()[:24]):
        a = dict(ins); a['src'] = ins['src'].copy()
        fp = ins['op'].startswith('F')
        previous = last_fp if fp else last_int
        if previous: a['src'][0] = previous
        heavy.append(a)
        if fp: last_fp = a['dst']
        else: last_int = a['dst']
        dst = ('F' if fp else 'R') + str(100+i)
        src = ['F1','F2'] if fp else (['R1'] if ins['op']=='LOAD' else ['R1','R2'])
        independent.append(instruction(ins['op'],dst,src))
    return heavy, independent


def extended_workload(copies=3):
    """Independent instances of the complete kernel, not isolated tiny examples.
    Register names are disjoint per instance, preserving each original RAW graph.
    """
    result = []
    for b in range(copies):
        for ins in original_workload():
            d = dict(ins)
            d['src'] = [s + '_b' + str(b) for s in ins['src']]
            if 'dst' in ins: d['dst'] = ins['dst'] + '_b' + str(b)
            result.append(d)
    return result


def build_uops(stream):
    last = {}; records = []
    for i, ins in enumerate(stream):
        if ins.get('op') not in CLASSES: raise ValueError('Unknown operation')
        if ins['op'] in ('LOAD','STORE') and len(ins.get('src',[])) != (1 if ins['op']=='LOAD' else 2):
            raise ValueError('LOAD needs address; STORE needs address and data')
        if ins['op'] not in ('STORE','BRANCH') and 'dst' not in ins: raise ValueError('Missing destination')
        if ins['op'] not in ('STORE','BRANCH','LOAD') and len(ins.get('src',[]))!=2:
            raise ValueError('Arithmetic requires two source operands')
        deps = [last.get(s,-1) for s in ins.get('src',[])]
        records.append(Uop(i,ins,deps,awakened=[-1]*len(deps)))
        if 'dst' in ins: last[ins['dst']] = i
    return records


class Backend:
    """Cycle order: complete -> bandwidth-limited wakeup -> select -> issue -> dispatch.
    Scheduler entries release at issue. New dispatch first issues next cycle.
    Units are fully pipelined (II=1) by default; latency is not an initiation interval.
    STORE atomically reserves one address and one data slot, but one issue slot.
    """
    def __init__(self, stream, config=None, name='custom'):
        self.config = config or Config(); self.config.validate()
        self.name = name; self.stream = stream; self.uops = build_uops(stream)
        self.scheduler = set(); self.free_slots = set(range(self.config.scheduler_capacity))
        self.next_dispatch = 0; self.cycle = 0; self.states = []; self.waits = []
        self.wakeups = []; self.events = []; self.invariant_checks = 0
        self.next_accept = {k:[0]*n for k,n in self.config.resources.items()}

    def emit(self, event): self.events.append(f'C{self.cycle:03}: {event}')

    def physically_ready(self,u):
        return all(p < 0 or 0 <= self.uops[p].complete <= self.cycle for p in u.deps)

    def run(self):
        while self.next_dispatch < len(self.uops) or any(u.complete < 0 for u in self.uops):
            if self.cycle >= self.config.max_cycles: raise RuntimeError('Model did not drain')
            c = self.cycle
            completed = []
            for u in self.uops:
                if u.issue >= 0 and u.complete < 0 and u.issue + u.latency == c:
                    u.complete = c; completed.append(u.uid); self.emit(f'complete U{u.uid:02} {u.op}')
            # Credits count source operands, including both uses of the same producer.
            notifications = []
            for uid in sorted(self.scheduler):
                u = self.uops[uid]
                if self.physically_ready(u) and u.operand_ready < 0: u.operand_ready = c
                for j,p in enumerate(u.deps):
                    if u.awakened[j] < 0 and p >= 0 and self.uops[p].complete >= 0:
                        notifications.append((uid,j,p))
            wake = notifications[:self.config.wakeup_width]
            for uid,j,p in wake:
                self.uops[uid].awakened[j] = c
                e = {'cycle':c,'consumer':uid,'source_index':j,'producer':p,'producer_completion':self.uops[p].complete}
                self.wakeups.append(e); self.emit(f'wakeup U{uid:02} source {j} from U{p:02}')
            pre_ids = sorted(self.scheduler)
            ready = [uid for uid in pre_ids if self.physically_ready(self.uops[uid])]
            eligible = []
            for uid in pre_ids:
                u = self.uops[uid]
                if all(x >= 0 for x in u.awakened):
                    if u.wake_ready < 0: u.wake_ready = c
                    eligible.append(uid)
            available_before = {k:sum(t<=c for t in ts) for k,ts in self.next_accept.items()}
            available_units = {k:[i for i,t in enumerate(ts) if t<=c] for k,ts in self.next_accept.items()}
            used = {k:[] for k in COUNTS}; selected = []; assigned = {}; blocked = []
            for uid in ready:
                u = self.uops[uid]; causes = []
                if uid not in eligible:
                    causes = ['WAKEUP_BANDWIDTH']
                else:
                    if len(selected) >= self.config.issue_width: causes.append('ISSUE_WIDTH')
                    causes += [k for k in u.resource if not available_units[k]]
                if causes:
                    pending = [{'source_index':j,'producer':p,'completed':self.uops[p].complete}
                               for j,p in enumerate(u.deps) if u.awakened[j]<0]
                    detail = []
                    for reason in causes:
                        if reason == 'WAKEUP_BANDWIDTH':
                            detail.append(f'{len(wake)}/{self.config.wakeup_width} source notifications used; pending {pending}')
                        elif reason == 'ISSUE_WIDTH':
                            detail.append(f'{len(selected)}/{self.config.issue_width} issue slots reserved by {selected}')
                        else:
                            accepted = used[reason]
                            detail.append(f'{reason} compatible slots unavailable; earlier selected {accepted}; '
                                          f'unit next-accept cycles {self.next_accept[reason]}')
                    row = {'cycle':c,'uop':uid,'op':u.op,'required_resources':u.resource,
                           'causes':causes,'selected_before':selected.copy(),
                           'resource_users_before':{k:v.copy() for k,v in used.items()},
                           'available_before':available_before,'available_at_attempt':{k:len(v) for k,v in available_units.items()},
                           'issue_used_at_attempt':len(selected),'issue_width':self.config.issue_width,
                           'wakeup_used':len(wake),'wakeup_width':self.config.wakeup_width,
                           'pending_notifications':pending,'producer_dependencies':u.deps,
                           'reason':'; '.join(detail)}
                    blocked.append(row); self.waits.append(row)
                    self.emit(f'ready but unselected U{uid:02}: {row["reason"]}')
                    continue
                units = {}
                for k in u.resource:
                    units[k] = available_units[k].pop(0); used[k].append(uid)
                    self.next_accept[k][units[k]] = c+(1 if self.config.pipelined else u.latency)
                selected.append(uid); assigned[uid] = units
                u.selected = c; self.emit(f'select U{uid:02} using {units}')
            issued = []
            for uid in selected:
                u = self.uops[uid]; u.issue = c; u.units = assigned[uid]
                self.scheduler.remove(uid); self.free_slots.add(u.slot); issued.append(uid)
                self.emit(f'issue U{uid:02} {u.op}; completion due C{c+u.latency}')
            dispatched = []
            for _ in range(self.config.dispatch_width):
                if self.next_dispatch == len(self.uops) or not self.free_slots: break
                u = self.uops[self.next_dispatch]; u.dispatch = c
                u.slot = min(self.free_slots); self.free_slots.remove(u.slot); self.scheduler.add(u.uid)
                # Ready values read at dispatch need no scheduler notification.
                for j,p in enumerate(u.deps):
                    if p < 0 or self.uops[p].complete >= 0: u.awakened[j] = c
                if self.physically_ready(u): u.operand_ready = c
                if all(t >= 0 for t in u.awakened): u.wake_ready = c
                dispatched.append(u.uid); self.next_dispatch += 1
                self.emit(f'dispatch U{u.uid:02} {text_instruction(u.ins)}; producers={u.deps}; entry={u.slot}')
            inflight = [u.uid for u in self.uops if u.issue >= 0 and u.complete < 0]
            after_ready = [uid for uid in sorted(self.scheduler) if self.physically_ready(self.uops[uid])]
            self.states.append({'cycle':c,'scheduler_before_selection':pre_ids,'occupied_before_selection':len(pre_ids),
                 'ready_ids':ready,'eligible_ids':eligible,'waiting_ids':[x for x in pre_ids if x not in ready],
                 'selected_ids':selected,'issued_ids':issued,'ready_unselected':[r['uop'] for r in blocked],
                 'wakeup_used':len(wake),'wakeup_available':self.config.wakeup_width-len(wake),
                 'pending_notifications_after':len(notifications)-len(wake),
                 'issue_used':len(issued),'issue_remaining':self.config.issue_width-len(issued),
                 'resource_available_before':available_before,'resource_used':{k:len(v) for k,v in used.items()},
                 'resource_users':used,'resource_available_after_selection':{k:len(v) for k,v in available_units.items()},
                 'executing_ids':inflight,'completed_ids':completed,'dispatched_ids':dispatched,
                 'scheduler_end_ids':sorted(self.scheduler),'scheduler_occupancy_end':len(self.scheduler),
                 'ready_end':len(after_ready),'waiting_end':len(self.scheduler)-len(after_ready),
                 'dispatch_full':self.next_dispatch<len(self.uops) and not self.free_slots,
                 'dispatch_stalled':self.next_dispatch<len(self.uops) and not self.free_slots
                                    and len(dispatched)<self.config.dispatch_width})
            self.check_invariants(); self.cycle += 1
        return self

    def check_invariants(self):
        c = self.config; s = self.states[-1]
        assert len(self.scheduler) <= c.scheduler_capacity
        assert len(self.free_slots)+len(self.scheduler) == c.scheduler_capacity
        assert len({self.uops[x].slot for x in self.scheduler}) == len(self.scheduler)
        assert len(s['issued_ids']) <= c.issue_width and len(s['dispatched_ids']) <= c.dispatch_width
        assert s['wakeup_used'] <= c.wakeup_width
        assert s['selected_ids'] == s['issued_ids']
        assert all(s['resource_used'][k] <= c.resources[k] for k in COUNTS)
        for uid in s['issued_ids']:
            u = self.uops[uid]
            assert u.dispatch < u.issue and all(t>=0 for t in u.awakened)
            assert self.physically_ready(u) and u.operand_ready <= u.issue
        assert all(self.uops[x].issue < 0 for x in self.scheduler)
        self.invariant_checks += 1

    def summary(self):
        c = self.config
        blocked = Counter(reason for w in self.waits for reason in w['causes'])
        demand = Counter(k for u in self.uops for k in u.resource)
        selection_cycles = sum(bool(s['scheduler_before_selection']) for s in self.states)
        return {'name':self.name,'uops':len(self.uops),'cycles':self.cycle,
                'last_completion_cycle':max((u.complete for u in self.uops),default=-1),
                'throughput_uops_per_cycle':len(self.uops)/self.cycle if self.cycle else 0,
                'peak_scheduler':max((s['scheduler_occupancy_end'] for s in self.states),default=0),
                'peak_ready':max((len(s['ready_ids']) for s in self.states),default=0),
                'average_ready':sum(len(s['ready_ids']) for s in self.states)/self.cycle if self.cycle else 0,
                'dispatch_stall_cycles':sum(s['dispatch_stalled'] for s in self.states),
                'dispatch_full_cycles':sum(s['dispatch_full'] for s in self.states),
                'ready_unselected_uop_cycles':len(self.waits),'blocker_uop_cycles':dict(blocked),
                'total_wakeup_notifications':len(self.wakeups),
                'wakeup_backlog_cycles':sum(s['pending_notifications_after']>0 for s in self.states),
                'selection_cycles':selection_cycles,
                'resource_demand':dict(demand),
                'resource_acceptance_utilization':{k:demand[k]/(self.cycle*c.resources[k]) if self.cycle else 0 for k in COUNTS},
                'issue_utilization':len(self.uops)/(self.cycle*c.issue_width) if self.cycle else 0,
                'invariant_checks':self.invariant_checks,'config':asdict(self.config)}

    def write(self, folder):
        folder = Path(folder); folder.mkdir(parents=True,exist_ok=True)
        write_json(folder/'input_stream.json',{'instructions':self.stream})
        write_json(folder/'config.json',asdict(self.config)); write_json(folder/'summary.json',self.summary())
        write_json(folder/'cycle_trace.json',self.states); write_csv(folder/'cycle_trace.csv',self.states)
        write_csv(folder/'ready_unselected_cases.csv',self.waits); write_json(folder/'ready_unselected_cases.json',self.waits)
        write_csv(folder/'wakeup_trace.csv',self.wakeups)
        lifecycle = [{'uop':u.uid,'instruction':text_instruction(u.ins),'op':u.op,
              'sources':u.ins.get('src',[]),'destination':u.ins.get('dst',''), 'producer_dependencies':u.deps,
              'scheduler_entry':u.slot,'required_resources':u.resource,'dispatch_cycle':u.dispatch,
              'operand_ready_cycle':u.operand_ready,'wakeup_ready_cycle':u.wake_ready,
              'source_wakeup_cycles':u.awakened,'selection_cycle':u.selected,'issue_cycle':u.issue,
              'completion_cycle':u.complete,'latency':u.latency,'units':u.units} for u in self.uops]
        write_csv(folder/'uop_lifecycle.csv',lifecycle); write_json(folder/'uop_lifecycle.json',lifecycle)
        (folder/'execution_log.txt').write_text('\n'.join(self.events)+'\n',encoding='utf-8')
        (folder/'instruction_stream.txt').write_text('\n'.join(f'U{i:02} '+text_instruction(x) for i,x in enumerate(self.stream))+'\n',encoding='utf-8')


def write_json(path,data): Path(path).write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')


def write_csv(path,data):
    with Path(path).open('w',newline='',encoding='utf-8') as f:
        if not data: f.write('no_events\n'); return
        writer = csv.DictWriter(f,fieldnames=list(data[0])); writer.writeheader()
        for row in data: writer.writerow({k:json.dumps(v) if isinstance(v,(list,dict)) else v for k,v in row.items()})


def resource_change(resource, count):
    d = COUNTS.copy(); d[resource] = count
    return {'resources':d}


def specs():
    a,b = dependency_versions(); original = original_workload(); extended = extended_workload()
    result = [('original_baseline',original,{}),('dependency_A24',a,{}),('dependency_B24',b,{}),
       ('original_sched12',original,{'scheduler_capacity':12}),('original_sched48',original,{'scheduler_capacity':48}),
       ('original_bandwidth3_3',original,{'issue_width':3,'wakeup_width':3}),
       ('original_issue3_only',original,{'issue_width':3}),('original_wakeup3_only',original,{'wakeup_width':3})]
    for prefix,stream in [('original',original),('extended144',extended)]:
        if prefix!='original':
            result += [(prefix+'_baseline',stream,{}),(prefix+'_sched48',stream,{'scheduler_capacity':48})]
        for suffix,override in [('ALU4',resource_change('ALU',4)),('IMUL2',resource_change('IMUL',2)),
                                ('LOAD3',resource_change('LOAD_AGU',3)),('issue8',{'issue_width':8})]:
            result.append((prefix+'_'+suffix,stream,override))
    result.append(('extended144_wakeup12',extended,{'wakeup_width':12}))
    result.append(('extended144_sched12',extended,{'scheduler_capacity':12}))
    # Initiation interval is unspecified in the handout; make its effect explicit.
    result.append(('original_nonpipelined_sensitivity',original,{'pipelined':False}))
    counter = [instruction('IMUL','R60',['R60','R2']) for _ in range(12)]
    result += [('counter_serial12_sched24',counter,{}),
               ('counter_serial12_sched48',counter,{'scheduler_capacity':48})]
    return result


def predictions():
    return {
      'original_baseline':'The serial FP multiply/add path may dominate total completion even while integer and load units are idle.',
      'dependency_A24':'Stronger RAW chains should reduce the ready set and leave otherwise usable execution slots idle.',
      'dependency_B24':'Independent versions should supply more ready work; six-wide dispatch/issue and resource compatibility can then matter.',
      'original_sched12':'Smaller lookahead can delay independent FP work; expect more scheduler-full cycles.',
      'original_sched48':'More lookahead may admit late independent ADD work, but true integer/FP chains still limit the finish.',
      'original_bandwidth3_3':'Lower issue and wakeup bandwidth can delay ready work; dependent tails may still dominate.',
      'original_issue3_only':'Isolates the selection/issue width limit from wakeup bandwidth.',
      'original_wakeup3_only':'Isolates delayed operand notifications from issue slots.',
      'original_ALU4':'May relieve coincident integer ADD waves; cannot shorten a latency-bound chain.',
      'original_IMUL2':'May relieve coincident ready IMULs; cannot shorten the four-cycle multiply latency.',
      'original_LOAD3':'May relieve load bursts; cannot reduce the five-cycle load latency.',
      'original_issue8':'May help mixed bursts only if wakeup and compatible resources supply eight candidates.',
      'extended144_baseline':'Overlapped complete kernel instances may expose resource contention hidden by the single-instance dependency gaps.',
      'extended144_sched48':'Larger window should expose more cross-instance independent work; class-specific slots or wakeup may then limit.',
      'extended144_ALU4':'More ALU acceptance may reduce integer bursts if four ready integer operations coexist.',
      'extended144_IMUL2':'Two multiplier slots may reduce bursts from separate instances; FP/load chains may take over.',
      'extended144_LOAD3':'Three load slots may drain multiple address-ready waves faster.',
      'extended144_issue8':'More issue slots may improve mixed bursts but dispatch remains six-wide.',
      'extended144_wakeup12':'Larger fanout notification capacity can remove delayed scheduler recognition; units may still block ready work.',
      'extended144_sched12':'A smaller window should restrict overlap between full kernel instances and increase dispatch stalls.',
      'original_nonpipelined_sensitivity':'If units cannot accept another operation until completion, compatibility conflicts should increase.',
      'counter_serial12_sched24':'One true RAW multiply chain supplies at most one executable uop. Four-cycle latency dominates.',
      'counter_serial12_sched48':'Proposed scheduler enlargement should not help the same serial chain; it already fits the baseline window.'}


def run_all(out):
    out = Path(out); out.mkdir(parents=True,exist_ok=True)
    write_json(out/'predictions_before_controlled_suite.json',predictions())
    results = []
    for name,stream,override in specs():
        m = Backend(stream,Config(**override),name).run(); m.write(out/name); s = m.summary(); results.append(s)
        print(f'{name:26} uops={s["uops"]:3} cycles={s["cycles"]:3} peak_sched={s["peak_scheduler"]:2} '
              f'ready_wait={s["ready_unselected_uop_cycles"]:3} blockers={s["blocker_uop_cycles"]}')
    write_json(out/'all_summaries.json',results)
    write_csv(out/'experiment_summary.csv',[{k:v for k,v in s.items() if k!='config'} for s in results])
    return results


def critical_path(stream):
    """Resource-unlimited, already-dispatched latency lower bound; first issue C1."""
    uops = build_uops(stream); finish = []; parent = []
    for u in uops:
        actual = [p for p in u.deps if p>=0]
        p = max(actual,key=lambda x:finish[x]) if actual else -1
        earliest = max(1,finish[p]) if p>=0 else 1
        finish.append(earliest+u.latency); parent.append(p)
    if not uops: return {'path':[],'earliest_last_completion':-1,'minimum_cycles':0}
    end = max(range(len(uops)),key=lambda x:finish[x]); path = []
    while end>=0: path.append(end); end = parent[end]
    return {'path':list(reversed(path)), 'earliest_last_completion':max(finish), 'minimum_cycles':max(finish)+1}


class CorrectnessTests(unittest.TestCase):
    def model(self,stream,**kwargs): return Backend(stream,Config(**kwargs)).run()

    def test_baseline_configuration(self):
        c = Config()
        self.assertEqual((c.dispatch_width,c.scheduler_capacity,c.issue_width,c.wakeup_width),(6,24,6,6))
        self.assertEqual(c.resources,COUNTS)

    def test_latency_and_phase_boundaries(self):
        for op in CLASSES:
            src = ['R1'] if op in ('LOAD','BRANCH') else ['R1','R2']
            ins = instruction(op,None if op in ('STORE','BRANCH') else 'R3',src)
            m = self.model([ins]); u = m.uops[0]
            self.assertEqual((u.dispatch,u.operand_ready,u.wake_ready,u.selected,u.issue),(0,0,0,1,1))
            self.assertEqual(u.complete,u.issue+LATENCIES[CLASSES[op][0]])

    def test_read_before_write_and_waw(self):
        m = self.model([instruction('ADD','R1',['R1','R2']),instruction('ADD','R1',['R3','R4']),
                        instruction('ADD','R5',['R1','R2'])])
        self.assertEqual([u.deps for u in m.uops],[[-1,-1],[-1,-1],[1,-1]])

    def test_original_overwrites_capture_earlier_versions(self):
        u = build_uops(original_workload())
        self.assertEqual(u[32].deps,[0,-1]); self.assertEqual(u[35].deps,[33])
        self.assertEqual(u[47].deps,[-1,-1]); self.assertEqual(u[23].deps,[17,18])
        self.assertEqual(u[31].deps,[30,27])

    def test_three_alus_and_four_ready_uops(self):
        m = self.model([instruction('ADD','R'+str(10+i),['R1','R2']) for i in range(4)])
        s = m.states[1]
        self.assertEqual(s['ready_ids'],[0,1,2,3]); self.assertEqual(s['selected_ids'],[0,1,2])
        self.assertEqual(s['issued_ids'],[0,1,2]); self.assertEqual(m.waits[0]['causes'],['ALU'])
        self.assertTrue(any('select U00' in e for e in m.events))
        self.assertTrue(any('issue U00' in e for e in m.events))

    def test_compatibility_despite_idle_other_units(self):
        m = self.model([instruction('IMUL','R10',['R1','R2']),instruction('IMUL','R11',['R3','R4'])])
        self.assertEqual(m.waits[0]['causes'],['IMUL'])
        self.assertEqual(m.states[1]['issue_remaining'],5)
        self.assertEqual(m.states[1]['resource_available_after_selection']['FP_MUL'],2)

    def test_pipelined_latency_is_not_initiation_interval(self):
        m = self.model([instruction('IMUL','R'+str(10+i),['R1','R2']) for i in range(3)])
        self.assertEqual([u.issue for u in m.uops],[1,2,3])
        self.assertEqual([u.complete for u in m.uops],[5,6,7])

    def test_nonpipelined_unit_occupancy(self):
        m = self.model([instruction('IMUL','R'+str(10+i),['R1','R2']) for i in range(3)],pipelined=False)
        self.assertEqual([u.issue for u in m.uops],[1,5,9])
        self.assertEqual([u.complete for u in m.uops],[5,9,13])

    def test_true_raw_dependency(self):
        m = self.model([instruction('IMUL','R1',['R2','R3']),instruction('ADD','R4',['R1','R5'])])
        self.assertEqual((m.uops[1].operand_ready,m.uops[1].issue),(5,5))

    def test_wakeup_counts_duplicate_source_operands(self):
        m = self.model([instruction('ADD','R1',['R2','R3']),instruction('ADD','R4',['R1','R1'])],wakeup_width=1)
        self.assertEqual(m.uops[1].operand_ready,2); self.assertEqual(m.uops[1].wake_ready,3)
        self.assertEqual(m.uops[1].awakened,[2,3]); self.assertEqual(m.uops[1].issue,3)
        self.assertEqual(m.waits[0]['causes'],['WAKEUP_BANDWIDTH'])

    def test_initial_ready_operands_do_not_consume_wakeup(self):
        m = self.model([instruction('ADD','R1',['R2','R3']),instruction('IMUL','R4',['R5','R6']),
                        instruction('ADD','R7',['R1','R8'])],scheduler_capacity=1)
        self.assertEqual(m.uops[2].dispatch,2); self.assertEqual(m.uops[2].awakened,[2,2])
        self.assertEqual(m.wakeups,[])

    def test_scheduler_frees_at_issue_not_completion(self):
        m = self.model([instruction('LOAD','R1',['R2']),instruction('ADD','R3',['R4','R5'])],scheduler_capacity=1)
        self.assertEqual((m.uops[0].issue,m.uops[0].complete),(1,6))
        self.assertEqual((m.uops[1].dispatch,m.uops[1].issue),(1,2))

    def test_store_resources_are_reserved_atomically(self):
        m = self.model([instruction('STORE',None,['R1','R2']),instruction('STORE',None,['R3','R4'])],
                       **resource_change('STORE_ADDR',2))
        self.assertEqual(m.waits[0]['causes'],['STORE_DATA'])
        self.assertEqual(m.states[1]['resource_used']['STORE_ADDR'],1)
        self.assertEqual(m.states[1]['resource_available_after_selection']['STORE_ADDR'],1)
        self.assertEqual(m.states[1]['issue_used'],1)

    def test_issue_limit_with_idle_compatible_units(self):
        m = self.model([instruction('ADD','R1',['R2','R3']),instruction('FADD','F1',['F2','F3'])],issue_width=1)
        self.assertEqual(m.waits[0]['causes'],['ISSUE_WIDTH'])
        self.assertEqual(m.states[1]['resource_available_after_selection']['FP_ADD'],2)

    def test_age_order_and_exact_resource_users(self):
        m = self.model([instruction('IMUL','R'+str(10+i),['R1','R2']) for i in range(3)])
        self.assertEqual(m.states[1]['selected_ids'],[0]); self.assertEqual(m.states[2]['selected_ids'],[1])
        self.assertEqual(m.waits[0]['resource_users_before']['IMUL'],[0])

    def test_extended_kernel_preserves_each_dependency_graph(self):
        base = build_uops(original_workload()); extended = build_uops(extended_workload())
        for b in range(3):
            for i,u in enumerate(base): self.assertEqual(extended[48*b+i].deps,[p+48*b if p>=0 else -1 for p in u.deps])

    def test_original_matches_latency_lower_bound(self):
        m = self.model(original_workload()); cp = critical_path(original_workload())
        self.assertEqual(cp['path'],[4,10,17,23,25,28,36,37,41,44])
        self.assertEqual(m.cycle,cp['minimum_cycles']); self.assertEqual(m.cycle,38)

    def test_invalid_and_empty_streams(self):
        with self.assertRaises(ValueError): Config(wakeup_width=0).validate()
        with self.assertRaises(ValueError): self.model([{'op':'BAD'}])
        self.assertEqual(self.model([]).summary()['cycles'],0)

    def test_randomized_streams_and_capacities(self):
        rng = random.Random(105308)
        for _ in range(150):
            stream = []
            for i in range(rng.randint(8,60)):
                op = rng.choice(list(CLASSES))
                src = ['R'+str(rng.randrange(12)) for _ in range(1 if op in ('LOAD','BRANCH') else 2)]
                stream.append(instruction(op,None if op in ('STORE','BRANCH') else 'R'+str(rng.randrange(12)),src))
            m = self.model(stream,scheduler_capacity=rng.choice([6,12,24,48]),
                           issue_width=rng.choice([1,3,6,8]),wakeup_width=rng.choice([1,3,6]),pipelined=rng.choice([True,False]))
            audit_machine(m)


def audit_machine(m):
    """Independently reconstruct the complete trace from final uop lifecycles.
    This routine never reads Backend.scheduler, free_slots or next_accept.
    """
    checks = 0
    def check(ok,label):
        nonlocal checks
        if not ok: raise AssertionError(m.name + ': ' + label)
        checks += 1
    cfg = m.config; us = m.uops; next_unit = {k:[0]*v for k,v in cfg.resources.items()}
    last = {}
    for u in us:
        check(u.deps==[last.get(s,-1) for s in u.ins.get('src',[])],f'U{u.uid}: rename dependency')
        if 'dst' in u.ins: last[u.ins['dst']] = u.uid
        expected_ready = max([u.dispatch]+[us[p].complete for p in u.deps if p>=0])
        check(u.operand_ready==expected_ready,f'U{u.uid}: physical-ready cycle')
        check(u.wake_ready==max([u.dispatch]+u.awakened),f'U{u.uid}: wakeup-ready cycle')
        check(u.dispatch < u.issue and u.operand_ready<=u.wake_ready<=u.selected==u.issue,
              f'U{u.uid}: distinct readiness/selection/issue chronology')
        check(u.complete==u.issue+LATENCIES[CLASSES[u.op][0]],f'U{u.uid}: latency')
        for j,p in enumerate(u.deps):
            expected_event = p>=0 and us[p].complete>u.dispatch
            events = [e for e in m.wakeups if e['consumer']==u.uid and e['source_index']==j]
            check(len(events)==int(expected_event),f'U{u.uid} source{j}: exact notification count')
            check(u.awakened[j]>=max(u.dispatch,us[p].complete if p>=0 else 0),f'U{u.uid}: source ready before notification')
    for state in m.states:
        c = state['cycle']
        pre = [u.uid for u in us if u.dispatch<c and u.issue>=c]
        end = [u.uid for u in us if u.dispatch<=c and u.issue>c]
        ready = [i for i in pre if all(p<0 or us[p].complete<=c for p in us[i].deps)]
        eligible = [i for i in pre if all(t<=c for t in us[i].awakened)]
        for key,expected in [('scheduler_before_selection',pre),('scheduler_end_ids',end),('ready_ids',ready),('eligible_ids',eligible),
                             ('waiting_ids',[x for x in pre if x not in ready]),
                             ('completed_ids',[u.uid for u in us if u.complete==c]),
                             ('dispatched_ids',[u.uid for u in us if u.dispatch==c]),
                             ('executing_ids',[u.uid for u in us if u.issue<=c<u.complete])]:
            check(state[key]==expected,f'C{c}: reconstructed {key}')
        check(state['scheduler_occupancy_end']==len(end)<=cfg.scheduler_capacity,f'C{c}: scheduler occupancy')
        remaining = any(u.dispatch>c for u in us)
        full = remaining and len(end)==cfg.scheduler_capacity
        check(state['dispatch_full']==full,f'C{c}: end-of-cycle full-window pressure')
        check(state['dispatch_stalled']==(full and sum(u.dispatch==c for u in us)<cfg.dispatch_width),
              f'C{c}: capacity-limited dispatch rather than exhausted width')
        check(len({us[i].slot for i in end})==len(end),f'C{c}: unique slots')
        pending = [(u.uid,j,p) for u in us if u.uid in pre for j,p in enumerate(u.deps)
                   if p>=0 and us[p].complete>u.dispatch and us[p].complete<=c and u.awakened[j]>=c]
        expected_wakes = pending[:cfg.wakeup_width]
        actual_wakes = [(e['consumer'],e['source_index'],e['producer']) for e in m.wakeups if e['cycle']==c]
        check(actual_wakes==expected_wakes,f'C{c}: oldest-source wakeup arbitration')
        check(state['wakeup_used']==len(actual_wakes)<=cfg.wakeup_width,f'C{c}: wakeup credits')
        check(state['pending_notifications_after']==len(pending)-len(actual_wakes),f'C{c}: pending notification backlog')
        available = {k:[i for i,t in enumerate(ts) if t<=c] for k,ts in next_unit.items()}
        check(state['resource_available_before']=={k:len(v) for k,v in available.items()},f'C{c}: available compatible slots')
        selected = []; used = {k:[] for k in COUNTS}; rejected = []
        for uid in ready:
            u = us[uid]
            causes = ['WAKEUP_BANDWIDTH'] if uid not in eligible else (
                     (['ISSUE_WIDTH'] if len(selected)>=cfg.issue_width else []) + [k for k in u.resource if not available[k]])
            if causes:
                rejected.append(uid)
                row = next(w for w in m.waits if w['cycle']==c and w['uop']==uid)
                check(row['causes']==causes and bool(row['reason']),f'C{c} U{uid}: exact rejection cause')
                check(row['selected_before']==selected,f'C{c} U{uid}: earlier resource reservations')
                check(row['available_at_attempt']=={k:len(v) for k,v in available.items()},f'C{c} U{uid}: remaining slots')
                continue
            selected.append(uid)
            for k in u.resource:
                unit = available[k].pop(0); used[k].append(uid)
                check(u.units[k]==unit,f'C{c} U{uid}: assigned compatible unit')
                next_unit[k][unit] = c+(1 if cfg.pipelined else u.latency)
        check(state['selected_ids']==selected and state['issued_ids']==selected,f'C{c}: oldest executable selection and issue')
        check(state['ready_unselected']==rejected,f'C{c}: complete rejected set')
        check(state['resource_users']==used,f'C{c}: exact resource users')
        check(state['resource_used']=={k:len(v) for k,v in used.items()},f'C{c}: resource counts')
        check(state['resource_available_after_selection']=={k:len(v) for k,v in available.items()},f'C{c}: unused compatible slots')
        check(state['issue_used']==len(selected)<=cfg.issue_width,f'C{c}: issue count')
        check(state['issue_remaining']==cfg.issue_width-len(selected),f'C{c}: unused issue slots')
    return checks


def requirement_checks(out,models):
    checks = []
    def check(label,ok):
        if not ok: raise AssertionError(label)
        checks.append({'requirement':label,'status':'PASS'})
    for name,m in models.items():
        s = m.summary()
        check(name+': all uops dispatched, issued and completed',all(u.complete>=0 for u in m.uops))
        check(name+': capacity and invariant pass per cycle',m.invariant_checks==m.cycle)
        check(name+': source operands, destination, producers, scheduler slot and event cycles recorded',
              all(u.slot>=0 and len(u.deps)==len(u.ins.get('src',[])) and u.selected>=0 for u in m.uops))
        check(name+': no early dependent issue',all(all(p<0 or m.uops[p].complete<=u.issue for p in u.deps) for u in m.uops))
        check(name+': per-cycle ready, selected, issued, waiting and resources present',all(
              'ready_ids' in st and 'selected_ids' in st and 'issued_ids' in st and 'resource_used' in st for st in m.states))
        check(name+': every ready-unselected occurrence has exact cause',all(w['causes'] and w['reason'] for w in m.waits))
        check(name+': streams, logs, lifecycle, cycle, wakeup and wait files present',all((out/name/f).is_file() for f in [
              'input_stream.json','instruction_stream.txt','config.json','summary.json','cycle_trace.json','cycle_trace.csv',
              'uop_lifecycle.json','uop_lifecycle.csv','execution_log.txt','wakeup_trace.csv',
              'ready_unselected_cases.csv','ready_unselected_cases.json']))
    original = models['original_baseline']
    check('Exact full 48-uop original workload retained',len(original.uops)==48 and original.stream==original_workload())
    check('Three complete kernel instances preserve original streams',len(models['extended144_baseline'].uops)==144)
    check('Dependency versions use 24 operations with identical mix',len(models['dependency_A24'].uops)==24 and
          Counter(u.op for u in models['dependency_A24'].uops)==Counter(u.op for u in models['dependency_B24'].uops))
    check('All scheduler capacities 12/24/48 use the same full workload',all(models[n].stream==original.stream for n in
          ['original_sched12','original_baseline','original_sched48']))
    check('Coupled width3/wakeup3 and baseline width6/wakeup6 included',asdict(models['original_bandwidth3_3'].config)==asdict(Config(issue_width=3,wakeup_width=3)))
    check('Independent issue and wakeup controls included',all(n in models for n in ['original_issue3_only','original_wakeup3_only']))
    for prefix in ['original','extended144']:
        base = models[prefix+'_baseline']
        for suffix,override in [('sched48',{'scheduler_capacity':48}),('ALU4',resource_change('ALU',4)),
                                 ('IMUL2',resource_change('IMUL',2)),('LOAD3',resource_change('LOAD_AGU',3)),('issue8',{'issue_width':8})]:
            check(prefix+' '+suffix+': exactly named single resource changed',asdict(models[prefix+'_'+suffix].config)==asdict(Config(**override)))
            check(prefix+' '+suffix+': identical input stream',models[prefix+'_'+suffix].stream==base.stream)
    extended = models['extended144_baseline']
    detailed = []
    for category in ['IMUL','WAKEUP_BANDWIDTH','LOAD_AGU']:
        case = next(w for w in extended.waits if category in w['causes'])
        state = extended.states[case['cycle']]
        check('Detailed '+category+' case has at least two ready uops',len(state['ready_ids'])>=2)
        detailed.append({'experiment':extended.name, 'case':case, 'state':state})
    check('Three detailed ready cases use three distinct cycles',len({d['case']['cycle'] for d in detailed})==3)
    check('Idle incompatible units while a ready uop waits',all(
          d['state']['resource_available_after_selection']['FP_ADD']>0 for d in detailed))
    crime = detailed[0]
    check('Crime scene reports entire scheduler snapshot',len(crime['state']['scheduler_before_selection'])==crime['state']['occupied_before_selection'])
    check('Proposed scheduler48 improves longer same-kernel stream',models['extended144_sched48'].cycle<extended.cycle)
    check('Counterexample is a small identical serial workload',models['counter_serial12_sched24'].stream==models['counter_serial12_sched48'].stream and
          models['counter_serial12_sched24'].cycle==models['counter_serial12_sched48'].cycle)
    check('A larger original scheduler shows little improvement',models['original_sched48'].cycle==original.cycle)
    check('Nonpipelined sensitivity explicitly included',not models['original_nonpipelined_sensitivity'].config.pipelined)
    write_json(out/'three_detailed_ready_cases.json',detailed)
    write_json(out/'crime_scene_C15.json',crime)
    write_json(out/'original_critical_path.json',critical_path(original.stream))
    write_csv(out/'qa_pass2_requirements.csv',checks)
    return len(checks)


def run_qa(out):
    import io
    out = Path(out); out.mkdir(parents=True,exist_ok=True)
    buffer = io.StringIO(); suite = unittest.defaultTestLoader.loadTestsFromTestCase(CorrectnessTests)
    result = unittest.TextTestRunner(stream=buffer,verbosity=2).run(suite)
    (out/'qa_pass1_tests.txt').write_text(buffer.getvalue(),encoding='utf-8')
    print(buffer.getvalue())
    if not result.wasSuccessful(): raise SystemExit(1)
    models = {n:Backend(stream,Config(**override),n).run() for n,stream,override in specs()}
    pass2 = requirement_checks(out,models)
    audit_count = sum(audit_machine(m) for m in models.values())
    matched_files = 0
    with tempfile.TemporaryDirectory(prefix='exp08_qa_') as temp:
        for name,m in models.items():
            m.write(Path(temp)/name)
            for f in sorted((out/name).iterdir()):
                if f.is_file():
                    if f.read_bytes()!=(Path(temp)/name/f.name).read_bytes(): raise AssertionError('Stale output: '+str(f))
                    matched_files += 1
    qa = {'status':'PASS','pass1_unit_tests':result.testsRun,'pass1_randomized_streams':150,
          'pass2_requirement_checks':pass2,'pass3_independent_checks':audit_count,'experiments':len(models),
          'pass3_cycles_reconstructed':sum(m.cycle for m in models.values()),'pass3_files_reproduced_exactly':matched_files}
    write_json(out/'qa_three_passes.json',qa)
    print(json.dumps(qa,indent=2)); return qa


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-dir',type=Path,default=Path('exp08_results'))
    p.add_argument('--input',type=Path,help='JSON with instructions list')
    p.add_argument('--scheduler',type=int,default=24); p.add_argument('--issue-width',type=int,default=6)
    p.add_argument('--wakeup-width',type=int,default=6)
    p.add_argument('--qa',action='store_true')
    args = p.parse_args()
    if args.qa:
        if not (args.output_dir/'all_summaries.json').exists(): run_all(args.output_dir)
        run_qa(args.output_dir)
    elif args.input:
        m = Backend(json.loads(args.input.read_text())['instructions'],
                    Config(scheduler_capacity=args.scheduler,issue_width=args.issue_width,wakeup_width=args.wakeup_width)).run()
        m.write(args.output_dir); print(json.dumps(m.summary(),indent=2))
    else: run_all(args.output_dir)


if __name__=='__main__': main()
