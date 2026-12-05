# Computer Architecture

Coursework for CS6102 at IIITDM Kancheepuram. The collection covers cache design, instruction-level parallelism, processor pipelines, and distributed resource composition.

## Course material

- [Syllabus](course/syllabus.pdf)
- [Design activity paper, 11 November 2026](course/design-activity-2026-11-11.pdf)
- [Lecture slides](slides/README.md)
- [Computer Architecture study guide in Hinglish](notes/hinglish-study-guide.pdf)

## Labs

| Lab | Topic | Implementation |
| --- | --- | --- |
| 01 | [Direct-mapped cache](labs/01-direct-mapped-cache/) | Python |
| 02 | [Two-way set-associative cache and miss classification](labs/02-set-associative-cache/) | Python |
| 03 | [Multi-level cache and workload locality](labs/03-multilevel-cache/) | Python |
| 04 | [Cache optimization, prefetching, and MSHRs](labs/04-cache-optimization/) | Python |
| 05 | [Cache coherence and false sharing](labs/05-cache-coherence/) | C++ |
| 06 | [Instruction decoding on Golden Cove](labs/06-golden-cove-decoder/) | C++ |
| 07 | [Out-of-order execution and retirement](labs/07-decode-to-retirement/) | Python |
| 08 | [Scheduling in the out-of-order backend](labs/08-out-of-order-backend/) | Python |
| 09 | [VLIW instruction scheduling](labs/09-vliw-scheduling/) | Python |
| 10 | [Result delivery and forwarding](labs/10-result-delivery/) | Python |

See the [lab run guide](labs/README.md) for commands, dependencies, and saved results.

## DistriArch project

DistriArch is a C++20 simulator for dynamically composing CPU, memory, storage, and accelerator resources. It includes a React dashboard, experiment configs, recorded traces, and tests. [Project guide](projects/distriarch/README.md)

## Reading

- John L. Hennessy and David A. Patterson, [*Computer Architecture: A Quantitative Approach*, sixth edition](https://www.educate.elsevier.com/book/details/9780128119051).
- Gunavaran Brihadiswaran, [*Taxonomy of Cache Misses*](https://medium.com/the-high-performance-computing-forum/taxonomy-of-cache-misses-e9865e5301ea).
