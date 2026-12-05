"""Execute a trusted assignment notebook top-to-bottom without requiring Jupyter.

Usage: python run_notebook.py [notebook.ipynb]
Only run notebooks you trust: code cells execute Python code on your computer.
"""
from pathlib import Path
import base64
import contextlib
import io
import json
import os
import sys
import time

os.environ.setdefault('MPLBACKEND','Agg')
os.environ.setdefault('OMP_NUM_THREADS','1')
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('MKL_NUM_THREADS','1')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def run(path):
    path=Path(path).resolve()
    os.chdir(path.parent)
    nb=json.loads(path.read_text())
    namespace={'__name__':'__main__'}
    count=0
    started=time.perf_counter()
    for i,cell in enumerate(nb['cells']):
        if cell['cell_type']!='code':continue
        count+=1;cell['execution_count']=count;cell['outputs']=[]
        stream=io.StringIO();stderr=io.StringIO()
        def capture_show(*args,**kwargs):
            for n in plt.get_fignums():
                fig=plt.figure(n);buf=io.BytesIO()
                fig.savefig(buf,format='png',dpi=110,bbox_inches='tight')
                cell['outputs'].append({'output_type':'display_data','metadata':{},
                    'data':{'image/png':base64.b64encode(buf.getvalue()).decode(),
                            'text/plain':['<Matplotlib figure>']}})
        plt.show=capture_show
        src=cell['source'];src=''.join(src) if isinstance(src,list) else src
        with contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stderr):
            exec(compile(src,f'{path.name}:cell_{i+1}','exec'),namespace)
        if stream.getvalue():cell['outputs'].insert(0,{'output_type':'stream','name':'stdout','text':stream.getvalue()})
        if stderr.getvalue():cell['outputs'].append({'output_type':'stream','name':'stderr','text':stderr.getvalue()})
        print(f'Executed code cell {count}',flush=True)
    path.write_text(json.dumps(nb,indent=1))
    print(f'Completed {count} code cells in {time.perf_counter()-started:.2f}s',flush=True)
    return nb

if __name__=='__main__':
    default = Path('naive-bayes-and-clustering.ipynb')
    if not default.is_file():
        default = next(Path.cwd().glob('Naive_Bayes_and_Clustering_*.ipynb'), None)
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else default
    if target is None:
        raise SystemExit('Pass the assignment notebook path.')
    run(target)
