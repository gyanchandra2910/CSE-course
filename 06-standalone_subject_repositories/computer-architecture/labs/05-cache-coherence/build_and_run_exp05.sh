#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

g++ --version | tee exp05_build_information.txt
echo "Compiler command: g++ -O3 -std=c++17 -pthread -march=native exp05_cache_coherence.cpp -o exp05_cache_coherence" | tee -a exp05_build_information.txt
g++ -O3 -std=c++17 -pthread -march=native exp05_cache_coherence.cpp -o exp05_cache_coherence
./exp05_cache_coherence
cp exp05_build_information.txt exp05_results/exp05_build_information.txt
zip -r -q exp05_results.zip exp05_results
echo "Final file ready: exp05_results.zip"
