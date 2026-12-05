"""EXP-03: Multi-Level Cache Hierarchy Simulator.

System modeled
--------------
* 64 MB byte-addressable main memory (26-bit addresses)
* 64-byte cache lines
* L1: 32 KB, 1 cycle
* L2: 256 KB, 5 cycles
* L3: 2 MB, 20 cycles
* DRAM: 100 cycles

Every CPU request follows L1 -> L2 -> L3 -> DRAM.  A lower-level hit fills
all missed upper levels.  The hierarchy uses write-allocate, write-back cache
placement, but dirty write-back traffic is intentionally not modeled because
the assignment focuses on demand-access hit/miss behavior.

The default FULL profile follows the assignment dimensions.  QUICK is only a
small smoke-test profile and must not be used for report screenshots.
"""

from __future__ import annotations

import argparse
import csv
import time
from dataclasses import dataclass
from pathlib import Path


# ---------------------------------------------------------------------------
# Fixed system parameters from the assignment
# ---------------------------------------------------------------------------

MAIN_MEMORY_BYTES = 64 * 1024 * 1024
ADDRESS_BITS = 26
LINE_BYTES = 64

L1_CAPACITY = 32 * 1024
L2_CAPACITY = 256 * 1024
L3_CAPACITY = 2 * 1024 * 1024

L1_LATENCY = 1
L2_LATENCY = 5
L3_LATENCY = 20
DRAM_LATENCY = 100

ELEMENT_BYTES = 4


# Phase-local buffers share/reuse portions of the same 64 MB physical memory.
# This is necessary because the embedding table alone occupies all 64 MB.
MATRIX_A_BASE = 16 * 1024 * 1024
MATRIX_B_BASE = MATRIX_A_BASE + 256 * 1024
MATRIX_C_BASE = MATRIX_B_BASE + 256 * 1024

ACTIVATION_INPUT_BASE = 32 * 1024 * 1024
ACTIVATION_OUTPUT_BASE = 36 * 1024 * 1024

PROJECTION_X_BASE = 48 * 1024 * 1024
PROJECTION_W_BASE = PROJECTION_X_BASE + 64 * 1024
PROJECTION_Y_BASE = PROJECTION_W_BASE + 128 * 1024


def is_power_of_two(value: int) -> bool:
    return value > 0 and (value & (value - 1)) == 0


@dataclass(frozen=True)
class CacheConfiguration:
    name: str
    l1_ways: int
    l2_ways: int
    l3_ways: int
    description: str


CONFIGURATIONS = (
    CacheConfiguration(
        "A", 1, 2, 4,
        "Baseline from the assignment",
    ),
    CacheConfiguration(
        "B", 2, 4, 8,
        "Higher associativity at every level",
    ),
    CacheConfiguration(
        "C", 4, 4, 8,
        "More L1 ways while keeping L2/L3 equal to B",
    ),
)


@dataclass(frozen=True)
class WorkloadProfile:
    name: str
    embedding_lookups: int
    matrix_n: int
    activation_elements: int
    projection_m: int
    projection_k: int
    projection_n: int


FULL_PROFILE = WorkloadProfile(
    name="FULL",
    embedding_lookups=8192,
    matrix_n=256,
    activation_elements=1_048_576,
    projection_m=64,
    projection_k=256,
    projection_n=128,
)

QUICK_PROFILE = WorkloadProfile(
    name="QUICK (TEST ONLY)",
    embedding_lookups=256,
    matrix_n=32,
    activation_elements=8192,
    projection_m=8,
    projection_k=32,
    projection_n=16,
)


class CacheLevel:
    """Set-associative LRU cache level storing line tags only."""

    def __init__(self, name: str, capacity: int, ways: int, latency: int):
        if capacity % LINE_BYTES:
            raise ValueError(f"{name} capacity must be divisible by line size")

        self.name = name
        self.capacity = capacity
        self.ways = ways
        self.latency = latency
        self.num_lines = capacity // LINE_BYTES

        if not is_power_of_two(ways) or self.num_lines % ways:
            raise ValueError(f"invalid associativity {ways} for {name}")

        self.num_sets = self.num_lines // ways
        if not is_power_of_two(self.num_sets):
            raise ValueError(f"{name} must have a power-of-two set count")

        # Each list is ordered LRU -> MRU.  Ways never exceed 8 in this task,
        # so a short linear tag comparison models parallel way comparisons.
        self.sets: list[list[int]] = [[] for _ in range(self.num_sets)]

        self.lookups = 0
        self.hits = 0
        self.misses = 0
        self.evictions = 0
        self.invalidations = 0

    def _location(self, line_number: int) -> tuple[int, int]:
        set_index = line_number % self.num_sets
        tag = line_number // self.num_sets
        return set_index, tag

    def lookup(self, line_number: int) -> bool:
        """Perform one demand lookup; a miss does not allocate yet."""
        self.lookups += 1
        set_index, tag = self._location(line_number)
        tags = self.sets[set_index]

        hit_position = -1
        for position, stored_tag in enumerate(tags):
            if stored_tag == tag:
                hit_position = position
                break

        if hit_position >= 0:
            self.hits += 1
            if hit_position != len(tags) - 1:
                tags.append(tags.pop(hit_position))
            return True

        self.misses += 1
        return False

    def fill(self, line_number: int) -> int | None:
        """Insert a line and return an evicted line number, if any."""
        set_index, tag = self._location(line_number)
        tags = self.sets[set_index]

        for position, stored_tag in enumerate(tags):
            if stored_tag == tag:
                if position != len(tags) - 1:
                    tags.append(tags.pop(position))
                return None

        evicted_line = None
        if len(tags) >= self.ways:
            evicted_tag = tags.pop(0)
            evicted_line = evicted_tag * self.num_sets + set_index
            self.evictions += 1

        tags.append(tag)
        return evicted_line

    def invalidate(self, line_number: int) -> bool:
        """Remove a line because a lower inclusive level evicted it."""
        set_index, tag = self._location(line_number)
        tags = self.sets[set_index]

        for position, stored_tag in enumerate(tags):
            if stored_tag == tag:
                tags.pop(position)
                self.invalidations += 1
                return True
        return False

    def snapshot(self) -> dict[str, int]:
        return {
            "lookups": self.lookups,
            "hits": self.hits,
            "misses": self.misses,
            "evictions": self.evictions,
            "invalidations": self.invalidations,
        }


class MultiLevelCacheHierarchy:
    """Strictly hierarchical, inclusive L1/L2/L3 demand-access simulator."""

    def __init__(self, configuration: CacheConfiguration):
        self.configuration = configuration
        self.l1 = CacheLevel("L1", L1_CAPACITY, configuration.l1_ways, L1_LATENCY)
        self.l2 = CacheLevel("L2", L2_CAPACITY, configuration.l2_ways, L2_LATENCY)
        self.l3 = CacheLevel("L3", L3_CAPACITY, configuration.l3_ways, L3_LATENCY)

        self.cpu_accesses = 0
        self.reads = 0
        self.writes = 0
        self.dram_accesses = 0
        self.total_cycles = 0

    @staticmethod
    def _validate_address(byte_address: int) -> None:
        if not isinstance(byte_address, int):
            raise TypeError("memory address must be an integer")
        if not 0 <= byte_address < MAIN_MEMORY_BYTES:
            raise ValueError(
                f"address {byte_address} is outside the 26-bit 64 MB memory "
                f"range 0..{MAIN_MEMORY_BYTES - 1}"
            )

    def _fill_l1(self, line_number: int) -> None:
        self.l1.fill(line_number)

    def _fill_l2(self, line_number: int) -> None:
        evicted = self.l2.fill(line_number)
        if evicted is not None:
            self.l1.invalidate(evicted)

    def _fill_l3(self, line_number: int) -> None:
        evicted = self.l3.fill(line_number)
        if evicted is not None:
            self.l2.invalidate(evicted)
            self.l1.invalidate(evicted)

    def access(self, byte_address: int, is_write: bool = False) -> None:
        self._validate_address(byte_address)
        line_number = byte_address // LINE_BYTES

        self.cpu_accesses += 1
        if is_write:
            self.writes += 1
        else:
            self.reads += 1

        self.total_cycles += L1_LATENCY
        if self.l1.lookup(line_number):
            return

        self.total_cycles += L2_LATENCY
        if self.l2.lookup(line_number):
            self._fill_l1(line_number)
            return

        self.total_cycles += L3_LATENCY
        if self.l3.lookup(line_number):
            self._fill_l2(line_number)
            self._fill_l1(line_number)
            return

        self.total_cycles += DRAM_LATENCY
        self.dram_accesses += 1
        self._fill_l3(line_number)
        self._fill_l2(line_number)
        self._fill_l1(line_number)

    def snapshot(self) -> dict[str, object]:
        return {
            "cpu_accesses": self.cpu_accesses,
            "reads": self.reads,
            "writes": self.writes,
            "dram_accesses": self.dram_accesses,
            "total_cycles": self.total_cycles,
            "levels": {
                "L1": self.l1.snapshot(),
                "L2": self.l2.snapshot(),
                "L3": self.l3.snapshot(),
            },
        }


def subtract_snapshots(after: dict[str, object], before: dict[str, object]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key in ("cpu_accesses", "reads", "writes", "dram_accesses", "total_cycles"):
        result[key] = int(after[key]) - int(before[key])

    level_result: dict[str, dict[str, int]] = {}
    after_levels = after["levels"]
    before_levels = before["levels"]
    assert isinstance(after_levels, dict) and isinstance(before_levels, dict)

    for level_name in ("L1", "L2", "L3"):
        after_level = after_levels[level_name]
        before_level = before_levels[level_name]
        level_result[level_name] = {
            key: int(after_level[key]) - int(before_level[key])
            for key in ("lookups", "hits", "misses", "evictions", "invalidations")
        }
    result["levels"] = level_result
    return result


def percentage(numerator: int, denominator: int) -> float:
    return 100.0 * numerator / denominator if denominator else 0.0


def phase_result(phase_name: str, delta: dict[str, object]) -> dict[str, object]:
    levels = delta["levels"]
    assert isinstance(levels, dict)
    cpu_accesses = int(delta["cpu_accesses"])
    total_cycles = int(delta["total_cycles"])

    return {
        "phase": phase_name,
        "cpu_accesses": cpu_accesses,
        "reads": int(delta["reads"]),
        "writes": int(delta["writes"]),
        "l1_lookups": levels["L1"]["lookups"],
        "l1_hits": levels["L1"]["hits"],
        "l1_misses": levels["L1"]["misses"],
        "l1_miss_rate": percentage(levels["L1"]["misses"], levels["L1"]["lookups"]),
        "l2_lookups": levels["L2"]["lookups"],
        "l2_hits": levels["L2"]["hits"],
        "l2_misses": levels["L2"]["misses"],
        "l2_miss_rate": percentage(levels["L2"]["misses"], levels["L2"]["lookups"]),
        "l3_lookups": levels["L3"]["lookups"],
        "l3_hits": levels["L3"]["hits"],
        "l3_misses": levels["L3"]["misses"],
        "l3_miss_rate": percentage(levels["L3"]["misses"], levels["L3"]["lookups"]),
        "dram_accesses": int(delta["dram_accesses"]),
        "total_cycles": total_cycles,
        "amat": total_cycles / cpu_accesses if cpu_accesses else 0.0,
    }


# ---------------------------------------------------------------------------
# Workload phases
# ---------------------------------------------------------------------------

def embedding_index_stream(count: int):
    """Deterministic irregular stream with a small repeatedly used hot set."""
    example = (17, 2048, 91, 17, 8192, 2048, 503, 91)
    hot = (17, 91, 503, 2048, 4096, 8192, 16384, 32768)

    produced = 0
    for index in example:
        if produced >= count:
            return
        yield index
        produced += 1

    state = 0x12345
    while produced < count:
        if produced % 4 == 0:
            index = hot[(produced // 4) % len(hot)]
        else:
            state = (1103515245 * state + 12345) & 0x7FFFFFFF
            index = state % 1_048_576
        yield index
        produced += 1


def run_embedding_phase(cache: MultiLevelCacheHierarchy, profile: WorkloadProfile) -> None:
    access = cache.access
    for entry_index in embedding_index_stream(profile.embedding_lookups):
        entry_base = entry_index * 16 * ELEMENT_BYTES
        for address in range(entry_base, entry_base + 16 * ELEMENT_BYTES, ELEMENT_BYTES):
            access(address)


def run_matrix_phase(cache: MultiLevelCacheHierarchy, profile: WorkloadProfile) -> None:
    """Row-major i-j-k matrix multiplication access pattern.

    A scalar accumulator keeps C[i][j] in a register through the k loop, so C
    is read once and written once per output element.  A is sequential within a
    row; B[k][j] is a column-wise strided access.
    """
    access = cache.access
    n = profile.matrix_n
    row_bytes = n * ELEMENT_BYTES

    for i in range(n):
        a_row_base = MATRIX_A_BASE + i * row_bytes
        c_row_base = MATRIX_C_BASE + i * row_bytes

        for j in range(n):
            c_address = c_row_base + j * ELEMENT_BYTES
            access(c_address)

            a_address = a_row_base
            b_address = MATRIX_B_BASE + j * ELEMENT_BYTES
            for _ in range(n):
                access(a_address)
                access(b_address)
                a_address += ELEMENT_BYTES
                b_address += row_bytes

            access(c_address, is_write=True)


def run_activation_phase(cache: MultiLevelCacheHierarchy, profile: WorkloadProfile) -> None:
    """Sequentially read one input tensor and write one output tensor."""
    access = cache.access
    input_address = ACTIVATION_INPUT_BASE
    output_address = ACTIVATION_OUTPUT_BASE

    for _ in range(profile.activation_elements):
        access(input_address)
        access(output_address, is_write=True)
        input_address += ELEMENT_BYTES
        output_address += ELEMENT_BYTES


def run_projection_phase(cache: MultiLevelCacheHierarchy, profile: WorkloadProfile) -> None:
    """Y = X * W with sequential X reuse and strided W column accesses."""
    access = cache.access
    m = profile.projection_m
    k_size = profile.projection_k
    n = profile.projection_n
    x_row_bytes = k_size * ELEMENT_BYTES
    w_row_bytes = n * ELEMENT_BYTES
    y_row_bytes = n * ELEMENT_BYTES

    for i in range(m):
        x_row_base = PROJECTION_X_BASE + i * x_row_bytes
        y_row_base = PROJECTION_Y_BASE + i * y_row_bytes

        for j in range(n):
            y_address = y_row_base + j * ELEMENT_BYTES
            access(y_address)

            x_address = x_row_base
            w_address = PROJECTION_W_BASE + j * ELEMENT_BYTES
            for _ in range(k_size):
                access(x_address)
                access(w_address)
                x_address += ELEMENT_BYTES
                w_address += w_row_bytes

            access(y_address, is_write=True)


PHASES = (
    ("Embedding / Lookup", run_embedding_phase),
    ("Matrix / Tensor", run_matrix_phase),
    ("Activation", run_activation_phase),
    ("Output / Projection", run_projection_phase),
)


# ---------------------------------------------------------------------------
# Validation, reporting, and file output
# ---------------------------------------------------------------------------

def validate_hierarchy(hierarchy: MultiLevelCacheHierarchy, phase_rows: list[dict[str, object]]) -> None:
    levels = (hierarchy.l1, hierarchy.l2, hierarchy.l3)
    for level in levels:
        if level.hits + level.misses != level.lookups:
            raise AssertionError(f"{level.name}: hits + misses != lookups")

    if hierarchy.l1.lookups != hierarchy.cpu_accesses:
        raise AssertionError("L1 lookups must equal CPU accesses")
    if hierarchy.l2.lookups != hierarchy.l1.misses:
        raise AssertionError("L2 lookups must equal L1 misses")
    if hierarchy.l3.lookups != hierarchy.l2.misses:
        raise AssertionError("L3 lookups must equal L2 misses")
    if hierarchy.dram_accesses != hierarchy.l3.misses:
        raise AssertionError("DRAM accesses must equal L3 misses")

    if sum(int(row["cpu_accesses"]) for row in phase_rows) != hierarchy.cpu_accesses:
        raise AssertionError("phase CPU accesses do not sum to the total")
    if sum(int(row["dram_accesses"]) for row in phase_rows) != hierarchy.dram_accesses:
        raise AssertionError("phase DRAM accesses do not sum to the total")
    if sum(int(row["total_cycles"]) for row in phase_rows) != hierarchy.total_cycles:
        raise AssertionError("phase cycles do not sum to the total")


class Reporter:
    def __init__(self):
        self.lines: list[str] = []

    def emit(self, text: str = "") -> None:
        print(text, flush=True)
        self.lines.append(text)

    def rule(self, character: str = "=", width: int = 104) -> None:
        self.emit(character * width)


def format_table(headers: list[str], rows: list[list[object]]) -> list[str]:
    string_rows = [[str(cell) for cell in row] for row in rows]
    widths = [len(header) for header in headers]

    for row in string_rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))

    def render(row: list[str]) -> str:
        return " | ".join(cell.ljust(widths[index]) for index, cell in enumerate(row))

    separator = "-+-".join("-" * width for width in widths)
    return [render(headers), separator] + [render(row) for row in string_rows]


def configuration_total_row(
    configuration: CacheConfiguration,
    hierarchy: MultiLevelCacheHierarchy,
    runtime_seconds: float,
) -> dict[str, object]:
    return {
        "configuration": configuration.name,
        "l1_ways": configuration.l1_ways,
        "l2_ways": configuration.l2_ways,
        "l3_ways": configuration.l3_ways,
        "cpu_accesses": hierarchy.cpu_accesses,
        "l1_hits": hierarchy.l1.hits,
        "l1_misses": hierarchy.l1.misses,
        "l1_miss_rate": percentage(hierarchy.l1.misses, hierarchy.l1.lookups),
        "l2_hits": hierarchy.l2.hits,
        "l2_misses": hierarchy.l2.misses,
        "l2_miss_rate": percentage(hierarchy.l2.misses, hierarchy.l2.lookups),
        "l3_hits": hierarchy.l3.hits,
        "l3_misses": hierarchy.l3.misses,
        "l3_miss_rate": percentage(hierarchy.l3.misses, hierarchy.l3.lookups),
        "dram_accesses": hierarchy.dram_accesses,
        "total_cycles": hierarchy.total_cycles,
        "amat": hierarchy.total_cycles / hierarchy.cpu_accesses,
        "runtime_seconds": runtime_seconds,
    }


def print_configuration_results(
    reporter: Reporter,
    configuration: CacheConfiguration,
    hierarchy: MultiLevelCacheHierarchy,
    phase_rows: list[dict[str, object]],
    total_row: dict[str, object],
) -> None:
    reporter.emit()
    reporter.rule()
    reporter.emit(
        f"CONFIGURATION {configuration.name}: "
        f"L1={configuration.l1_ways}-way, "
        f"L2={configuration.l2_ways}-way, "
        f"L3={configuration.l3_ways}-way"
    )
    reporter.emit(configuration.description)
    reporter.rule()

    reporter.emit("PHASE-WISE CACHE BEHAVIOR (L2/L3 rates are local/conditional miss rates)")
    cache_rows = []
    for row in phase_rows:
        cache_rows.append([
            row["phase"],
            f"{int(row['cpu_accesses']):,}",
            f"{float(row['l1_miss_rate']):.2f}%",
            f"{float(row['l2_miss_rate']):.2f}%",
            f"{float(row['l3_miss_rate']):.2f}%",
            f"{int(row['dram_accesses']):,}",
        ])
    for line in format_table(
        ["Phase", "CPU Accesses", "L1 Miss", "L2 Local Miss", "L3 Local Miss", "DRAM"],
        cache_rows,
    ):
        reporter.emit(line)

    reporter.emit()
    reporter.emit("PHASE-WISE HITS AND MISSES")
    count_rows = []
    for row in phase_rows:
        count_rows.append([
            row["phase"],
            f"{int(row['l1_hits']):,}",
            f"{int(row['l1_misses']):,}",
            f"{int(row['l2_hits']):,}",
            f"{int(row['l2_misses']):,}",
            f"{int(row['l3_hits']):,}",
            f"{int(row['l3_misses']):,}",
        ])
    for line in format_table(
        ["Phase", "L1 Hits", "L1 Misses", "L2 Hits", "L2 Misses", "L3 Hits", "L3 Misses"],
        count_rows,
    ):
        reporter.emit(line)

    reporter.emit()
    reporter.emit("PHASE-WISE PERFORMANCE")
    performance_rows = [
        [
            row["phase"],
            f"{int(row['total_cycles']):,}",
            f"{float(row['amat']):.4f}",
        ]
        for row in phase_rows
    ]
    for line in format_table(["Phase", "Memory Cycles", "AMAT (cycles/access)"], performance_rows):
        reporter.emit(line)

    reporter.emit()
    reporter.emit("OVERALL LEVEL TOTALS")
    level_rows = []
    for level in (hierarchy.l1, hierarchy.l2, hierarchy.l3):
        level_rows.append([
            level.name,
            level.ways,
            f"{level.lookups:,}",
            f"{level.hits:,}",
            f"{level.misses:,}",
            f"{percentage(level.misses, level.lookups):.2f}%",
            f"{level.evictions:,}",
            f"{level.invalidations:,}",
        ])
    for line in format_table(
        ["Level", "Ways", "Lookups", "Hits", "Misses", "Local Miss", "Evictions", "Invalidations"],
        level_rows,
    ):
        reporter.emit(line)

    reporter.emit(
        f"Overall: DRAM={int(total_row['dram_accesses']):,}, "
        f"Cycles={int(total_row['total_cycles']):,}, "
        f"AMAT={float(total_row['amat']):.4f}, "
        f"Simulator runtime={float(total_row['runtime_seconds']):.2f} s"
    )


def write_csv_files(
    output_dir: Path,
    profile: WorkloadProfile,
    phase_results: list[dict[str, object]],
    configuration_results: list[dict[str, object]],
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    phase_path = output_dir / "exp03_phase_results.csv"
    phase_fields = [
        "profile", "configuration", "l1_ways", "l2_ways", "l3_ways",
        "phase", "cpu_accesses", "reads", "writes",
        "l1_lookups", "l1_hits", "l1_misses", "l1_miss_rate",
        "l2_lookups", "l2_hits", "l2_misses", "l2_miss_rate",
        "l3_lookups", "l3_hits", "l3_misses", "l3_miss_rate",
        "dram_accesses", "total_cycles", "amat",
    ]
    with phase_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=phase_fields)
        writer.writeheader()
        for row in phase_results:
            writer.writerow({key: row[key] for key in phase_fields})

    configuration_path = output_dir / "exp03_configuration_results.csv"
    configuration_fields = [
        "profile", "configuration", "l1_ways", "l2_ways", "l3_ways",
        "cpu_accesses", "l1_hits", "l1_misses", "l1_miss_rate",
        "l2_hits", "l2_misses", "l2_miss_rate",
        "l3_hits", "l3_misses", "l3_miss_rate",
        "dram_accesses", "total_cycles", "amat", "runtime_seconds",
    ]
    with configuration_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=configuration_fields)
        writer.writeheader()
        for row in configuration_results:
            writer.writerow({key: row[key] for key in configuration_fields})


def print_system_parameters(reporter: Reporter, profile: WorkloadProfile, configs) -> None:
    reporter.rule()
    reporter.emit("EXP-03: MULTI-LEVEL CACHE DESIGN")
    reporter.rule()
    reporter.emit(f"Workload profile : {profile.name}")
    reporter.emit(f"Main memory      : 64 MB, byte-addressable, {ADDRESS_BITS}-bit addresses")
    reporter.emit(f"Cache line       : {LINE_BYTES} bytes")
    reporter.emit(
        f"L1/L2/L3         : 32 KB @ {L1_LATENCY} cycle, "
        f"256 KB @ {L2_LATENCY} cycles, 2 MB @ {L3_LATENCY} cycles"
    )
    reporter.emit(f"DRAM latency     : {DRAM_LATENCY} cycles")
    reporter.emit("Hierarchy policy : L1 -> L2 -> L3 -> DRAM, inclusive fills, LRU")
    reporter.emit("Write policy     : write-allocate/write-back placement; write-back traffic omitted")
    reporter.emit("Caches are NOT cleared between workload phases.")
    reporter.emit()
    reporter.emit("WORKLOAD")
    reporter.emit(f"Embedding lookups : {profile.embedding_lookups:,} (16 values each)")
    reporter.emit(f"Matrix             : {profile.matrix_n} x {profile.matrix_n}")
    reporter.emit(f"Activation tensor  : {profile.activation_elements:,} input/output elements")
    reporter.emit(
        "Projection         : "
        f"{profile.projection_m}x{profile.projection_k} * "
        f"{profile.projection_k}x{profile.projection_n}"
    )
    reporter.emit()
    reporter.emit("CONFIGURATIONS")
    for config in configs:
        reporter.emit(
            f"{config.name}: L1={config.l1_ways}-way, "
            f"L2={config.l2_ways}-way, L3={config.l3_ways}-way - "
            f"{config.description}"
        )


def run_experiment(profile: WorkloadProfile, configs, output_dir: Path) -> None:
    reporter = Reporter()
    print_system_parameters(reporter, profile, configs)

    all_phase_rows: list[dict[str, object]] = []
    all_configuration_rows: list[dict[str, object]] = []

    for config_position, configuration in enumerate(configs, start=1):
        reporter.emit()
        reporter.emit(
            f"Running configuration {configuration.name} "
            f"({config_position}/{len(configs)})..."
        )
        hierarchy = MultiLevelCacheHierarchy(configuration)
        phase_rows: list[dict[str, object]] = []
        start_time = time.perf_counter()

        for phase_position, (phase_name, phase_function) in enumerate(PHASES, start=1):
            reporter.emit(f"  Phase {phase_position}/4: {phase_name}")
            before = hierarchy.snapshot()
            phase_function(hierarchy, profile)
            after = hierarchy.snapshot()
            row = phase_result(phase_name, subtract_snapshots(after, before))
            row.update({
                "profile": profile.name,
                "configuration": configuration.name,
                "l1_ways": configuration.l1_ways,
                "l2_ways": configuration.l2_ways,
                "l3_ways": configuration.l3_ways,
            })
            phase_rows.append(row)
            all_phase_rows.append(row)

        runtime_seconds = time.perf_counter() - start_time
        validate_hierarchy(hierarchy, phase_rows)

        total_row = configuration_total_row(configuration, hierarchy, runtime_seconds)
        total_row["profile"] = profile.name
        all_configuration_rows.append(total_row)
        print_configuration_results(reporter, configuration, hierarchy, phase_rows, total_row)

    reporter.emit()
    reporter.rule()
    reporter.emit("COMPLETE CONFIGURATION COMPARISON")
    reporter.rule()
    comparison_rows = []
    for row in all_configuration_rows:
        comparison_rows.append([
            row["configuration"],
            f"{row['l1_ways']}/{row['l2_ways']}/{row['l3_ways']}",
            f"{float(row['l1_miss_rate']):.2f}%",
            f"{float(row['l2_miss_rate']):.2f}%",
            f"{float(row['l3_miss_rate']):.2f}%",
            f"{int(row['dram_accesses']):,}",
            f"{float(row['amat']):.4f}",
            f"{float(row['runtime_seconds']):.2f}",
        ])
    for line in format_table(
        ["Config", "L1/L2/L3 Ways", "L1 Miss", "L2 Local", "L3 Local", "DRAM", "AMAT", "Runtime(s)"],
        comparison_rows,
    ):
        reporter.emit(line)

    lowest_amat = min(all_configuration_rows, key=lambda row: float(row["amat"]))
    reporter.emit()
    reporter.emit(
        f"Lowest measured AMAT: Configuration {lowest_amat['configuration']} "
        f"({float(lowest_amat['amat']):.4f} cycles/access)."
    )
    reporter.emit(
        "This is a measured result, not an automatic architectural recommendation; "
        "hardware complexity must also be considered."
    )

    write_csv_files(output_dir, profile, all_phase_rows, all_configuration_rows)
    reporter.emit()
    reporter.emit(f"Saved phase CSV         : {output_dir / 'exp03_phase_results.csv'}")
    reporter.emit(f"Saved configuration CSV : {output_dir / 'exp03_configuration_results.csv'}")
    reporter.emit(f"Saved terminal log      : {output_dir / 'exp03_terminal_output.txt'}")

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "exp03_terminal_output.txt").write_text(
        "\n".join(reporter.lines) + "\n",
        encoding="utf-8",
    )


def parse_arguments():
    parser = argparse.ArgumentParser(description="EXP-03 multi-level cache simulator")
    parser.add_argument(
        "--quick",
        action="store_true",
        help="run a small smoke test; do not use quick-mode output in the report",
    )
    parser.add_argument(
        "--only",
        choices=("A", "B", "C"),
        help="run only one configuration (default: run A, B, and C)",
    )
    parser.add_argument(
        "--output-dir",
        default="exp03_results",
        help="directory for CSV files and the terminal log",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_arguments()
    profile = QUICK_PROFILE if args.quick else FULL_PROFILE
    configs = CONFIGURATIONS
    if args.only:
        configs = tuple(config for config in CONFIGURATIONS if config.name == args.only)

    run_experiment(profile, configs, Path(args.output_dir))


if __name__ == "__main__":
    main()
