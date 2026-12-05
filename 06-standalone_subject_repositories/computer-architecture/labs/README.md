# Lab run guide

Each lab directory contains its simulator or benchmark. Labs 04–10 also include the assignment handout.

## Python labs

Use Python 3.10 or newer, or Python 3.11 or newer for Lab 04. Run each command from the corresponding lab directory.

| Lab | Command |
| --- | --- |
| 01 | `python direct_mapped_cache.py` |
| 02 | `python set_associative_cache.py` |
| 03 | `python multilevel_cache.py --quick --output-dir run-results` |
| 04 | `python cache_optimization.py --quick --output-dir run-results` |
| 07 | `python exp07_simulator.py --output-dir run-results` |
| 08 | `python exp08_simulator.py --qa --output-dir run-results` |
| 09 | `python exp09_vliw.py --verify --output run-results` |
| 10 | `python exp10_result_delivery.py --verify --output run-results` |

Install Matplotlib before running Lab 04. From its directory, run `python -m pip install -r requirements.txt`. Labs 03 and 04 use smaller workloads with `--quick`. Omit it to run the full experiments.

For Lab 07, `python exp07_simulator.py --self-test` runs the built-in experiments and their validation checks in a temporary directory.

## C++ labs

Use a recent GCC compiler with C++17 support. Lab 05 provides [a Windows build-and-run script](05-cache-coherence/build_and_run_exp05.bat) and [a Bash script](05-cache-coherence/build_and_run_exp05.sh). For a manual build, run the following in the Lab 05 directory.

```powershell
g++ -std=c++17 -O3 -pthread exp05_cache_coherence.cpp -o exp05_cache_coherence.exe
./exp05_cache_coherence.exe --help
```

For Lab 06, run the following from its directory.

```powershell
g++ -std=c++17 -O2 exp06_golden_cove_decoder.cpp -o exp06_golden_cove_decoder.exe
./exp06_golden_cove_decoder.exe --help
```

## Saved results

- [Lab 03 cache configuration and phase results](03-multilevel-cache/exp03_results/)
- [Lab 04 cache optimization results and figures](04-cache-optimization/exp04_results/)
- [Lab 05 cache coherence results and plots](05-cache-coherence/recorded-results/)
- [Lab 08 out-of-order backend traces and plots](08-out-of-order-backend/recorded-results/)
