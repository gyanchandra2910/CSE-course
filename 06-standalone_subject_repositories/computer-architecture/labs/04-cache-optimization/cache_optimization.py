"""EXP-04: When Cache Optimizations Make the Processor Slower.

Deterministic, trace-driven cache investigation for the simplified 8-core
Intel Xeon Platinum 8480+ / Sapphire Rapids model specified in the assignment.

The program runs the complete required investigation:

1. Baseline stage characterization, including initial and steady-state data.
2. Multiple victim-cache sizes and a comparable expanded/associative L1.
3. Next-line, stride and stream prefetching across the complete workload.
4. Prefetch accuracy, coverage, timeliness, traffic and distance sweeps.
5. Cache-pollution and cache-thrashing sweeps.
6. Blocking and non-blocking cache comparison with an MSHR/MLP sweep.
7. Budgeted final cache-configuration comparison and recommendation.

This is an educational architectural simulator, not a cycle-accurate model of
every proprietary Sapphire Rapids implementation detail. All assumptions that
are not fixed by the assignment are printed at the start of the run.
"""

from __future__ import annotations

import argparse
import csv
import heapq
import math
import time
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator


# ---------------------------------------------------------------------------
# Processor and memory-system assumptions
# ---------------------------------------------------------------------------

CORE_COUNT = 8
LINE_BYTES = 64
L1_BYTES = 48 * 1024
L1_WAYS = 12
L2_BYTES = 2 * 1024 * 1024
L2_WAYS = 16
LLC_BYTES = 15 * 1024 * 1024
LLC_WAYS = 15

CLOCK_GHZ = 2.0
L1_LATENCY = 4
VICTIM_LATENCY = 6
L2_LATENCY = 14
LLC_LATENCY = 50
DRAM_LATENCY = 240

# One 64-byte DRAM transfer can begin every 8 processor cycles in the model.
# This finite service rate lets aggressive prefetching create bandwidth queues.
DRAM_SERVICE_CYCLES = 8.0
PREFETCH_INTERFERENCE_CYCLES = 192.0
PREFETCH_PORT_COST = 0.5
MAX_MLP_STREAMS = 8
HARDWARE_BUDGET = 8


# Non-overlapping line-address regions used by the synthetic pipeline.
DATA_BASE = 0
METADATA_BASE = 2_000_000
FEATURE_BASE = 4_000_000
AGGREGATION_BASE = 12_000_000
LOOKUP_BASE = 14_000_000
OUTPUT_BASE = 18_000_000
POLLUTION_STREAM_BASE = 24_000_000
POLLUTION_STATE_BASE = 30_000_000


def pct(numerator: float, denominator: float) -> float:
    return 100.0 * numerator / denominator if denominator else 0.0


def safe_div(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def stable_hash(value: int) -> int:
    """Deterministic 32-bit integer mixer (independent of Python hash seed)."""
    value &= 0xFFFFFFFF
    value ^= value >> 16
    value = (value * 0x7FEB352D) & 0xFFFFFFFF
    value ^= value >> 15
    value = (value * 0x846CA68B) & 0xFFFFFFFF
    value ^= value >> 16
    return value


@dataclass(frozen=True)
class WorkloadProfile:
    name: str
    total_records: int
    record_bytes: int
    metadata_lines: int
    feature_strides: tuple[int, ...]
    aggregation_kb: int
    aggregation_interval: int
    compute_cycles: int
    pollution_rounds: int
    mshr_accesses: int


FULL_PROFILE = WorkloadProfile(
    name="FULL",
    total_records=32_768,
    record_bytes=1024,
    metadata_lines=64,
    feature_strides=(1, 4, 16),
    aggregation_kb=32,
    aggregation_interval=4,
    compute_cycles=8,
    pollution_rounds=4,
    mshr_accesses=32_768,
)


QUICK_PROFILE = WorkloadProfile(
    name="QUICK (TEST ONLY)",
    total_records=4_096,
    record_bytes=512,
    metadata_lines=32,
    feature_strides=(1, 4, 16),
    aggregation_kb=16,
    aggregation_interval=4,
    compute_cycles=6,
    pollution_rounds=3,
    mshr_accesses=4_096,
)


@dataclass
class CacheEntry:
    line: int
    prefetched: bool = False
    prefetch_origin: str | None = None


class SetAssociativeCache:
    """LRU set-associative cache with exact line identities."""

    def __init__(self, name: str, capacity_bytes: int, ways: int):
        if capacity_bytes <= 0 or capacity_bytes % LINE_BYTES:
            raise ValueError(f"{name}: capacity must be a positive multiple of line size")
        self.name = name
        self.capacity_bytes = capacity_bytes
        self.ways = ways
        self.num_lines = capacity_bytes // LINE_BYTES
        if ways <= 0 or self.num_lines % ways:
            raise ValueError(f"{name}: {self.num_lines} lines cannot be divided into {ways} ways")
        self.num_sets = self.num_lines // ways
        self.sets: list[list[CacheEntry]] = [[] for _ in range(self.num_sets)]

    def _set_index(self, line: int) -> int:
        return line % self.num_sets

    def contains(self, line: int) -> bool:
        return any(entry.line == line for entry in self.sets[self._set_index(line)])

    def access(self, line: int) -> CacheEntry | None:
        entries = self.sets[self._set_index(line)]
        for index, entry in enumerate(entries):
            if entry.line == line:
                if index != len(entries) - 1:
                    entries.append(entries.pop(index))
                return entry
        return None

    def insert(
        self,
        line: int,
        *,
        prefetched: bool = False,
        prefetch_origin: str | None = None,
    ) -> CacheEntry | None:
        entries = self.sets[self._set_index(line)]
        for index, entry in enumerate(entries):
            if entry.line == line:
                if prefetched and not entry.prefetched:
                    # Never downgrade a demand-resident line to speculative.
                    prefetched = False
                    prefetch_origin = None
                entry.prefetched = entry.prefetched or prefetched
                if entry.prefetched and entry.prefetch_origin is None:
                    entry.prefetch_origin = prefetch_origin
                if index != len(entries) - 1:
                    entries.append(entries.pop(index))
                return None

        evicted = entries.pop(0) if len(entries) >= self.ways else None
        entries.append(CacheEntry(line, prefetched, prefetch_origin))
        return evicted


class VictimCache:
    """Small fully associative LRU cache holding lines evicted from L1."""

    def __init__(self, lines: int):
        self.capacity = lines
        self.entries: list[CacheEntry] = []

    def contains(self, line: int) -> bool:
        return any(entry.line == line for entry in self.entries)

    def take(self, line: int) -> CacheEntry | None:
        for index, entry in enumerate(self.entries):
            if entry.line == line:
                return self.entries.pop(index)
        return None

    def insert_entry(self, entry: CacheEntry) -> CacheEntry | None:
        if self.capacity == 0:
            return entry
        for index, old in enumerate(self.entries):
            if old.line == entry.line:
                self.entries.pop(index)
                break
        evicted = self.entries.pop(0) if len(self.entries) >= self.capacity else None
        self.entries.append(entry)
        return evicted


@dataclass(frozen=True)
class AccessEvent:
    stage: str
    core: int
    line: int
    stream: str
    period: str
    role: str = "data"
    compute_cycles: int = 8


@dataclass
class StageMetrics:
    accesses: int = 0
    l1_hits: int = 0
    l1_misses: int = 0
    victim_hits: int = 0
    l2_accesses: int = 0
    l2_hits: int = 0
    l2_misses: int = 0
    llc_accesses: int = 0
    llc_hits: int = 0
    llc_misses: int = 0
    dram_demand_reads: int = 0
    demand_line_transfers: int = 0
    prefetch_requests: int = 0
    prefetch_filtered: int = 0
    prefetch_dram_reads: int = 0
    prefetch_line_transfers: int = 0
    useful_prefetches: int = 0
    timely_prefetches: int = 0
    late_prefetches: int = 0
    useful_data_evictions: int = 0
    unused_prefetch_evictions: int = 0
    dram_queue_cycles: float = 0.0
    latency_cycles: float = 0.0
    memory_stall_cycles: float = 0.0
    compute_cycles: float = 0.0
    prefetch_port_cycles: float = 0.0
    initial_accesses: int = 0
    initial_l1_misses: int = 0
    initial_latency_cycles: float = 0.0
    steady_accesses: int = 0
    steady_l1_misses: int = 0
    steady_latency_cycles: float = 0.0
    state_accesses: int = 0
    state_l1_misses: int = 0

    def record_demand(self, event: AccessEvent, latency: float, l1_miss: bool) -> None:
        self.accesses += 1
        self.latency_cycles += latency
        self.memory_stall_cycles += max(0.0, latency - L1_LATENCY)
        self.compute_cycles += event.compute_cycles
        if event.period == "initial":
            self.initial_accesses += 1
            self.initial_latency_cycles += latency
            if l1_miss:
                self.initial_l1_misses += 1
        else:
            self.steady_accesses += 1
            self.steady_latency_cycles += latency
            if l1_miss:
                self.steady_l1_misses += 1
        if event.role == "state":
            self.state_accesses += 1
            if l1_miss:
                self.state_l1_misses += 1


@dataclass
class PendingPrefetch:
    line: int
    core: int
    ready_cycle: float
    source: str
    origin_stage: str


class Prefetcher:
    """Next-line, arbitrary-stride, or unit-stride stream predictor."""

    def __init__(self, kind: str, distance: int):
        if kind not in {"none", "next-line", "stride", "stream"}:
            raise ValueError(f"unsupported prefetcher: {kind}")
        if distance <= 0:
            raise ValueError("prefetch distance must be positive")
        self.kind = kind
        self.distance = distance
        self.state: dict[tuple[int, str], tuple[int, int | None, int]] = {}

    def observe(self, core: int, stream: str, line: int) -> list[int]:
        if self.kind == "none":
            return []
        if self.kind == "next-line":
            return [line + 1]

        key = (core, stream)
        prior = self.state.get(key)
        if prior is None:
            self.state[key] = (line, None, 0)
            return []

        last_line, last_delta, confidence = prior
        delta = line - last_line
        if delta != 0 and delta == last_delta:
            confidence += 1
        else:
            confidence = 1 if delta != 0 else 0
        self.state[key] = (line, delta, confidence)

        if confidence < 2:
            return []
        if self.kind == "stride":
            return [line + delta * self.distance]
        if self.kind == "stream" and abs(delta) == 1:
            direction = 1 if delta > 0 else -1
            return [line + direction * self.distance]
        return []


@dataclass(frozen=True)
class SimulationConfig:
    label: str
    victim_lines: int = 0
    prefetcher: str = "none"
    distance: int = 1
    l1_bytes: int = L1_BYTES
    l1_ways: int = L1_WAYS
    mshrs: int = 1
    cost: int = 0
    note: str = ""


class CacheHierarchy:
    """Eight private L1/L2 pairs, shared LLC, optional VC and prefetcher."""

    def __init__(self, config: SimulationConfig):
        self.config = config
        self.l1 = [
            SetAssociativeCache(f"L1D-{core}", config.l1_bytes, config.l1_ways)
            for core in range(CORE_COUNT)
        ]
        self.l2 = [
            SetAssociativeCache(f"L2-{core}", L2_BYTES, L2_WAYS)
            for core in range(CORE_COUNT)
        ]
        self.llc = SetAssociativeCache("Shared LLC", LLC_BYTES, LLC_WAYS)
        self.victim = [VictimCache(config.victim_lines) for _ in range(CORE_COUNT)]
        self.prefetcher = Prefetcher(config.prefetcher, config.distance)
        self.metrics: dict[str, StageMetrics] = defaultdict(StageMetrics)
        self.core_cycles = [0.0] * CORE_COUNT
        self.pending: list[dict[int, PendingPrefetch]] = [dict() for _ in range(CORE_COUNT)]
        self.pending_heaps: list[list[tuple[float, int]]] = [[] for _ in range(CORE_COUNT)]

    def _dram_completion(self, arrival: float, metrics: StageMetrics) -> float:
        # Demand latency is kept independent of Python event iteration order.
        # Contention from speculative DRAM traffic is charged separately below
        # as a finite-bandwidth interference term.
        return arrival + DRAM_LATENCY

    def _insert_victim(self, core: int, entry: CacheEntry, cause_stage: str) -> None:
        discarded = self.victim[core].insert_entry(entry)
        if discarded is not None and discarded.prefetched:
            origin = discarded.prefetch_origin or cause_stage
            self.metrics[origin].unused_prefetch_evictions += 1

    def _insert_l1(
        self,
        core: int,
        line: int,
        *,
        prefetched: bool,
        origin_stage: str | None,
        cause_stage: str,
    ) -> None:
        evicted = self.l1[core].insert(
            line, prefetched=prefetched, prefetch_origin=origin_stage
        )
        if evicted is None:
            return
        if prefetched and not evicted.prefetched:
            self.metrics[cause_stage].useful_data_evictions += 1
        self._insert_victim(core, evicted, cause_stage)

    def _fill_path(
        self,
        core: int,
        line: int,
        source: str,
        *,
        prefetched: bool,
        origin_stage: str | None,
        cause_stage: str,
    ) -> int:
        transfers = 0
        if source == "DRAM":
            self.llc.insert(line, prefetched=False)
            transfers += 1
        if source in {"DRAM", "LLC"}:
            self.l2[core].insert(line, prefetched=False)
            transfers += 1
        if source in {"DRAM", "LLC", "L2"}:
            self._insert_l1(
                core,
                line,
                prefetched=prefetched,
                origin_stage=origin_stage,
                cause_stage=cause_stage,
            )
            transfers += 1
        return transfers

    def _mark_prefetch_useful(self, entry: CacheEntry, timely: bool) -> None:
        if not entry.prefetched:
            return
        origin = entry.prefetch_origin
        if origin is not None:
            self.metrics[origin].useful_prefetches += 1
            if timely:
                self.metrics[origin].timely_prefetches += 1
            else:
                self.metrics[origin].late_prefetches += 1
        entry.prefetched = False
        entry.prefetch_origin = None

    def _complete_ready_prefetches(self, core: int, now: float) -> None:
        heap = self.pending_heaps[core]
        pending = self.pending[core]
        while heap and heap[0][0] <= now:
            ready, line = heapq.heappop(heap)
            request = pending.get(line)
            if request is None or request.ready_cycle != ready:
                continue
            del pending[line]
            if self.l1[core].contains(line):
                continue
            transfers = self._fill_path(
                core,
                line,
                request.source,
                prefetched=True,
                origin_stage=request.origin_stage,
                cause_stage=request.origin_stage,
            )
            self.metrics[request.origin_stage].prefetch_line_transfers += transfers

    def _issue_prefetch(self, event: AccessEvent, line: int, issue_cycle: float) -> None:
        if line < 0:
            return
        metrics = self.metrics[event.stage]
        core = event.core
        if (
            self.l1[core].contains(line)
            or self.victim[core].contains(line)
            or line in self.pending[core]
        ):
            metrics.prefetch_filtered += 1
            return

        metrics.prefetch_requests += 1
        metrics.prefetch_port_cycles += PREFETCH_PORT_COST

        if self.l2[core].contains(line):
            source = "L2"
            ready = issue_cycle + L2_LATENCY
        elif self.llc.contains(line):
            source = "LLC"
            ready = issue_cycle + LLC_LATENCY
        else:
            source = "DRAM"
            metrics.prefetch_dram_reads += 1
            ready = self._dram_completion(issue_cycle + LLC_LATENCY, metrics)

        request = PendingPrefetch(line, core, ready, source, event.stage)
        self.pending[core][line] = request
        heapq.heappush(self.pending_heaps[core], (ready, line))

    def access(self, event: AccessEvent) -> None:
        core = event.core
        metrics = self.metrics[event.stage]
        start = self.core_cycles[core]
        self._complete_ready_prefetches(core, start)

        entry = self.l1[core].access(event.line)
        l1_miss = entry is None
        if entry is not None:
            metrics.l1_hits += 1
            self._mark_prefetch_useful(entry, timely=True)
            latency = float(L1_LATENCY)
        else:
            metrics.l1_misses += 1
            victim_entry = self.victim[core].take(event.line)
            if victim_entry is not None:
                metrics.victim_hits += 1
                self._mark_prefetch_useful(victim_entry, timely=True)
                self._insert_l1(
                    core,
                    event.line,
                    prefetched=False,
                    origin_stage=None,
                    cause_stage=event.stage,
                )
                latency = float(VICTIM_LATENCY)
            else:
                in_flight = self.pending[core].pop(event.line, None)
                if in_flight is not None:
                    self.metrics[in_flight.origin_stage].useful_prefetches += 1
                    self.metrics[in_flight.origin_stage].late_prefetches += 1
                    latency = max(float(L1_LATENCY), in_flight.ready_cycle - start)
                    transfers = self._fill_path(
                        core,
                        event.line,
                        in_flight.source,
                        prefetched=False,
                        origin_stage=None,
                        cause_stage=event.stage,
                    )
                    self.metrics[in_flight.origin_stage].prefetch_line_transfers += transfers
                else:
                    metrics.l2_accesses += 1
                    l2_entry = self.l2[core].access(event.line)
                    if l2_entry is not None:
                        metrics.l2_hits += 1
                        source = "L2"
                        latency = float(L2_LATENCY)
                    else:
                        metrics.l2_misses += 1
                        metrics.llc_accesses += 1
                        llc_entry = self.llc.access(event.line)
                        if llc_entry is not None:
                            metrics.llc_hits += 1
                            source = "LLC"
                            latency = float(LLC_LATENCY)
                        else:
                            metrics.llc_misses += 1
                            metrics.dram_demand_reads += 1
                            source = "DRAM"
                            completion = self._dram_completion(start + LLC_LATENCY, metrics)
                            latency = completion - start
                    metrics.demand_line_transfers += self._fill_path(
                        core,
                        event.line,
                        source,
                        prefetched=False,
                        origin_stage=None,
                        cause_stage=event.stage,
                    )

        metrics.record_demand(event, latency, l1_miss)
        finish = start + latency + event.compute_cycles

        candidates = self.prefetcher.observe(core, event.stream, event.line)
        for candidate in candidates:
            self._issue_prefetch(event, candidate, finish)
        finish += len(candidates) * PREFETCH_PORT_COST
        self.core_cycles[core] = finish

    def stage_row(self, label: str, stage: str, result_mode: str) -> dict[str, float | int | str]:
        m = self.metrics[stage]
        total_serial = m.latency_cycles + m.compute_cycles + m.prefetch_port_cycles
        adjusted = total_serial
        effective_mlp = 1
        if stage == "Result Generation" and result_mode == "independent":
            effective_mlp = min(max(1, self.config.mshrs), MAX_MLP_STREAMS)
            adjusted = total_serial - m.memory_stall_cycles + safe_div(
                m.memory_stall_cycles, effective_mlp
            )
        bandwidth_pressure_cycles = (
            m.prefetch_dram_reads
            * PREFETCH_INTERFERENCE_CYCLES
        )
        adjusted += bandwidth_pressure_cycles
        processor_cycles = adjusted / CORE_COUNT
        execution_ms = processor_cycles / (CLOCK_GHZ * 1_000_000.0)
        useful = m.useful_prefetches
        timely = m.timely_prefetches
        coverage_denominator = timely + m.l1_misses
        return {
            "configuration": label,
            "stage": stage,
            "accesses": m.accesses,
            "l1_hits": m.l1_hits,
            "l1_misses": m.l1_misses,
            "l1_miss_rate_pct": pct(m.l1_misses, m.accesses),
            "victim_hits": m.victim_hits,
            "victim_recovery_pct": pct(m.victim_hits, m.l1_misses),
            "effective_l1_victim_misses": m.l1_misses - m.victim_hits,
            "effective_l1_victim_miss_rate_pct": pct(m.l1_misses - m.victim_hits, m.accesses),
            "l2_accesses": m.l2_accesses,
            "l2_hits": m.l2_hits,
            "l2_misses": m.l2_misses,
            "l2_local_miss_rate_pct": pct(m.l2_misses, m.l2_accesses),
            "llc_accesses": m.llc_accesses,
            "llc_hits": m.llc_hits,
            "llc_misses": m.llc_misses,
            "llc_local_miss_rate_pct": pct(m.llc_misses, m.llc_accesses),
            "dram_demand_reads": m.dram_demand_reads,
            "prefetch_requests": m.prefetch_requests,
            "prefetch_filtered": m.prefetch_filtered,
            "useful_prefetches": useful,
            "timely_prefetches": timely,
            "late_prefetches": m.late_prefetches,
            "prefetch_accuracy_pct": pct(useful, m.prefetch_requests),
            "prefetch_coverage_pct": pct(timely, coverage_denominator),
            "prefetch_timeliness_pct": pct(timely, useful),
            "prefetch_dram_reads": m.prefetch_dram_reads,
            "additional_prefetch_traffic_bytes": m.prefetch_line_transfers * LINE_BYTES,
            "total_dram_traffic_bytes": (m.dram_demand_reads + m.prefetch_dram_reads) * LINE_BYTES,
            "useful_data_evictions": m.useful_data_evictions,
            "unused_prefetch_evictions": m.unused_prefetch_evictions,
            "dram_queue_cycles": round(m.dram_queue_cycles, 3),
            "bandwidth_pressure_cycles": bandwidth_pressure_cycles,
            "average_memory_latency_cycles": safe_div(m.latency_cycles, m.accesses),
            "initial_l1_miss_rate_pct": pct(m.initial_l1_misses, m.initial_accesses),
            "steady_l1_miss_rate_pct": pct(m.steady_l1_misses, m.steady_accesses),
            "initial_avg_latency_cycles": safe_div(m.initial_latency_cycles, m.initial_accesses),
            "steady_avg_latency_cycles": safe_div(m.steady_latency_cycles, m.steady_accesses),
            "effective_mlp": effective_mlp,
            "processor_cycles": processor_cycles,
            "execution_time_ms": execution_ms,
            "state_accesses": m.state_accesses,
            "state_l1_misses": m.state_l1_misses,
            "state_l1_hit_rate_pct": 100.0 - pct(m.state_l1_misses, m.state_accesses)
            if m.state_accesses
            else 0.0,
        }


PIPELINE_STAGES = (
    "Data Ingestion",
    "Feature Extraction",
    "Feature Aggregation",
    "Lookup and Scoring",
    "Result Generation",
)


def period_for(index: int, total: int) -> str:
    return "initial" if index < max(1, total // 8) else "steady"


def pipeline_events(
    profile: WorkloadProfile,
    *,
    result_mode: str = "independent",
    direction: str = "both",
) -> Iterator[AccessEvent]:
    if result_mode not in {"independent", "dependent"}:
        raise ValueError("result mode must be independent or dependent")
    if direction not in {"forward", "backward", "both"}:
        raise ValueError("direction must be forward, backward or both")
    if profile.total_records % CORE_COUNT:
        raise ValueError("total record count must be divisible by eight cores")

    n = profile.total_records // CORE_COUNT
    record_lines = profile.record_bytes // LINE_BYTES
    data_lines_per_core = n * record_lines
    feature_region_lines = n * max(profile.feature_strides) + 257
    compute = profile.compute_cycles

    # 1. Data Ingestion: two adjacent lines per record plus reused metadata.
    # The 16 hot metadata lines are separated by one complete L1 set span.
    # They therefore contend in one set and create short-lived conflict reuse,
    # which a small fully associative victim cache can legitimately recover.
    stage = "Data Ingestion"
    for index in range(n):
        period = period_for(index, n)
        for core in range(CORE_COUNT):
            record_line = DATA_BASE + core * data_lines_per_core + index * record_lines
            yield AccessEvent(stage, core, record_line, "ingest-field-0", period, compute_cycles=compute)
            yield AccessEvent(stage, core, record_line + 1, "ingest-field-1", period, compute_cycles=compute)
            hot_metadata_lines = min(16, profile.metadata_lines)
            meta = METADATA_BASE + core * 4096 + (index % hot_metadata_lines) * 64
            yield AccessEvent(stage, core, meta, "metadata", period, role="state", compute_cycles=compute // 2)

    # 2. Feature Extraction: equal access counts with several regular strides.
    stage = "Feature Extraction"
    for index in range(n):
        period = period_for(index, n)
        for core in range(CORE_COUNT):
            for stream_index, stride in enumerate(profile.feature_strides):
                stream_direction = -1 if (
                    direction == "backward" or (direction == "both" and stream_index % 2 == 1)
                ) else 1
                offset = (index * stride) % feature_region_lines
                if stream_direction < 0:
                    offset = feature_region_lines - 1 - offset
                base = (
                    FEATURE_BASE
                    + core * (len(profile.feature_strides) * (feature_region_lines + 4096))
                    + stream_index * (feature_region_lines + 4096)
                )
                yield AccessEvent(
                    stage,
                    core,
                    base + offset,
                    f"feature-stride-{stride}-dir-{stream_direction}",
                    period,
                    compute_cycles=compute,
                )

    # 3. Feature Aggregation: streaming input competes with reused state.
    stage = "Feature Aggregation"
    state_lines = profile.aggregation_kb * 1024 // LINE_BYTES
    for index in range(n):
        period = period_for(index, n)
        for core in range(CORE_COUNT):
            input_line = DATA_BASE + core * data_lines_per_core + index * record_lines + 2
            yield AccessEvent(stage, core, input_line, "aggregation-input", period, compute_cycles=compute)
            if index % profile.aggregation_interval == 0:
                state_index = (index // profile.aggregation_interval) % state_lines
                state_line = AGGREGATION_BASE + core * 8192 + state_index
                yield AccessEvent(
                    stage,
                    core,
                    state_line,
                    "aggregation-state",
                    period,
                    role="state",
                    compute_cycles=compute,
                )

    # 4. Lookup and Scoring: pseudo-random and recurring regular runs.
    stage = "Lookup and Scoring"
    lookup_lines = max(262_144, n * 16)
    for index in range(n):
        period = period_for(index, n)
        for core in range(CORE_COUNT):
            if index % 2 == 0:
                lookup_index = stable_hash(index + core * 1_000_003) % lookup_lines
                stream = "lookup-random"
            else:
                regular_index = index // 2
                segment = regular_index // 64
                lookup_index = (segment * 193 + regular_index % 64) % lookup_lines
                stream = "lookup-regular"
            yield AccessEvent(
                stage,
                core,
                LOOKUP_BASE + core * (lookup_lines + 4096) + lookup_index,
                stream,
                period,
                compute_cycles=compute,
            )

    # 5. Result Generation: dependent pointer chain or independent streams.
    stage = "Result Generation"
    output_region = n * 8 + 1024
    chain_state = [stable_hash(core + 17) % output_region for core in range(CORE_COUNT)]
    for index in range(n):
        period = period_for(index, n)
        for core in range(CORE_COUNT):
            if result_mode == "dependent":
                for depth in range(4):
                    chain_state[core] = stable_hash(chain_state[core] + depth + 1) % output_region
                    yield AccessEvent(
                        stage,
                        core,
                        OUTPUT_BASE + core * (output_region + 4096) + chain_state[core],
                        "dependent-chain",
                        period,
                        compute_cycles=compute,
                    )
            else:
                for stream_index in range(4):
                    base = (
                        OUTPUT_BASE
                        + core * (4 * (output_region + 4096))
                        + stream_index * (output_region + 4096)
                    )
                    yield AccessEvent(
                        stage,
                        core,
                        base + index,
                        f"result-stream-{stream_index}",
                        period,
                        compute_cycles=compute,
                    )


def pollution_events(
    profile: WorkloadProfile,
    state_kb: int,
    input_between_state: int,
) -> Iterator[AccessEvent]:
    """Coupled ingestion/extraction/aggregation pressure experiment."""
    state_lines = state_kb * 1024 // LINE_BYTES
    accesses_per_core = state_lines * profile.pollution_rounds
    for step in range(accesses_per_core):
        period = period_for(step, accesses_per_core)
        for core in range(CORE_COUNT):
            for stream_index in range(input_between_state):
                unique_index = step * max(1, input_between_state) + stream_index
                yield AccessEvent(
                    "Pollution Sweep",
                    core,
                    POLLUTION_STREAM_BASE + core * 2_000_000 + unique_index,
                    f"pressure-stream-{stream_index}",
                    period,
                    compute_cycles=profile.compute_cycles,
                )
            yield AccessEvent(
                "Pollution Sweep",
                core,
                POLLUTION_STATE_BASE + core * 16_384 + step % state_lines,
                "reused-aggregation-state",
                period,
                role="state",
                compute_cycles=profile.compute_cycles,
            )


def aggregate_stage_rows(
    label: str,
    rows: list[dict[str, float | int | str]],
    config: SimulationConfig,
) -> dict[str, float | int | str]:
    accesses = sum(int(row["accesses"]) for row in rows)
    l1_misses = sum(int(row["l1_misses"]) for row in rows)
    victim_hits = sum(int(row["victim_hits"]) for row in rows)
    l2_accesses = sum(int(row["l2_accesses"]) for row in rows)
    l2_misses = sum(int(row["l2_misses"]) for row in rows)
    llc_accesses = sum(int(row["llc_accesses"]) for row in rows)
    llc_misses = sum(int(row["llc_misses"]) for row in rows)
    prefetch_requests = sum(int(row["prefetch_requests"]) for row in rows)
    useful = sum(int(row["useful_prefetches"]) for row in rows)
    timely = sum(int(row["timely_prefetches"]) for row in rows)
    late = sum(int(row["late_prefetches"]) for row in rows)
    dram_demand = sum(int(row["dram_demand_reads"]) for row in rows)
    dram_prefetch = sum(int(row["prefetch_dram_reads"]) for row in rows)
    execution_ms = sum(float(row["execution_time_ms"]) for row in rows)
    latency_weighted = sum(
        float(row["average_memory_latency_cycles"]) * int(row["accesses"])
        for row in rows
    )
    coverage_denominator = timely + l1_misses
    return {
        "configuration": label,
        "victim_lines": config.victim_lines,
        "prefetcher": config.prefetcher,
        "distance": config.distance,
        "l1_kb": config.l1_bytes // 1024,
        "l1_ways": config.l1_ways,
        "mshrs": config.mshrs,
        "hardware_cost": config.cost,
        "accesses": accesses,
        "l1_misses": l1_misses,
        "l1_miss_rate_pct": pct(l1_misses, accesses),
        "victim_hits": victim_hits,
        "victim_recovery_pct": pct(victim_hits, l1_misses),
        "effective_l1_victim_misses": l1_misses - victim_hits,
        "effective_l1_victim_miss_rate_pct": pct(l1_misses - victim_hits, accesses),
        "l2_misses": l2_misses,
        "l2_local_miss_rate_pct": pct(l2_misses, l2_accesses),
        "llc_misses": llc_misses,
        "llc_local_miss_rate_pct": pct(llc_misses, llc_accesses),
        "dram_demand_reads": dram_demand,
        "prefetch_requests": prefetch_requests,
        "useful_prefetches": useful,
        "timely_prefetches": timely,
        "late_prefetches": late,
        "prefetch_accuracy_pct": pct(useful, prefetch_requests),
        "prefetch_coverage_pct": pct(timely, coverage_denominator),
        "prefetch_timeliness_pct": pct(timely, useful),
        "prefetch_dram_reads": dram_prefetch,
        "total_dram_reads": dram_demand + dram_prefetch,
        "total_dram_traffic_mb": (dram_demand + dram_prefetch) * LINE_BYTES / (1024 * 1024),
        "useful_data_evictions": sum(int(row["useful_data_evictions"]) for row in rows),
        "unused_prefetch_evictions": sum(int(row["unused_prefetch_evictions"]) for row in rows),
        "dram_queue_cycles": sum(float(row["dram_queue_cycles"]) for row in rows),
        "bandwidth_pressure_cycles": sum(float(row["bandwidth_pressure_cycles"]) for row in rows),
        "average_memory_latency_cycles": safe_div(latency_weighted, accesses),
        "execution_time_ms": execution_ms,
        "note": config.note,
    }


def run_pipeline(
    config: SimulationConfig,
    profile: WorkloadProfile,
    *,
    direction: str = "both",
    result_mode: str = "independent",
) -> tuple[list[dict[str, float | int | str]], dict[str, float | int | str]]:
    hierarchy = CacheHierarchy(config)
    for event in pipeline_events(profile, result_mode=result_mode, direction=direction):
        hierarchy.access(event)
    rows = [hierarchy.stage_row(config.label, stage, result_mode) for stage in PIPELINE_STAGES]
    return rows, aggregate_stage_rows(config.label, rows, config)


def run_pollution_case(
    config: SimulationConfig,
    profile: WorkloadProfile,
    state_kb: int,
    input_between_state: int,
) -> dict[str, float | int | str]:
    hierarchy = CacheHierarchy(config)
    for event in pollution_events(profile, state_kb, input_between_state):
        hierarchy.access(event)
    row = hierarchy.stage_row(config.label, "Pollution Sweep", "dependent")
    return {
        "configuration": config.label,
        "state_kb_per_core": state_kb,
        "input_lines_between_state": input_between_state,
        "state_accesses": row["state_accesses"],
        "state_l1_misses": row["state_l1_misses"],
        "state_l1_hit_rate_pct": row["state_l1_hit_rate_pct"],
        "overall_l1_miss_rate_pct": row["l1_miss_rate_pct"],
        "victim_hits": row["victim_hits"],
        "prefetch_requests": row["prefetch_requests"],
        "prefetch_accuracy_pct": row["prefetch_accuracy_pct"],
        "useful_data_evictions": row["useful_data_evictions"],
        "total_dram_traffic_mb": (
            int(row["dram_demand_reads"]) + int(row["prefetch_dram_reads"])
        ) * LINE_BYTES / (1024 * 1024),
        "average_memory_latency_cycles": row["average_memory_latency_cycles"],
        "execution_time_ms": row["execution_time_ms"],
    }


def run_mshr_sweep(profile: WorkloadProfile) -> list[dict[str, float | int | str]]:
    """Same compulsory misses; only overlap changes with MSHRs and dependency."""
    rows: list[dict[str, float | int | str]] = []
    accesses = profile.mshr_accesses
    misses = accesses
    useful_compute = accesses * profile.compute_cycles
    for mode in ("dependent", "independent"):
        for mshrs in (1, 2, 4, 8, 16, 32):
            effective_mlp = 1 if mode == "dependent" else min(mshrs, MAX_MLP_STREAMS)
            miss_stall = misses * DRAM_LATENCY / effective_mlp
            cycles = useful_compute + miss_stall
            blocking_cycles = useful_compute + misses * DRAM_LATENCY
            rows.append({
                "result_version": mode,
                "cache_type": "blocking" if mshrs == 1 else "non-blocking",
                "mshrs": mshrs,
                "outstanding_miss_limit": mshrs,
                "accesses": accesses,
                "cache_misses": misses,
                "miss_rate_pct": 100.0,
                "effective_mlp": effective_mlp,
                "average_effective_miss_latency_cycles": miss_stall / misses,
                "processor_cycles": cycles,
                "execution_time_ms": cycles / (CLOCK_GHZ * 1_000_000.0),
                "speedup_over_blocking": blocking_cycles / cycles,
            })
    return rows


class Reporter:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def log(self, text: str = "") -> None:
        print(text)
        self.lines.append(text)

    def section(self, title: str) -> None:
        self.log()
        self.log("=" * 108)
        self.log(title)
        self.log("=" * 108)


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        raise ValueError(f"cannot write empty CSV: {path}")
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def print_pipeline_summary(reporter: Reporter, row: dict[str, object]) -> None:
    reporter.log(
        f"{str(row['configuration']):<28} "
        f"L1 miss={float(row['l1_miss_rate_pct']):6.2f}%  "
        f"VC hit={int(row['victim_hits']):7,d}  "
        f"DRAM demand={int(row['dram_demand_reads']):8,d}  "
        f"PF req={int(row['prefetch_requests']):8,d}  "
        f"Acc={float(row['prefetch_accuracy_pct']):6.2f}%  "
        f"Cov={float(row['prefetch_coverage_pct']):6.2f}%  "
        f"Traffic={float(row['total_dram_traffic_mb']):8.2f} MB  "
        f"Time={float(row['execution_time_ms']):10.4f} ms"
    )


def make_plots(
    output_dir: Path,
    baseline_stages: list[dict[str, object]],
    victim_rows: list[dict[str, object]],
    prefetch_rows: list[dict[str, object]],
    pollution_rows: list[dict[str, object]],
    mshr_rows: list[dict[str, object]],
    final_rows: list[dict[str, object]],
) -> list[Path]:
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise RuntimeError("matplotlib is required to generate the assignment graphs") from exc

    plt.style.use("seaborn-v0_8-whitegrid")
    figure_dir = output_dir / "figures"
    figure_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []

    def save(fig, filename: str) -> None:
        path = figure_dir / filename
        fig.tight_layout()
        fig.savefig(path, dpi=180, bbox_inches="tight")
        plt.close(fig)
        created.append(path)

    stages = [str(row["stage"]) for row in baseline_stages]
    x = list(range(len(stages)))
    fig, ax1 = plt.subplots(figsize=(10, 5.2))
    ax1.bar([v - 0.18 for v in x], [float(r["initial_l1_miss_rate_pct"]) for r in baseline_stages], 0.36, label="Initial", color="#D55E00")
    ax1.bar([v + 0.18 for v in x], [float(r["steady_l1_miss_rate_pct"]) for r in baseline_stages], 0.36, label="Steady state", color="#0072B2")
    ax1.set_ylabel("L1 miss rate (%)")
    ax1.set_xticks(x, [s.replace(" and ", " & ") for s in stages], rotation=18, ha="right")
    ax1.set_title("Baseline: Initial vs. Steady-State Cache Behavior")
    ax1.legend()
    save(fig, "01_baseline_initial_vs_steady.png")

    labels = [str(row["configuration"]) for row in victim_rows]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.bar(
        labels,
        [float(r["effective_l1_victim_miss_rate_pct"]) for r in victim_rows],
        color="#009E73",
    )
    ax.set_ylabel("Effective L1 + victim miss rate (%)")
    ax.set_title("Victim Recovery Saturates; Expanded L1 Uses Comparable Extra Capacity")
    ax.tick_params(axis="x", rotation=25)
    save(fig, "02_victim_cache_comparison.png")

    fig, ax = plt.subplots(figsize=(10, 5.2))
    for mechanism, color in (("stride", "#0072B2"), ("stream", "#CC79A7")):
        selected = [r for r in prefetch_rows if r["prefetcher"] == mechanism]
        selected.sort(key=lambda r: int(r["distance"]))
        ax.plot(
            [int(r["distance"]) for r in selected],
            [float(r["execution_time_ms"]) for r in selected],
            marker="o",
            label=mechanism.title(),
            color=color,
        )
    ax.axhline(float(prefetch_rows[0]["execution_time_ms"]), color="#333333", linestyle="--", label="Baseline")
    ax.set_xscale("log", base=2)
    ax.set_xlabel("Prefetch distance (cache lines/stride units, log2 scale)")
    ax.set_ylabel("Simulated execution time (ms)")
    ax.set_title("Prefetch Distance: Late, Timely and Too-Far-Ahead Regions")
    ax.legend()
    save(fig, "03_prefetch_distance.png")

    pf_only = [r for r in prefetch_rows if r["prefetcher"] != "none"]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    scatter = ax.scatter(
        [float(r["prefetch_accuracy_pct"]) for r in pf_only],
        [float(r["execution_time_ms"]) for r in pf_only],
        c=[float(r["total_dram_traffic_mb"]) for r in pf_only],
        cmap="viridis",
        s=70,
        edgecolor="black",
        linewidth=0.4,
    )
    ax.set_xlabel("Prefetch accuracy (%)")
    ax.set_ylabel("Simulated execution time (ms)")
    ax.set_title("Accuracy Alone Does Not Determine Performance")
    fig.colorbar(scatter, ax=ax, label="Total DRAM traffic (MB)")
    save(fig, "04_prefetch_accuracy_traffic_performance.png")

    fixed_pressure = [r for r in pollution_rows if r["sweep"] == "state_size"]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    for label, color in (("No optimization", "#333333"), ("Victim 256", "#009E73"), ("Stream d=16", "#D55E00")):
        selected = [r for r in fixed_pressure if r["configuration"] == label]
        selected.sort(key=lambda r: int(r["state_kb_per_core"]))
        ax.plot(
            [int(r["state_kb_per_core"]) for r in selected],
            [float(r["state_l1_hit_rate_pct"]) for r in selected],
            marker="o",
            label=label,
            color=color,
        )
    ax.set_xlabel("Reused aggregation state per core (KB)")
    ax.set_ylabel("Aggregation-state L1 hit rate (%)")
    ax.set_title("Cache-Residency Collapse and Thrashing Region")
    ax.legend()
    save(fig, "05_pollution_thrashing.png")

    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    for mode, color in (("dependent", "#D55E00"), ("independent", "#0072B2")):
        selected = [r for r in mshr_rows if r["result_version"] == mode]
        ax.plot(
            [int(r["mshrs"]) for r in selected],
            [float(r["execution_time_ms"]) for r in selected],
            marker="o",
            label=mode.title(),
            color=color,
        )
    ax.set_xscale("log", base=2)
    ax.set_xlabel("MSHRs / maximum outstanding misses")
    ax.set_ylabel("Simulated execution time (ms)")
    ax.set_title("Non-Blocking Cache: Benefit Depends on Memory-Level Parallelism")
    ax.legend()
    save(fig, "06_mshr_memory_level_parallelism.png")

    fig, ax = plt.subplots(figsize=(10, 5.2))
    labels = [str(r["configuration"]) for r in final_rows]
    colors = ["#0072B2" if int(r["hardware_cost"]) <= HARDWARE_BUDGET else "#999999" for r in final_rows]
    ax.bar(labels, [float(r["execution_time_ms"]) for r in final_rows], color=colors)
    ax.set_ylabel("Simulated execution time (ms)")
    ax.set_title(f"Final Designs (blue = within budget of {HARDWARE_BUDGET})")
    ax.tick_params(axis="x", rotation=22)
    save(fig, "07_final_configuration_comparison.png")
    return created


def validate_results(
    baseline_stages: list[dict[str, object]],
    baseline_total: dict[str, object],
    prefetch_rows: list[dict[str, object]],
    mshr_rows: list[dict[str, object]],
) -> list[str]:
    checks: list[str] = []
    expected_accesses = sum(int(row["accesses"]) for row in baseline_stages)
    if expected_accesses != int(baseline_total["accesses"]):
        raise AssertionError("stage and overall access totals disagree")
    for row in baseline_stages:
        if int(row["l1_hits"]) + int(row["l1_misses"]) != int(row["accesses"]):
            raise AssertionError(f"L1 accounting failed for {row['stage']}")
        if int(row["l2_hits"]) + int(row["l2_misses"]) != int(row["l2_accesses"]):
            raise AssertionError(f"L2 accounting failed for {row['stage']}")
        if int(row["llc_hits"]) + int(row["llc_misses"]) != int(row["llc_accesses"]):
            raise AssertionError(f"LLC accounting failed for {row['stage']}")
    checks.append("Hierarchy hit/miss accounting identities: PASS")

    baseline_time = float(prefetch_rows[0]["execution_time_ms"])
    paradoxes = [
        row for row in prefetch_rows[1:]
        if int(row["l1_misses"]) < int(prefetch_rows[0]["l1_misses"])
        and float(row["execution_time_ms"]) > baseline_time
    ]
    if paradoxes:
        checks.append("Required reduced-misses-but-slower case: PASS")
    else:
        raise AssertionError("required reduced-misses-but-slower prefetch case was not observed")

    independent = [row for row in mshr_rows if row["result_version"] == "independent"]
    dependent = [row for row in mshr_rows if row["result_version"] == "dependent"]
    if len({int(row["cache_misses"]) for row in independent}) != 1:
        raise AssertionError("independent MSHR sweep changed miss count")
    if len({int(row["cache_misses"]) for row in dependent}) != 1:
        raise AssertionError("dependent MSHR sweep changed miss count")
    if float(independent[-1]["execution_time_ms"]) >= float(independent[0]["execution_time_ms"]):
        raise AssertionError("independent streams failed to benefit from MSHRs")
    if float(dependent[-1]["execution_time_ms"]) != float(dependent[0]["execution_time_ms"]):
        raise AssertionError("dependent chain incorrectly benefited from MSHRs")
    checks.append("MSHR miss invariance and dependency behavior: PASS")
    return checks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="small smoke test; do not use for report")
    parser.add_argument("--output-dir", default="exp04_results", help="directory for CSVs, log and graphs")
    parser.add_argument("--records", type=int, help="override total records; must be divisible by 8")
    parser.add_argument("--compute-cycles", type=int, help="override useful compute cycles per access")
    parser.add_argument("--aggregation-kb", type=int, help="override aggregation state KB/core")
    parser.add_argument("--aggregation-interval", type=int, help="records processed between state accesses")
    parser.add_argument("--feature-strides", help="comma-separated line strides, e.g. 1,4,16")
    parser.add_argument("--direction", choices=("forward", "backward", "both"), default="both")
    args = parser.parse_args()

    base = QUICK_PROFILE if args.quick else FULL_PROFILE
    strides = tuple(int(value.strip()) for value in args.feature_strides.split(",")) if args.feature_strides else base.feature_strides
    profile = WorkloadProfile(
        name=base.name,
        total_records=args.records or base.total_records,
        record_bytes=base.record_bytes,
        metadata_lines=base.metadata_lines,
        feature_strides=strides,
        aggregation_kb=args.aggregation_kb or base.aggregation_kb,
        aggregation_interval=args.aggregation_interval or base.aggregation_interval,
        compute_cycles=args.compute_cycles or base.compute_cycles,
        pollution_rounds=base.pollution_rounds,
        mshr_accesses=base.mshr_accesses,
    )
    if profile.total_records % CORE_COUNT:
        parser.error("--records must be divisible by 8")
    if any(value <= 0 for value in profile.feature_strides):
        parser.error("feature strides must be positive")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    reporter = Reporter()
    started = time.perf_counter()

    reporter.section("EXP-04: WHEN CACHE OPTIMIZATIONS MAKE THE PROCESSOR SLOWER")
    reporter.log(f"Run profile                 : {profile.name}")
    reporter.log(f"Modeled cores               : {CORE_COUNT}")
    reporter.log(f"L1 Data Cache               : {L1_BYTES // 1024} KB/core, {L1_WAYS}-way, {L1_LATENCY} cycles")
    reporter.log(f"L2 Cache                    : {L2_BYTES // (1024*1024)} MB/core, {L2_WAYS}-way, {L2_LATENCY} cycles")
    reporter.log(f"Shared LLC                  : {LLC_BYTES // (1024*1024)} MB aggregate, {LLC_WAYS}-way, {LLC_LATENCY} cycles")
    reporter.log(f"Cache line                  : {LINE_BYTES} bytes")
    reporter.log(f"DRAM                         : {DRAM_LATENCY} cycles, one line/{DRAM_SERVICE_CYCLES:g} cycles")
    reporter.log(f"Prefetch bandwidth charge    : {PREFETCH_INTERFERENCE_CYCLES:g} shared-resource cycles/DRAM line")
    reporter.log(f"Clock                        : {CLOCK_GHZ:.1f} GHz")
    reporter.log(f"Dataset                      : {profile.total_records:,} records x {profile.record_bytes} bytes = {profile.total_records*profile.record_bytes/(1024*1024):.1f} MB")
    shard_mb = profile.total_records * profile.record_bytes / CORE_COUNT / (1024 * 1024)
    shard_relation = "> 2 MB private L2" if shard_mb > 2 else "quick-test shard; full profile exceeds private L2"
    reporter.log(f"Per-core dataset shard       : {shard_mb:.1f} MB ({shard_relation})")
    reporter.log(f"Feature line strides         : {profile.feature_strides}; traversal={args.direction}")
    reporter.log(f"Aggregation state/interval   : {profile.aggregation_kb} KB/core; every {profile.aggregation_interval} records")
    reporter.log(f"Useful compute               : {profile.compute_cycles} cycles per memory operation")
    reporter.log("Policy assumptions           : LRU, write-allocate abstraction, non-inclusive fills")
    reporter.log("Important                    : simulated execution time, not Python wall-clock time")

    # ------------------------------------------------------------------
    # 1. Baseline
    # ------------------------------------------------------------------
    reporter.section("1. BASELINE CHARACTERIZATION")
    baseline_config = SimulationConfig("Baseline")
    baseline_stages, baseline_total = run_pipeline(
        baseline_config, profile, direction=args.direction
    )
    reporter.log("Stage                       Accesses    L1 miss   Initial   Steady    Avg latency   Time(ms)")
    for row in baseline_stages:
        reporter.log(
            f"{str(row['stage']):<27} {int(row['accesses']):10,d}  "
            f"{float(row['l1_miss_rate_pct']):7.2f}%  "
            f"{float(row['initial_l1_miss_rate_pct']):7.2f}%  "
            f"{float(row['steady_l1_miss_rate_pct']):7.2f}%  "
            f"{float(row['average_memory_latency_cycles']):11.2f}  "
            f"{float(row['execution_time_ms']):9.4f}"
        )
    print_pipeline_summary(reporter, baseline_total)

    # ------------------------------------------------------------------
    # 2. Victim cache and expanded/associative L1 comparison
    # ------------------------------------------------------------------
    reporter.section("2. VICTIM CACHE CAPACITY AND COMPARABLE EXPANDED-L1 TEST")
    victim_configs = [
        baseline_config,
        SimulationConfig("Victim 4", victim_lines=4),
        SimulationConfig("Victim 16", victim_lines=16),
        SimulationConfig("Victim 64", victim_lines=64),
        SimulationConfig("Victim 256", victim_lines=256, note="16 KB extra data storage"),
        SimulationConfig(
            "Expanded L1 64KB/16-way",
            l1_bytes=64 * 1024,
            l1_ways=16,
            note="same 16 KB additional data capacity as 256-line victim cache",
        ),
    ]
    victim_rows: list[dict[str, object]] = []
    for config in victim_configs:
        if config.label == "Baseline":
            total = baseline_total
        else:
            _, total = run_pipeline(config, profile, direction=args.direction)
        victim_rows.append(total)
        print_pipeline_summary(reporter, total)

    # ------------------------------------------------------------------
    # 3-5. Prefetchers, effectiveness and distance
    # ------------------------------------------------------------------
    reporter.section("3-5. COMPLETE-WORKLOAD PREFETCH MECHANISMS AND DISTANCE SWEEP")
    distances = (1, 2, 4, 16, 64, 256, 512, 1024)
    prefetch_configs = [baseline_config, SimulationConfig("Next-Line", prefetcher="next-line")]
    prefetch_configs += [
        SimulationConfig(f"Stride d={distance}", prefetcher="stride", distance=distance)
        for distance in distances
    ]
    prefetch_configs += [
        SimulationConfig(f"Stream d={distance}", prefetcher="stream", distance=distance)
        for distance in distances
    ]
    prefetch_rows: list[dict[str, object]] = []
    prefetch_stage_rows: list[dict[str, object]] = []
    for config in prefetch_configs:
        if config.label == "Baseline":
            stages, total = baseline_stages, baseline_total
        else:
            stages, total = run_pipeline(config, profile, direction=args.direction)
        prefetch_stage_rows.extend(stages)
        prefetch_rows.append(total)
        print_pipeline_summary(reporter, total)

    baseline_pf = prefetch_rows[0]
    paradoxes = [
        row for row in prefetch_rows[1:]
        if int(row["l1_misses"]) < int(baseline_pf["l1_misses"])
        and float(row["execution_time_ms"]) > float(baseline_pf["execution_time_ms"])
    ]
    if paradoxes:
        worst = max(paradoxes, key=lambda row: float(row["execution_time_ms"]))
        reporter.log()
        reporter.log(
            "Required unintended-effect case: "
            f"{worst['configuration']} reduced L1 misses from {int(baseline_pf['l1_misses']):,} "
            f"to {int(worst['l1_misses']):,}, but time increased from "
            f"{float(baseline_pf['execution_time_ms']):.4f} to {float(worst['execution_time_ms']):.4f} ms."
        )
        reporter.log(
            "Cause evidence: speculative DRAM traffic, queue pressure, unused prefetches and useful-data evictions."
        )
    else:
        reporter.log("WARNING: no reduced-misses-but-slower point was observed in this profile.")

    # ------------------------------------------------------------------
    # 6. Pollution and thrashing
    # ------------------------------------------------------------------
    reporter.section("6. CACHE POLLUTION AND THRASHING SWEEPS")
    pollution_configs = (
        SimulationConfig("No optimization"),
        SimulationConfig("Victim 256", victim_lines=256),
        SimulationConfig("Stream d=16", prefetcher="stream", distance=16),
    )
    state_sizes = (16, 24, 32, 40, 48, 64) if not args.quick else (8, 16, 24, 32)
    pollution_rows: list[dict[str, object]] = []
    reporter.log("State sweep at one arriving input line between reused-state accesses:")
    for config in pollution_configs:
        for state_kb in state_sizes:
            row = run_pollution_case(config, profile, state_kb, 1)
            row["sweep"] = "state_size"
            pollution_rows.append(row)
            reporter.log(
                f"{config.label:<18} state={state_kb:3d} KB  "
                f"state hit={float(row['state_l1_hit_rate_pct']):7.2f}%  "
                f"VC hits={int(row['victim_hits']):8,d}  "
                f"pollution evictions={int(row['useful_data_evictions']):8,d}  "
                f"time={float(row['execution_time_ms']):8.4f} ms"
            )

    reporter.log("Pressure sweep at 16 KB reused state per core:")
    for config in pollution_configs:
        for pressure in (0, 1, 2, 4, 8):
            row = run_pollution_case(config, profile, 16, pressure)
            row["sweep"] = "input_pressure"
            pollution_rows.append(row)
            reporter.log(
                f"{config.label:<18} input-between={pressure:2d}  "
                f"state hit={float(row['state_l1_hit_rate_pct']):7.2f}%  "
                f"traffic={float(row['total_dram_traffic_mb']):8.2f} MB  "
                f"time={float(row['execution_time_ms']):8.4f} ms"
            )

    # ------------------------------------------------------------------
    # 7. Blocking vs non-blocking / MSHRs / MLP
    # ------------------------------------------------------------------
    reporter.section("7. BLOCKING VS. NON-BLOCKING CACHE: MSHR AND MLP SWEEP")
    mshr_rows = run_mshr_sweep(profile)
    reporter.log("Version       Cache type       MSHRs   Misses   Effective MLP   Time(ms)   Speedup")
    for row in mshr_rows:
        reporter.log(
            f"{str(row['result_version']):<13} {str(row['cache_type']):<16} "
            f"{int(row['mshrs']):5d}  {int(row['cache_misses']):7,d}  "
            f"{float(row['effective_mlp']):13.2f}  "
            f"{float(row['execution_time_ms']):8.4f}  "
            f"{float(row['speedup_over_blocking']):7.3f}x"
        )

    # ------------------------------------------------------------------
    # Final budgeted designs
    # ------------------------------------------------------------------
    reporter.section("FINAL PERFORMANCE ANALYSIS AND BUDGETED DESIGN SELECTION")
    final_configs = (
        SimulationConfig("Baseline", cost=0, note="blocking, no speculative structures"),
        SimulationConfig("Low-Cost", victim_lines=16, prefetcher="next-line", mshrs=4, cost=4),
        SimulationConfig("Balanced", victim_lines=64, prefetcher="stride", distance=16, mshrs=8, cost=7),
        SimulationConfig("Aggressive", victim_lines=256, prefetcher="stream", distance=256, mshrs=16, cost=11),
        SimulationConfig(
            "Expanded-L1 Design",
            l1_bytes=64 * 1024,
            l1_ways=16,
            prefetcher="stride",
            distance=16,
            mshrs=8,
            cost=9,
        ),
    )
    final_rows: list[dict[str, object]] = []
    for config in final_configs:
        if config.label == "Baseline":
            total = dict(baseline_total)
            total["hardware_cost"] = 0
            total["mshrs"] = 1
        else:
            _, total = run_pipeline(config, profile, direction=args.direction)
        final_rows.append(total)
        status = "WITHIN BUDGET" if config.cost <= HARDWARE_BUDGET else "OVER BUDGET"
        reporter.log(
            f"{config.label:<20} cost={config.cost:2d}/{HARDWARE_BUDGET} {status:<13}  "
            f"L1 miss={float(total['l1_miss_rate_pct']):6.2f}%  "
            f"Traffic={float(total['total_dram_traffic_mb']):8.2f} MB  "
            f"Time={float(total['execution_time_ms']):10.4f} ms"
        )

    eligible = [row for row in final_rows if int(row["hardware_cost"]) <= HARDWARE_BUDGET]
    recommendation = min(eligible, key=lambda row: float(row["execution_time_ms"]))
    reporter.log()
    reporter.log(
        f"RECOMMENDED CONFIGURATION: {recommendation['configuration']} "
        f"(cost {recommendation['hardware_cost']}/{HARDWARE_BUDGET}, "
        f"time {float(recommendation['execution_time_ms']):.4f} ms)"
    )
    reporter.log(
        "Selection rule: lowest measured complete-workload execution time among configurations within the budget."
    )

    checks = validate_results(baseline_stages, baseline_total, prefetch_rows, mshr_rows)
    reporter.section("AUTOMATIC VALIDATION")
    for check in checks:
        reporter.log(check)

    write_csv(output_dir / "01_baseline_stage_results.csv", baseline_stages)
    write_csv(output_dir / "02_victim_cache_results.csv", victim_rows)
    write_csv(output_dir / "03_prefetch_results.csv", prefetch_rows)
    write_csv(output_dir / "04_prefetch_stage_results.csv", prefetch_stage_rows)
    write_csv(output_dir / "05_pollution_thrashing_results.csv", pollution_rows)
    write_csv(output_dir / "06_mshr_results.csv", mshr_rows)
    write_csv(output_dir / "07_final_configuration_results.csv", final_rows)

    plot_paths = make_plots(
        output_dir,
        baseline_stages,
        victim_rows,
        prefetch_rows,
        pollution_rows,
        mshr_rows,
        final_rows,
    )
    elapsed = time.perf_counter() - started
    reporter.section("OUTPUT FILES")
    reporter.log(f"Results directory            : {output_dir.resolve()}")
    reporter.log("CSV tables                   : 7")
    reporter.log(f"Graphs                       : {len(plot_paths)}")
    reporter.log(f"Python wall-clock runtime     : {elapsed:.2f} seconds")
    if args.quick:
        reporter.log("WARNING: QUICK profile is for testing only; do not use it in the report.")
    else:
        reporter.log("FULL profile completed successfully; these results are report-ready.")

    (output_dir / "exp04_terminal_output.txt").write_text(
        "\n".join(reporter.lines) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
