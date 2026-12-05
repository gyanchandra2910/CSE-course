# Computer Architecture Laboratory
# Experiment 10: Beyond Execution
# Name: Gyan Chandra
# Institute: IIITDM Kancheepuram
# Date: 21 October 2026

"""Golden Cove producer-consumer timing analysis. Python 3.9+, standard library.
Run: python exp10_result_delivery.py --output results
Check: python exp10_result_delivery.py --verify --output results
This is a reference-based scheduling model, not a hardware benchmark.
"""
import argparse
import csv
import json
import random
import re
from collections import Counter
from pathlib import Path

RAW = {
    'A': '''vaddps ymm0, ymm1, ymm2
vfmadd231ps ymm3, ymm0, ymm4
vaddps ymm5, ymm3, ymm6
vmulps ymm7, ymm5, ymm8
vaddps ymm9, ymm7, ymm10
vshufps ymm11, ymm9, ymm12, 0x4E
vmulps ymm13, ymm11, ymm14
vaddps ymm15, ymm13, ymm1
vfmadd231ps ymm2, ymm15, ymm4
vaddps ymm6, ymm2, ymm8''',
    'B': '''vshufps ymm0, ymm1, ymm2, 0x4E
vmulps ymm3, ymm0, ymm4
vfmadd231ps ymm5, ymm3, ymm6
vaddps ymm7, ymm5, ymm8
vshufps ymm9, ymm7, ymm10, 0xB1
vaddps ymm11, ymm9, ymm12
vmulps ymm13, ymm11, ymm14
vfmadd231ps ymm15, ymm13, ymm1
vaddps ymm2, ymm15, ymm4
vshufps ymm6, ymm2, ymm8, 0x1B''',
    'C': '''vaddps ymm0, ymm1, ymm2
vfmadd231ps ymm3, ymm0, ymm4
vaddps ymm5, ymm3, ymm6
vmulps ymm7, ymm5, ymm8
vaddps ymm9, ymm7, ymm10
vfmadd231ps ymm11, ymm9, ymm12
vmulps ymm13, ymm14, ymm15
vaddps ymm1, ymm13, ymm2
vshufps ymm4, ymm1, ymm5, 0x4E
vaddps ymm6, ymm4, ymm7
vfmadd231ps ymm8, ymm6, ymm9
vaddps ymm10, ymm8, ymm11
vaddps ymm12, ymm13, ymm14
vmulps ymm15, ymm1, ymm2
vshufps ymm3, ymm4, ymm5, 0xB1
vaddps ymm7, ymm8, ymm9''',
    'D': '''vaddps ymm0, ymm0, ymm1
vfmadd231ps ymm0, ymm2, ymm3
vaddps ymm0, ymm0, ymm4
vmulps ymm0, ymm0, ymm5
vaddps ymm0, ymm0, ymm6
vfmadd231ps ymm0, ymm7, ymm8
vaddps ymm0, ymm0, ymm9
vmulps ymm0, ymm0, ymm10
vaddps ymm0, ymm0, ymm11
vfmadd231ps ymm0, ymm12, ymm13
vaddps ymm0, ymm0, ymm14
vmulps ymm0, ymm0, ymm15
vaddps ymm0, ymm0, ymm1
vfmadd231ps ymm0, ymm2, ymm3
vaddps ymm0, ymm0, ymm4
vmulps ymm0, ymm0, ymm5
vaddps ymm0, ymm0, ymm6
vfmadd231ps ymm0, ymm7, ymm8
vaddps ymm0, ymm0, ymm9
vmulps ymm0, ymm0, ymm10'''
}

# Intel 248966-050US, Table 2-5 (printed 2-14), restricted to used categories.
# The printed Fast Adder producer-row ports are 0,1; the consumer heading,
# prose on 2-15, and instruction JSON specify 1,5. Keep that discrepancy explicit.
KINDS = ('ADD','FMA','MUL','SHUF')
INFO = {
 'ADD': {'mnemonic':'vaddps','ports':[1,5],'eu_latency':3,'csv_latency':2,'rt':0.5,
         'category':'Fast Adder/1,5/3','iform':'VADDPS_YMMqq_YMMqq_YMMqq'},
 'FMA': {'mnemonic':'vfmadd231ps','ports':[0,1],'eu_latency':4,'csv_latency':4,'rt':0.5,
         'category':'FMA/0,1/4','iform':'VFMADD231PS_YMMqq_YMMqq_YMMqq'},
 'MUL': {'mnemonic':'vmulps','ports':[0,1],'eu_latency':4,'csv_latency':4,'rt':0.5,
         'category':'MUL/0,1/4','iform':'VMULPS_YMMqq_YMMqq_YMMqq'},
 'SHUF':{'mnemonic':'vshufps','ports':[1,5],'eu_latency':1,'csv_latency':1,'rt':0.5,
         'category':'SHUF/1,5/1','iform':'VSHUFPS_YMMqq_YMMqq_YMMqq_IMMb'}
}
BY_MNEMONIC = {v['mnemonic']:k for k,v in INFO.items()}
BYPASS = {
 'ADD': {'ADD':-1,'FMA':0,'MUL':1,'SHUF':0},
 'FMA': {'ADD':0,'FMA':0,'MUL':1,'SHUF':0},
 'MUL': {'ADD':0,'FMA':0,'MUL':1,'SHUF':0},
 'SHUF':{'ADD':0,'FMA':0,'MUL':1,'SHUF':0}
}
REFERENCES = {
 'manual':'https://cdrdv2-public.intel.com/821612/248966-Optimization-Reference-Manual-V1-050.pdf',
 'manual_sha256':'4da42303a8d82a0b4e4ffebfdb669d6b57d85a038887421339e25ca37b67d61b',
 'tables':'248966-050US, Tables 2-3, 2-4, 2-5, printed pages 2-12 through 2-15',
 'instruction_data':'https://cdrdv2.intel.com/v1/dl/getContent/723498',
 'instruction_data_sha256':'315d66d22fef2d3ea5801011c7a92352b4fb0f90ee46526c00113cc9f2b9026e',
 'files':'tpt_lat-glc-client.csv and tpt_lat-glc-client.json; README 350392-002US, March 2022',
 'timing':'Use duop/EU reference latency plus one signed pair-specific adjustment, not CSV latency plus the adjustment.',
 'fast_adder_discrepancy':'Producer row prints 0,1; consumer header/prose/JSON say 1,5. Model uses the latter.',
 'vmul_mapping':'The main model adopts MUL/0,1/4 for VMULPS by its name, ports and duop latency. The combined Vec Mul/FMA table and instruction JSON do not uniquely establish this bypass-category mapping. A complete VMULPS-as-FMA sensitivity is also generated.',
 'scope':'All operands initially ready unless a RAW producer is present; free renaming, sufficient window/physical registers; no memory, retirement or frontend timing model.'
}


def gap(producer_kind, consumer_kind):
    return INFO[producer_kind]['eu_latency'] + BYPASS[producer_kind][consumer_kind]


def parse(text, name, vmul_as_fma=False):
    latest={}; ops=[]; edges=[]
    for line in text.strip().splitlines():
        asm=' '.join(line.split()); mnemonic,tail=asm.split(' ',1)
        operands=[s.strip() for s in tail.split(',')]; dest=operands[0]
        kind=BY_MNEMONIC[mnemonic]; category='FMA' if kind=='MUL' and vmul_as_fma else kind
        id=name+str(len(ops)+1).zfill(2)
        src=operands[1:3]
        if kind=='FMA': src=[dest]+src  # 231: dest := old_dest + src1 * src2.
        reads=[]
        for position,reg in enumerate(src):
            parent=latest.get(reg)
            reads.append({'register':reg,'producer':parent,'version':reg+'@'+(parent or 'in')})
            if parent:
                pk=next(x['kind'] for x in ops if x['id']==parent)
                pc=next(x['bypass_kind'] for x in ops if x['id']==parent)
                edges.append({'producer':parent,'consumer':id,'register':reg,'source_position':position,
                              'producer_kind':pk,'consumer_kind':kind,
                              'producer_category_kind':pc,'consumer_category_kind':category,
                              'producer_eu_latency':INFO[pk]['eu_latency'],
                              'producer_csv_latency':INFO[pk]['csv_latency'],
                              'bypass':BYPASS[pc][category],'separation':gap(pc,category)})
        ops.append({'id':id,'asm':asm,'kind':kind,'dest':dest,'sources':reads,
                    'value_version':dest+'@'+id,'ports':INFO[kind]['ports'],'bypass_kind':category,
                    'eu_latency':INFO[kind]['eu_latency']})
        latest[dest]=id
    return {'name':name,'operations':ops,'edges':edges,'vmul_mapping':'FMA' if vmul_as_fma else 'MUL'}


def parents(graph):
    d={o['id']:[] for o in graph['operations']}
    for e in graph['edges']: d[e['consumer']].append(e)
    return d


def earliest(graph):
    pred=parents(graph); times={}
    for op in graph['operations']:
        times[op['id']]=max([times[e['producer']]+e['separation'] for e in pred[op['id']]] or [0])
    return finish_schedule(graph,times,{},'dependency_only')


def finish_schedule(graph,times,ports,mode):
    opmap={o['id']:o for o in graph['operations']}
    end=max(times[o['id']]+o['eu_latency'] for o in graph['operations'])
    trace=[]; pred=parents(graph)
    for c in range(end):
        packet=[o['id'] for o in graph['operations'] if times[o['id']]==c]
        waiting=[]
        for op in graph['operations']:
            id=op['id']
            if times[id]<=c: continue
            reasons=[]
            for e in pred[id]:
                t=times[e['producer']]; ref=t+e['producer_eu_latency']; ready=t+e['separation']
                if c<ready:
                    reasons.append({'producer':e['producer'],'register':e['register'],
                                    'reference_result_cycle':ref,'consumer_ready_cycle':ready,
                                    'reason':'positive_delivery_adjustment' if c>=ref and e['bypass']>0 else 'producer_dependency'})
            waiting.append({'id':id,'reasons':reasons or [{'reason':'port_competition' if mode=='ports' else 'none'}]})
        trace.append({'cycle':c,'issued':packet,'ports':{str(ports[id]):id for id in packet if id in ports},'waiting':waiting})
    return {'graph':graph,'mode':mode,'issue':times,'port_assignment':ports,'trace':trace,
            'summary':{'instructions':len(opmap),'reference_finish_cycle':end,
                       'last_issue_cycle':max(times.values()),'instructions_per_cycle':len(opmap)/end,
                       'peak_issue':max(len(t['issued']) for t in trace),
                       'port_unused_slots':3*end-len(opmap) if mode=='ports' else None,
                       'operation_mix':dict(Counter(o['kind'] for o in graph['operations'])),
                       'edge_bypass_histogram':dict(Counter(str(e['bypass']) for e in graph['edges']))}}


def select_packet(ready, priorities):
    # Maximum matching to the three relevant ports, with critical-path/age tie breaking.
    rank={o['id']:i for i,o in enumerate(sorted(ready,key=lambda o:priorities[o['id']]))}
    best={0:[]}; bit={0:1,1:2,5:4}
    def key(assignment): return tuple(sorted(rank[id] for id,p in assignment))
    for op in ready:
        for mask,assignment in list(best.items()):
            for p in op['ports']:
                if not mask&bit[p]:
                    nm=mask|bit[p]; new=assignment+[(op['id'],p)]
                    if nm not in best or key(new)<key(best[nm]): best[nm]=new
    m=min(best,key=lambda m:(-bin(m).count('1'),key(best[m])))
    return best[m]


def schedule_ports(graph):
    pred=parents(graph); children={o['id']:[] for o in graph['operations']}
    for e in graph['edges']: children[e['producer']].append(e)
    heights={}; order={o['id']:i for i,o in enumerate(graph['operations'])}
    for op in reversed(graph['operations']):
        heights[op['id']]=max([e['separation']+heights[e['consumer']] for e in children[op['id']]] or [op['eu_latency']])
    priority={id:(-h,order[id]) for id,h in heights.items()}
    times={}; ports={}; c=0
    while len(times)<len(graph['operations']):
        ready=[o for o in graph['operations'] if o['id'] not in times and
               all(e['producer'] in times and c>=times[e['producer']]+e['separation'] for e in pred[o['id']])]
        for id,p in select_packet(ready,priority) if ready else []: times[id]=c; ports[id]=p
        c+=1
        if c>100000: raise RuntimeError('Schedule did not finish')
    return finish_schedule(graph,times,ports,'ports')


def clone_graph(graph,n,independent_operations=False):
    ops=[]; edges=[]
    for i in range(n):
        prefix='K'+str(i+1)+'_'; mapping={o['id']:prefix+o['id'] for o in graph['operations']}
        for op in graph['operations']:
            new=dict(op,id=mapping[op['id']],value_version=op['dest']+'@'+mapping[op['id']])
            new['sources']=[] if independent_operations else [dict(s,producer=mapping[s['producer']] if s['producer'] else None,
                version=s['register']+'@'+(mapping[s['producer']] if s['producer'] else 'in')) for s in op['sources']]
            ops.append(new)
        if not independent_operations:
            edges.extend(dict(e,producer=mapping[e['producer']],consumer=mapping[e['consumer']]) for e in graph['edges'])
    return {'name':graph['name']+'_copies'+str(n)+('_all_ready' if independent_operations else ''),'operations':ops,'edges':edges,
            'assumption':'Abstract independent graph instances with sufficient registers; not a new native AVX benchmark.' if not independent_operations else
                         'Counterfactual all-ready operations with the same class mix; original assembly RAW edges removed for a capacity comparison.'}


def schedule_all_ready(graph):
    """Exact finite makespan matching for the no-dependency capacity control."""
    assert not graph['edges']
    ops=graph['operations']; n=len(ops)
    for end in range((n+2)//3, n*4+1):
        slots=[(c,p) for c in range(end) for p in (0,1,5)]
        choices={k:[j for j,(c,p) in enumerate(slots) if p in INFO[k]['ports'] and c+INFO[k]['eu_latency']<=end]
                 for k in KINDS}
        owners={}; assignment={}
        def augment(i,seen):
            for j in choices[ops[i]['kind']]:
                if j in seen: continue
                seen.add(j)
                if j not in owners or augment(owners[j],seen):
                    owners[j]=i; assignment[i]=j; return True
            return False
        if all(augment(i,set()) for i in range(n)):
            times={ops[i]['id']:slots[j][0] for i,j in assignment.items()}
            ports={ops[i]['id']:slots[j][1] for i,j in assignment.items()}
            return finish_schedule(graph,times,ports,'ports')
    raise RuntimeError('No all-ready matching')


def recurrence(graph):
    ops=graph['operations']; last=ops[-1]; first=ops[0]
    closing=gap(last['bypass_kind'],first['bypass_kind'])
    inner=sum(gap(a['bypass_kind'],b['bypass_kind']) for a,b in zip(ops,ops[1:]))
    period=inner+closing
    return {'instructions_per_iteration':len(ops),'internal_separations':inner,'closing_separation':closing,
            'period_cycles':period,'cycles_per_instruction':period/len(ops),
            'instructions_per_cycle_bound':len(ops)/period,
            'iterations_per_cycle_bound':1/period,
            'unit_reference_sum':sum(o['eu_latency'] for o in ops),
            'bypass_sum_including_closure':sum(BYPASS[a['bypass_kind']][b['bypass_kind']] for a,b in zip(ops,ops[1:]+ops[:1]))}


def audit(run):
    # Reconstruct the issue map from the trace; then validate all RAW and resource constraints.
    graph=run['graph']; known={}; count=0
    for row in run['trace']:
        used=set()
        for id in row['issued']:
            assert id not in known; known[id]=row['cycle']
            if run['mode']=='ports':
                p=run['port_assignment'][id]; op=next(o for o in graph['operations'] if o['id']==id)
                assert p in op['ports'] and p not in used; used.add(p)
                count+=2
    assert known==run['issue']
    for e in graph['edges']:
        assert known[e['consumer']]>=known[e['producer']]+e['separation']; count+=1
    assert run['summary']['reference_finish_cycle']==max(known[o['id']]+o['eu_latency'] for o in graph['operations'])
    return count+1


def verify(graphs,runs):
    checks=sum(audit(r) for r in runs.values())
    assert [len(graphs[s]['operations']) for s in 'ABCD']==[10,10,16,20]
    assert gap('ADD','ADD')==2 and gap('ADD','MUL')==4 and gap('SHUF','MUL')==2
    assert gap('MUL','FMA')==4 and gap('FMA','ADD')==4
    assert recurrence(graphs['D'])['period_cycles']==75
    assert recurrence(parse(RAW['D'],'D',True))['period_cycles']==70
    assert runs['D_two_iterations_ports']['issue']['D21']==75
    assert runs['D_two_iterations_ports']['summary']['reference_finish_cycle']==150
    assert runs['A_dependency']['issue']['A10']==31 and runs['B_dependency']['issue']['B10']==29
    # Every FMA explicitly reads the previous destination, including every recurrence FMA.
    for g in graphs.values():
        for o in g['operations']:
            if o['kind']=='FMA': assert o['sources'][0]['register']==o['dest']
    for i in (2,6,10,14,18):
        o=graphs['D']['operations'][i-1]
        assert o['kind']=='FMA' and o['sources'][0]['producer']=='D'+str(i-1).zfill(2)
    # The advertised independent C2/C3 blocks actually contain cross-chain RAW edges.
    assert any(e['producer']=='C03' and e['consumer']=='C09' for e in graphs['C']['edges'])
    assert any(e['producer']=='C06' and e['consumer']=='C12' for e in graphs['C']['edges'])
    assert any(e['producer']=='C11' and e['consumer']=='C16' for e in graphs['C']['edges'])
    rng=random.Random(231053)
    for case in range(120):
        lines=[]
        for _ in range(rng.randint(4,35)):
            op=rng.choice(list(BY_MNEMONIC)); registers=[rng.randrange(8) for _ in range(3)]
            line=op+' '+', '.join('ymm'+str(r) for r in registers)
            if op=='vshufps': line+=', 0x4E'
            lines.append(line)
        g=parse('\n'.join(lines),'R'); a=earliest(g); b=schedule_ports(g)
        checks+=audit(a)+audit(b)
        assert b['summary']['reference_finish_cycle']>=a['summary']['reference_finish_cycle']
    return {'status':'PASS','random_graphs':120,'legality_checks':checks,
            'original_instructions':56,'D_period_cycles':75,'experiments':len(runs)}


def write_json(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')


def write_csv(path,rows,fields):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)


def experiments():
    graphs={s:parse(RAW[s],s) for s in 'ABCD'}; runs={}
    for s,g in graphs.items():
        runs[s+'_dependency']=earliest(g); runs[s+'_ports']=schedule_ports(g)
        alternative=parse(RAW[s],s,True)
        runs[s+'_FMA_mapping_dependency']=earliest(alternative)
        runs[s+'_FMA_mapping_ports']=schedule_ports(alternative)
    for n in (2,4,8,12,16): runs['D_independent_chains_'+str(n)]=schedule_ports(clone_graph(graphs['D'],n))
    runs['D_two_iterations_ports']=schedule_ports(parse(RAW['D']+'\n'+RAW['D'],'D'))
    runs['D_independent_operations']=schedule_all_ready(clone_graph(graphs['D'],1,True))
    runs['D_independent_operations_15mixes']=schedule_all_ready(clone_graph(graphs['D'],15,True))
    return graphs,runs


def save(out,graphs,runs):
    write_json(out/'reference_constants.json',{'references':REFERENCES,'instructions':INFO,'bypass':BYPASS})
    write_json(out/'all_summaries.json',{n:r['summary'] for n,r in runs.items()})
    write_json(out/'D_recurrence.json',recurrence(graphs['D']))
    write_json(out/'D_FMA_mapping_recurrence.json',recurrence(parse(RAW['D'],'D',True)))
    for s,g in graphs.items():
        write_json(out/('stream_'+s+'.json'),g)
        (out/('stream_'+s+'.asm')).write_text('; Stream '+s+'\n'+RAW[s]+'\n',encoding='utf-8')
        write_csv(out/('edges_'+s+'.csv'),g['edges'],list(g['edges'][0]))
    for name,r in runs.items():
        write_json(out/name/'schedule.json',r)
        write_csv(out/name/'cycles.csv',[{'cycle':row['cycle'],'port0':row['ports'].get('0','-'),
                  'port1':row['ports'].get('1','-'),'port5':row['ports'].get('5','-'),
                  'issued':';'.join(row['issued'])} for row in r['trace']],['cycle','port0','port1','port5','issued'])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=Path('exp10_results'))
    p.add_argument('--verify',action='store_true'); args=p.parse_args()
    graphs,runs=experiments(); save(args.output,graphs,runs)
    if args.verify: print(json.dumps(verify(graphs,runs),indent=2))
    print('Completed four separate streams and',len(runs),'timing/overlap experiments.')
    for s in 'ABCD':
        r=runs[s+'_ports']; print(s,'last issue',r['summary']['last_issue_cycle'],
                                  'reference finish',r['summary']['reference_finish_cycle'])


if __name__=='__main__': main()
