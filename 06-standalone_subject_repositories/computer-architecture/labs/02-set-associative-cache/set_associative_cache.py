"""EXP-02: 2-way set-associative cache simulator.

The generated traces use 32-bit *word addresses*.  The installed main memory
contains 64K words, so valid trace addresses are 0 through 65535.  Each cache
miss is classified with the standard 3C model by comparing the real 2-way
cache with a fully associative LRU cache of the same 128-block capacity.
"""

from collections import OrderedDict


ADDRESS_BITS = 32
MAIN_MEMORY_WORDS = 64 * 1024
CACHE_WORDS = 2 * 1024
BLOCK_WORDS = 16
WAYS = 2
DATA_OFFSET_WORDS = 8192

NUM_CACHE_BLOCKS = CACHE_WORDS // BLOCK_WORDS
NUM_SETS = NUM_CACHE_BLOCKS // WAYS
OFFSET_BITS = BLOCK_WORDS.bit_length() - 1
INDEX_BITS = NUM_SETS.bit_length() - 1
TAG_BITS = ADDRESS_BITS - OFFSET_BITS - INDEX_BITS


def _is_power_of_two(value):
    return value > 0 and (value & (value - 1)) == 0


assert _is_power_of_two(BLOCK_WORDS)
assert _is_power_of_two(NUM_SETS)
assert NUM_CACHE_BLOCKS % WAYS == 0


class TwoWaySetAssociativeCache:
    """A 2-way set-associative cache with LRU replacement per set."""

    def __init__(self, name):
        self.name = name

        # Each OrderedDict represents one set.  The first item is the LRU tag.
        self.sets = [OrderedDict() for _ in range(NUM_SETS)]

        # Same-capacity fully associative LRU reference cache for 3C misses.
        self.shadow_cache = OrderedDict()
        self.seen_blocks = set()

        self.accesses = 0
        self.hits = 0
        self.misses = 0
        self.cold_misses = 0
        self.conflict_misses = 0
        self.capacity_misses = 0

    @staticmethod
    def _validate_address(word_address):
        if not isinstance(word_address, int):
            raise TypeError("word address must be an integer")
        if not 0 <= word_address < MAIN_MEMORY_WORDS:
            raise ValueError(
                f"word address {word_address} is outside main memory "
                f"(valid range: 0..{MAIN_MEMORY_WORDS - 1})"
            )

    def access(self, word_address):
        self._validate_address(word_address)
        self.accesses += 1

        offset_mask = (1 << OFFSET_BITS) - 1
        index_mask = (1 << INDEX_BITS) - 1

        # Address fields for a 32-bit word address: tag(22), set(6), offset(4).
        offset = word_address & offset_mask
        set_index = (word_address >> OFFSET_BITS) & index_mask
        tag = word_address >> (OFFSET_BITS + INDEX_BITS)
        block_number = word_address >> OFFSET_BITS

        # The simulator does not model word data, but computing the offset makes
        # the complete hardware address breakdown explicit.
        _ = offset

        target_set = self.sets[set_index]
        set_hit = tag in target_set
        shadow_hit = block_number in self.shadow_cache

        if set_hit:
            self.hits += 1
            target_set.move_to_end(tag)
        else:
            self.misses += 1

            if block_number not in self.seen_blocks:
                self.cold_misses += 1
            elif shadow_hit:
                self.conflict_misses += 1
            else:
                self.capacity_misses += 1

            if len(target_set) >= WAYS:
                target_set.popitem(last=False)
            target_set[tag] = True

        self.seen_blocks.add(block_number)

        # Update the fully associative LRU reference after classifying the access.
        if shadow_hit:
            self.shadow_cache.move_to_end(block_number)
        else:
            self.shadow_cache[block_number] = True

        if len(self.shadow_cache) > NUM_CACHE_BLOCKS:
            self.shadow_cache.popitem(last=False)

    def get_statistics(self):
        if self.accesses:
            hit_rate = 100 * self.hits / self.accesses
            miss_rate = 100 * self.misses / self.accesses
        else:
            hit_rate = miss_rate = 0.0

        return {
            "Cache": self.name,
            "Accesses": self.accesses,
            "Hits": self.hits,
            "Misses": self.misses,
            "Hit Rate (%)": hit_rate,
            "Miss Rate (%)": miss_rate,
            "Cache Lookups": self.accesses,
            "Cold Misses": self.cold_misses,
            "Conflict Misses": self.conflict_misses,
            "Capacity Misses": self.capacity_misses,
        }


def sequential_pattern(memory_size=4096, repetitions=2):
    return [
        address
        for _ in range(repetitions)
        for address in range(memory_size)
    ]


def repeated_pattern(working_set=64, repetitions=100):
    return [
        address
        for _ in range(repetitions)
        for address in range(working_set)
    ]


def strided_pattern(stride, memory_size=4096, repetitions=2):
    if stride <= 0:
        raise ValueError("stride must be positive")
    return [
        address
        for _ in range(repetitions)
        for address in range(0, memory_size, stride)
    ]


def conflict_pattern(repetitions=2):
    """Create 128 in-range blocks with four blocks per active set.

    Sets 0..31 each receive four distinct blocks.  A 2-way set retains only
    two of them, while the fully associative 128-block reference retains all
    128 blocks.  Therefore, the first pass has 128 cold misses and the second
    pass has 128 conflict misses.
    """
    one_pass = []
    active_sets = NUM_SETS // 2

    for tag_group in range(4):
        block_base = tag_group * NUM_SETS
        for set_index in range(active_sets):
            block_number = block_base + set_index
            one_pass.append(block_number * BLOCK_WORDS)

    return one_pass * repetitions


def simulate_pattern(trace):
    instruction_cache = TwoWaySetAssociativeCache("I-Cache")
    data_cache = TwoWaySetAssociativeCache("D-Cache")

    for address in trace:
        instruction_cache.access(address)

    for address in trace:
        data_cache.access(address + DATA_OFFSET_WORDS)

    return instruction_cache.get_statistics(), data_cache.get_statistics()


def print_cache_statistics(title, statistics):
    print(f"\n{title}")
    print("-" * 35)
    for key, value in statistics.items():
        if isinstance(value, float):
            print(f"{key:20}: {value:.2f}")
        else:
            print(f"{key:20}: {value}")


def print_results(pattern_name, instruction_stats, data_stats):
    print("\n" + "=" * 75)
    print(pattern_name)
    print("=" * 75)
    print_cache_statistics("Instruction Cache", instruction_stats)
    print_cache_statistics("Data Cache", data_stats)


def main():
    print(
        f"2-way cache: {NUM_SETS} sets, {WAYS} ways, "
        f"{BLOCK_WORDS} words/block"
    )
    print(
        f"Word-address fields: tag={TAG_BITS}, "
        f"set={INDEX_BITS}, offset={OFFSET_BITS} bits"
    )

    patterns = {
        "Sequential Access": sequential_pattern(4096, 2),
        "Repeated Access": repeated_pattern(64, 100),
        "Strided Access - 2 Words": strided_pattern(2, 4096, 2),
        "Strided Access - 4 Words": strided_pattern(4, 4096, 2),
        "Strided Access - 16 Words": strided_pattern(16, 4096, 2),
        "Conflict Heavy Access": conflict_pattern(2),
    }

    for pattern_name, trace in patterns.items():
        i_stats, d_stats = simulate_pattern(trace)
        print_results(pattern_name, i_stats, d_stats)


if __name__ == "__main__":
    main()
