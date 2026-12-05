# Computer Architecture Laboratory
# Experiment 09: The Eight-Issue Illusion
# Name: Gyan Chandra
# Institute: IIITDM Kancheepuram
# Date: 18 October 2026

"""VLIW scheduling analysis for the image-sharpening workload.

Run: python exp09_vliw.py --output results
Verify: python exp09_vliw.py --verify --output results
"""
import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path

UNITS = ('L1', 'L2', 'S1', 'S2', 'M1', 'M2', 'D1', 'D2')
LAT = {'LOAD': 4, 'MUL5': 4, 'ADD': 1, 'SUB': 1, 'SHL': 1, 'MV': 1, 'STORE': 1}


@dataclass
class Ins:
    id: str
    op: str
    unit: str
    src: list
    dst: str = ''
    address: int = -1
    row: str = ''
    owner: int = 0
    output: int = -1

    @property
    def side(self):
        return 'A' if self.unit.endswith('1') else 'B'


def banks(w):
    return {w % 4, (w + 1) % 4}


def make_stream(k=3, route='minimal', shift=False, column=2, pitch=16, mirror=False):
    """The k=3 non-shift original IDs/units match the supplied stream exactly.
    Extra Q IDs are explicit routing copies. Address bases occupy A0:3/B0:3.
    """
    seq = []
    def unit(kind, side):
        side = side ^ int(mirror)
        return kind + str(side + 1)
    def emit(id, op, u, src, dst='', address=-1, row='', owner=0, output=-1):
        seq.append(Ins(id, op, u, list(src), dst, address, row, owner, output))
    xs = ['XL'] + ['C'+str(i) for i in range(k)] + ['XR']
    # A load is assigned to the first output that actually needs it.
    for j, v in enumerate(xs):
        emit('L'+str(j), 'LOAD', unit('D', j % 2), [], v,
             pitch + column - 1 + j, 'centre', max(0, min(k-1, j-2)))
    for i in range(k):
        emit('L'+str(k+2+2*i), 'LOAD', unit('D', 1), [], 'T'+str(i),
             column+i, 'top', i)
        emit('L'+str(k+3+2*i), 'LOAD', unit('D', 0), [], 'D'+str(i),
             2*pitch+column+i, 'bottom', i)
    for i in range(k):
        s = i % 2
        if shift:
            emit('X'+str(i), 'SHL', unit('S', s), ['C'+str(i)], 'X'+str(i), owner=i)
            emit('M'+str(i), 'ADD', unit('L', s), ['X'+str(i), 'C'+str(i)], 'P'+str(i), owner=i)
        else:
            emit('M'+str(i), 'MUL5', unit('M', s), ['C'+str(i)], 'P'+str(i), owner=i)
    for i in range(k):
        emit('V'+str(i), 'ADD', unit('L', i%2), ['T'+str(i), 'D'+str(i)], 'VS'+str(i), owner=i)
    for i in range(k):
        emit('H'+str(i), 'ADD', unit('L', 1-i%2), [xs[i], xs[i+2]], 'HS'+str(i), owner=i)
    for i in range(k):
        emit('S'+str(i), 'ADD', unit('L', i%2), ['VS'+str(i), 'HS'+str(i)], 'SUM'+str(i), owner=i)
    for i in range(k):
        emit('O'+str(i), 'SUB', unit('L', i%2), ['P'+str(i), 'SUM'+str(i)], 'OUT'+str(i), owner=i)
    for i in range(k):
        emit('W'+str(i), 'STORE', unit('D', i%2), ['OUT'+str(i)],
             address=4096+pitch+column+i, row='output', owner=i, output=i)
    original = [asdict(x) for x in seq]
    writers = {x.dst: x for x in seq if x.dst}
    def remote(x, v): return writers[v].side != x.side
    copies = {}
    def copy(v, side):
        key = (v, side)
        if key not in copies:
            dst = v+'_'+side
            q = Ins('Q'+str(len(copies)), 'MV', 'S'+('1' if side=='A' else '2'), [v], dst)
            copies[key] = q
            writers[dst] = q
        return copies[key].dst
    # A minimal physical assignment alone cannot fix two opposite-file inputs.
    if route == 'edge':
        for i, x in enumerate([x for x in seq if x.id.startswith('H')]):
            rr = [v for v in x.src if remote(x,v)]
            if len(rr)>1:
                v = rr[-1] if i==k-1 and k>1 else rr[0]
                x.src[x.src.index(v)] = copy(v,x.side)
    else:
        while True:
            bad = next((x for x in seq if sum(remote(x,v) for v in x.src)>1),None)
            if bad is None: break
            rr = [v for v in bad.src if remote(bad,v)]
            score = {v:sum(v in y.src and y.side==bad.side for y in seq) for v in rr}
            v = max(rr,key=lambda v:score[v])
            target = copy(v,bad.side)
            for y in seq:
                if y.side==bad.side and y.id.startswith('H'):
                    y.src = [target if z==v else z for z in y.src]
        if route in ('local', 'replicate'):
            for (v,side), q in list(copies.items()):
                for x in seq:
                    if x.side==side: x.src=[q.dst if z==v else z for z in x.src]
        if route == 'replicate' and k>=3:
            side = 'B' if mirror else 'A'
            target = copy('C2',side)
            for x in seq:
                if x.side==side: x.src=[target if z=='C2' else z for z in x.src]
    for q in copies.values():
        q.owner = min(x.owner for x in seq if q.dst in x.src)
    return seq+list(copies.values()), original


def schedule(stream, sequential=False, not_before=None):
    not_before=not_before or {}
    byid={x.id:x for x in stream}; writers={x.dst:x for x in stream if x.dst}
    children=defaultdict(list)
    for x in stream:
        for v in x.src: children[writers[v].id].append(x.id)
    height={}
    def depth(id):
        if id not in height: height[id]=LAT[byid[id].op]+max([depth(y) for y in children[id]] or [0])
        return height[id]
    for x in stream: depth(x.id)
    order={x.id:i for i,x in enumerate(stream)}
    pending=set(byid); issued={}; rows=[]; c=0
    while pending:
        if c>2000: raise RuntimeError('Unschedulable stream')
        used=set(); bank_used=set(); crossing={'A':set(),'B':set()}; packet=[]; blocked=[]
        complete_owners={x.owner for x in stream if x.op=='STORE' and x.id in issued and issued[x.id]+1<=c}
        active=0
        while active in complete_owners: active+=1
        for id in sorted(pending,key=lambda id:(-height[id], order[id])):
            x=byid[id]; why=[]; src_times=[]; remote_sources=[]
            for v in x.src:
                p=writers[v]
                if p.id not in issued: why.append('dependency'); continue
                r=issued[p.id]+LAT[p.op]; src_times.append(r)
                if c<r: why.append('dependency')
                if p.side!=x.side:
                    remote_sources.append(v)
                    if c<r+(p.op!='LOAD'): why.append('recent_cross_result')
            if sequential and x.owner>active: why.append('sequential_output_barrier')
            if c<not_before.get(id,0): why.append('deliberate_release')
            if len(remote_sources)>1: why.append('two_cross_operands')
            if x.unit in used: why.append('functional_unit')
            if len(crossing[x.side] | set(remote_sources))>1: why.append('cross_path_bandwidth')
            if x.op in ('LOAD','STORE') and banks(x.address)&bank_used: why.append('memory_banks')
            if why:
                blocked.append({'id':id,'reasons':sorted(set(why))})
                continue
            used.add(x.unit); crossing[x.side].update(remote_sources)
            if x.op in ('LOAD','STORE'): bank_used.update(banks(x.address))
            packet.append(id)
        # Packet reads precede writes; no producer issued in this packet was visible during selection.
        for id in packet: issued[id]=c; pending.remove(id)
        ready=packet+[b['id'] for b in blocked if 'dependency' not in b['reasons']]
        rows.append({'cycle':c,'packet':packet,'ready':ready,'units':{byid[id].unit:id for id in packet},
                     'cross_into_A':sorted(crossing['A']),'cross_into_B':sorted(crossing['B']),
                     'banks':sorted(bank_used),'blocked':blocked})
        c+=1
    total=max(issued[x.id]+LAT[x.op] for x in stream)
    while len(rows)<total:
        rows.append({'cycle':len(rows),'packet':[],'units':{},'cross_into_A':[],
                     'cross_into_B':[],'banks':[],'blocked':[]})
    regs, intervals, pressure=allocate(stream,issued)
    reasons=Counter(r for row in rows for b in row['blocked'] for r in b['reasons'])
    loads=sum(x.op=='LOAD' for x in stream); stores=sum(x.op=='STORE' for x in stream)
    summary={'cycles':total,'instructions':len(stream),'useful_instructions':sum(x.op!='MV' for x in stream),
             'copies':sum(x.op=='MV' for x in stream),'loads':loads,'stores':stores,
             'pixels_per_cycle':stores/total,'useful_ops_per_cycle':sum(x.op!='MV' for x in stream)/total,
             'unused_slots':8*total-len(stream),'peak_packet':max(len(r['packet']) for r in rows),
             'peak_data_ready':max(len(r.get('ready',[])) for r in rows),
             'peak_data_ready_arithmetic':max(sum(byid[id].op not in ('LOAD','STORE','MV') for id in r.get('ready',[])) for r in rows),
             'resource_demand':dict(Counter(x.unit for x in stream)),
             'cross_reads':sum(len(r['cross_into_A'])+len(r['cross_into_B']) for r in rows),
             'cross_operand_uses':sum(writers[v].side!=x.side for x in stream for v in x.src),
             'peak_live':pressure,'blocker_instruction_cycles':dict(reasons)}
    return {'stream':[asdict(x) for x in stream],'issue':issued,'trace':rows,'registers':regs,
            'intervals':intervals,'summary':summary}


def allocate(stream,issue):
    users=defaultdict(list)
    for x in stream:
        for v in x.src: users[v].append(issue[x.id])
    intervals=[]
    for x in stream:
        if x.dst:
            intervals.append({'value':x.dst,'file':x.side,'definition':x.id,'first_definition':issue[x.id],
                              'available':issue[x.id]+LAT[x.op],
                              'last_use':max(users[x.dst] or [issue[x.id]+LAT[x.op]])})
    regs={}; pressure={}; total_peak=0
    for side,start in [('A',5),('B',4)]:
        active=[]; high=0
        for it in sorted([r for r in intervals if r['file']==side],key=lambda r:(r['first_definition'],r['value'])):
            active=[a for a in active if a['last_use']>=it['first_definition']]
            occupied={regs[a['value']] for a in active}
            reg=next((side+str(n) for n in range(start,32) if side+str(n) not in occupied),None)
            if reg is None: raise RuntimeError('Register overflow in file '+side)
            regs[it['value']]=reg; it['register']=reg; active.append(it); high=max(high,len(active))
        pressure[side+'_temporaries']=high
        pressure[side+'_with_reserved']=high+start
    if intervals:
        for c in range(max(r['last_use'] for r in intervals)+1):
            total_peak=max(total_peak,sum(r['first_definition']<=c<=r['last_use'] for r in intervals))
    pressure['simultaneous_temporaries']=total_peak
    pressure['allocated_total_with_reserved']=pressure['A_with_reserved']+pressure['B_with_reserved']
    return regs, intervals, pressure


def overhead(result, k):
    """Pack real pointer updates, loop decrement and one branch into free slots.
    Each bank of four pointer registers is private to its data path. A pointer
    update is after the last old-pointer read. Five following branch cycles are
    included once and may contain useful operations or updates.
    """
    rows=[dict(r,units=dict(r['units']),packet=list(r['packet'])) for r in result['trace']]
    stream=[Ins(**d) for d in result['stream']]; issue=result['issue']; controls=[]
    def free(c,u): return c>=len(rows) or u not in rows[c]['units']
    def add(c,u,id,op,reg):
        while c>=len(rows): rows.append({'cycle':len(rows),'units':{},'packet':[],'blocked':[],
                                         'cross_into_A':[],'cross_into_B':[],'banks':[]})
        rows[c]['units'][u]=id; rows[c]['packet'].append(id)
        controls.append({'id':id,'op':op,'unit':u,'cycle':c,'register':reg,'increment_words':k if op=='PTRADD' else 0})
    for side in ('A','B'):
        u='D1' if side=='A' else 'D2'
        for j,kind in enumerate(('top','centre','bottom','output')):
            uses=[issue[x.id] for x in stream if x.row==kind and x.side==side]
            c=max(uses or [-1])+1
            while not free(c,u): c+=1
            add(c,u,'U'+side+str(j),'PTRADD',side+str(j))
    c=0
    while not free(c,'L1'): c+=1
    add(c,'L1','DEC','DEC','A4'); decrement=c
    last_nonbranch=max([issue[x.id] for x in stream]+[r['cycle'] for r in controls])
    b=max(decrement+1,last_nonbranch-5)
    while not free(b,'S1'): b+=1
    add(b,'S1','BR','BRANCH','A4')
    total=max(result['summary']['cycles'],b+6,last_nonbranch+1)
    while len(rows)<total: rows.append({'cycle':len(rows),'units':{},'packet':[],'blocked':[],
                                      'cross_into_A':[],'cross_into_B':[],'banks':[]})
    assert last_nonbranch<=b+5
    return {'trace':rows,'controls':controls,'cycles':total,'branch_cycle':b,
            'filled_delay_instructions':sum(len(r['packet']) for r in rows[b+1:b+6]),
            'kernel':result,'k':k}


def row_experiment(n, width, route='minimal',shift=False,pitch=128):
    groups=[]; t=0; c=2; remaining=n; events=[]
    while remaining:
        k=min(width,remaining)
        stream,_=make_stream(k,route,shift,c,pitch,mirror=(width==1 and (c-2)%2==1))
        kernel=schedule(stream); group=overhead(kernel,k)
        group['start']=t; group['column']=c; groups.append(group)
        for row in group['trace']:
            events.append({'cycle':t+row['cycle'],'group':len(groups)-1,'packet':row['packet'],
                           'units':row['units'],'branch_delay':group['branch_cycle']<row['cycle']<=group['branch_cycle']+5})
        t+=group['cycles']; remaining-=k; c+=k
    first_output=min(g['start']+g['kernel']['issue'][x['id']] for g in groups for x in g['kernel']['stream'] if x['op']=='STORE')
    last_input=max(g['start']+g['kernel']['issue'][x['id']] for g in groups for x in g['kernel']['stream'] if x['op']=='LOAD')
    startup=first_output+1; steady=max(0,last_input+1-startup); drain=t-startup-steady
    useful=sum(g['kernel']['summary']['useful_instructions'] for g in groups)
    total_ins=sum(g['kernel']['summary']['instructions']+len(g['controls']) for g in groups)
    return {'summary':{'pixels':n,'group_width':width,'cycles':t,'useful_instructions':useful,
                       'instructions_with_routing_and_control':total_ins,'useful_ops_per_cycle':useful/t,
                       'pixels_per_cycle':n/t,'unused_slots':8*t-total_ins,
                       'startup_cycles':startup,'steady_cycles':steady,'drain_cycles':drain,
                       'loads':sum(g['kernel']['summary']['loads'] for g in groups),'stores':n,
                       'address_updates':8*len(groups),'loop_decrements':len(groups),'branches':len(groups),
                       'branch_delay_cycles_included':5*len(groups),
                       'filled_delay_instructions':sum(g['filled_delay_instructions'] for g in groups),
                       'periods':[g['cycles'] for g in groups],
                       'steady_template_pixels_per_cycle':groups[0]['k']/groups[0]['cycles']},
            'groups':groups,'trace':events}


def execute(result, memory):
    values={}; output={}
    for x in sorted([Ins(**d) for d in result['stream']],key=lambda x:result['issue'][x.id]):
        a=[values[v] for v in x.src]
        if x.op=='LOAD': val=memory[x.address]
        elif x.op=='STORE': output[x.address]=a[0]; continue
        elif x.op=='MV': val=a[0]
        elif x.op=='MUL5': val=5*a[0]
        elif x.op=='SHL': val=a[0]<<2
        elif x.op=='ADD': val=a[0]+a[1]
        elif x.op=='SUB': val=a[0]-a[1]
        else: raise ValueError(x.op)
        values[x.dst]=val
    return output


def audit(result):
    """Independent pass: reconstruct legality from packets and assigned registers."""
    ops={x['id']:x for x in result['stream']}; producer={x['dst']:x for x in ops.values() if x['dst']}
    issue={}; checks=0
    for row in result['trace']:
        c=row['cycle']; units=set(); taken=set(); cross={'A':set(),'B':set()}
        assert len(row['packet'])<=8
        for id in row['packet']:
            assert id not in issue; issue[id]=c
            x=ops[id]; side='A' if x['unit'][-1]=='1' else 'B'
            assert x['unit'] not in units; units.add(x['unit']); remote=[]
            if x['dst']: assert result['registers'][x['dst']][0]==side
            for v in x['src']:
                p=producer[v]; assert p['id'] in issue
                assert issue[p['id']]<c
                available=issue[p['id']]+LAT[p['op']]
                assert c>=available
                if result['registers'][v][0]!=side:
                    remote.append(result['registers'][v]); assert c>=available+(p['op']!='LOAD')
                checks+=3
            assert len(remote)<=1
            cross[side].update(remote); assert len(cross[side])<=1
            if x['op'] in ('LOAD','STORE'):
                # Recalculate bank numbers without calling banks().
                b={x['address']%4,(x['address']+1)%4}; assert not taken&b; taken.update(b)
            checks+=5
    assert set(issue)==set(ops) and issue==result['issue']
    for i,a in enumerate(result['intervals']):
        assert 0<=int(a['register'][1:])<32
        for b in result['intervals'][i+1:]:
            if a['register']==b['register']:
                assert a['last_use']<b['first_definition'] or b['last_use']<a['first_definition']
            checks+=1
    return checks


def verify_all(runs, rows):
    checks=0
    for r in runs.values(): checks+=audit(r)
    for rr in rows.values():
        for g in rr['groups']:
            checks+=audit(g['kernel']); b=g['branch_cycle']; controls=g['controls']
            for side in ('A','B'):
                for j,kind in enumerate(('top','centre','bottom','output')):
                    upd=next(x for x in controls if x['register']==side+str(j))
                    for x in g['kernel']['stream']:
                        xs='A' if x['unit'][-1]=='1' else 'B'
                        if x['row']==kind and xs==side: assert g['kernel']['issue'][x['id']]<upd['cycle']
            assert len(controls)==10
            assert all(c['cycle']<=b+5 for c in controls if c['op']!='BRANCH')
            assert next(c['cycle'] for c in controls if c['op']=='DEC')<b
            assert g['cycles']>=b+6
            for row in g['trace']: assert len(row['packet'])==len(row['units'])<=8
        s=rr['summary']; assert s['startup_cycles']+s['steady_cycles']+s['drain_cycles']==s['cycles']
    rng=random.Random(2301053); functional=0
    allkernels=list(runs.values())+[g['kernel'] for rr in rows.values() for g in rr['groups']]
    for sample in range(40):
        mem={a:rng.randint(-250,250) for a in range(1500)}
        for r in allkernels:
            loads={x['dst']:x['address'] for x in r['stream'] if x['op']=='LOAD'}
            actual=execute(r,mem)
            # Infer pitch from the vertical pair, independently of scheduler metadata.
            pitch=(loads['D0']-loads['T0'])//2
            for x in r['stream']:
                if x['op']=='STORE':
                    i=x['output']; centre=loads['C'+str(i)]
                    expected=5*mem[centre]-mem[centre-1]-mem[centre+1]-mem[centre-pitch]-mem[centre+pitch]
                    assert actual[x['address']]==expected
                    functional+=1
    # Deliberate illegal packets and assignments must fail the independent audit.
    import copy
    negatives=0
    base=runs['overlap3']
    for kind in ('dependency','unit','register'):
        bad=copy.deepcopy(base)
        if kind=='register':
            v=next(iter(bad['registers'])); side=bad['registers'][v][0]
            bad['registers'][v]=('B' if side=='A' else 'A')+'31'
        else:
            ids=next(row['packet'][:] for row in bad['trace'] if len(row['packet'])>=2)
            if kind=='unit':
                a=next(x for x in bad['stream'] if x['id']==ids[0]); bb=next(x for x in bad['stream'] if x['id']==ids[1]); bb['unit']=a['unit']
            else:
                prod=next(x for x in bad['stream'] if x['op']=='MUL5')
                old=bad['issue'][prod['id']]
                bad['trace'][old]['packet'].remove(prod['id']); bad['trace'][0]['packet'].append(prod['id'])
        try: audit(bad)
        except AssertionError: negatives+=1
        else: raise AssertionError('Audit failed to reject '+kind)
    return {'status':'PASS','independent_legality_checks':checks,'random_images':40,
            'output_values_checked':functional,'deliberately_invalid_schedules_rejected':negatives,
            'kernel_experiments':len(runs),'row_experiments':len(rows)}


def dump(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')


def save_run(folder,r):
    dump(folder/'schedule.json',r)
    with (folder/'packets.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['cycle']+list(UNITS)+['cross_into_A','cross_into_B','banks'])
        for row in r['trace']:
            w.writerow([row['cycle']]+[row['units'].get(u,'-') for u in UNITS]+[','.join(row['cross_into_A']),','.join(row['cross_into_B']),','.join(map(str,row['banks']))])
    with (folder/'registers.csv').open('w',newline='') as f:
        fields=['value','register','file','definition','first_definition','available','last_use']
        w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(r['intervals'])


def experiments():
    runs={}
    variants=[('sequential3',3,'edge',False,True,16),('overlap3',3,'minimal',False,False,16),
              ('shift_add3',3,'minimal',True,False,16),('edge_routing3',3,'edge',False,False,16),
              ('local_routing3',3,'local',False,False,16),('replicate_C2_3',3,'replicate',False,False,16),
              ('group1',1,'minimal',False,False,16),('group2',2,'minimal',False,False,16),
              ('group4',4,'minimal',False,False,16)]
    for name,k,route,shift,seq,pitch in variants:
        stream,original=make_stream(k,route,shift,pitch=pitch)
        r=schedule(stream,seq); r['original_stream']=original
        r['configuration']={'k':k,'route':route,'shift_add':shift,'sequential':seq,'pitch_words':pitch}
        runs[name]=r
    for pitch in (17,18,19,20):
        stream,original=make_stream(3,pitch=pitch)
        r=schedule(stream); r['original_stream']=original
        r['configuration']={'k':3,'route':'minimal','shift_add':False,'sequential':False,'pitch_words':pitch}
        runs['pitch'+str(pitch)]=r
    stream,original=make_stream()
    r=schedule(stream,not_before={'M0':9}); r['original_stream']=original
    r['configuration']={'k':3,'route':'minimal','shift_add':False,'pitch_words':16,'not_before':{'M0':9}}
    runs['cross_contention3']=r
    rows={}
    for n in (3,96):
        rows['naive_'+str(n)]=row_experiment(n,1)
        for width in (2,3,4): rows['reuse'+str(width)+'_'+str(n)]=row_experiment(n,width)
    # Final controlled changes are full legal schedules: routing and image pitch.
    return runs, rows


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',type=Path,default=Path('exp09_results'))
    p.add_argument('--verify',action='store_true'); args=p.parse_args()
    out=args.output; out.mkdir(parents=True,exist_ok=True)
    dump(out/'predictions_before_controlled_run.json', {
        'edge_to_local_routing':'Fewer copied values and remote operand uses may shorten the schedule; banks and L-unit dependencies remain.',
        'local_to_C2_replication':'One additional A-file copy replaces repeated remote use. Predict more A-file pressure and little or no cycle improvement.',
        'overlap_to_shift_add':'Multiply demand vanishes, but extra L/S work and cross-path traffic can prevent any cycle reduction.',
        'groups_1_2_4':'Reuse and overlap should improve pixels/cycle while increasing the number of simultaneously live values.'})
    runs,rows=experiments()
    for name,r in runs.items(): save_run(out/name,r)
    for name,r in rows.items(): dump(out/name/'row_schedule.json',r)
    dump(out/'kernel_summary.json',{n:r['summary'] for n,r in runs.items()})
    dump(out/'row_summary.json',{n:r['summary'] for n,r in rows.items()})
    if args.verify: print(json.dumps(verify_all(runs,rows),indent=2))
    print('Completed',len(runs),'kernel and',len(rows),'row experiments. Results:',out)


if __name__=='__main__': main()
