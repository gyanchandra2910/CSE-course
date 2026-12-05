# CA Lab Assignment 1
# Name: Gyan Chandra

from collections import OrderedDict

MAIN_MEMORY_WORDS = 64 * 1024       # 64K words
CACHE_WORDS = 2 * 1024              # 2K words
BLOCK_WORDS = 16                    # 16 words per block

NUM_CACHE_LINES = CACHE_WORDS // BLOCK_WORDS

class DirectMappedCache:
    def __init__(self, name):
        self.name = name
        self.valid = [False] * NUM_CACHE_LINES
        self.tags = [None] * NUM_CACHE_LINES
        self.seen_blocks = set()
        self.shadow_cache = OrderedDict()

        self.accesses = 0
        self.hits = 0
        self.misses = 0
        self.cold_misses = 0
        self.conflict_misses = 0
        self.capacity_misses = 0

    def access(self, word_address):
        block_number = word_address // BLOCK_WORDS
        cache_index = block_number % NUM_CACHE_LINES
        tag = block_number // NUM_CACHE_LINES
        self.accesses += 1

        direct_hit = (self.valid[cache_index] and self.tags[cache_index] == tag)
        shadow_hit = block_number in self.shadow_cache

        if direct_hit:
            self.hits += 1
        else:
            self.misses += 1
            if block_number not in self.seen_blocks:
                self.cold_misses += 1
            elif shadow_hit:
                self.conflict_misses += 1
            else:
                self.capacity_misses += 1

            self.seen_blocks.add(block_number)
            self.valid[cache_index] = True
            self.tags[cache_index] = tag

        if block_number in self.shadow_cache:
            del self.shadow_cache[block_number]
        self.shadow_cache[block_number] = True

        if len(self.shadow_cache) > NUM_CACHE_LINES:
            self.shadow_cache.popitem(last=False)

    def get_statistics(self):
        if self.accesses == 0:
            hit_rate = 0
            miss_rate = 0
        else:
            hit_rate = (self.hits / self.accesses) * 100
            miss_rate = (self.misses / self.accesses) * 100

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
            "Capacity Misses": self.capacity_misses
        }

def sequential_pattern(memory_size=4096, repetitions=2):
    accesses = []
    for _ in range(repetitions):
        for address in range(memory_size):
            accesses.append(address)
    return accesses

def repeated_pattern(working_set=64, repetitions=100):
    accesses = []
    for _ in range(repetitions):
        for address in range(working_set):
            accesses.append(address)
    return accesses

def strided_pattern(stride, memory_size=4096, repetitions=2):
    accesses = []
    for _ in range(repetitions):
        for address in range(0, memory_size, stride):
            accesses.append(address)
    return accesses

def conflict_pattern():
    accesses = []
    for _ in range(2):
        for i in range(128):
            block = i * 128
            address = block * BLOCK_WORDS
            accesses.append(address)
    return accesses

def simulate_pattern(pattern_name, trace):
    instruction_cache = DirectMappedCache("I-Cache")
    data_cache = DirectMappedCache("D-Cache")

    for address in trace:
        instruction_cache.access(address)
 
    DATA_OFFSET = 8192
    for address in trace:
        data_cache.access(address + DATA_OFFSET)

    return (instruction_cache.get_statistics(), data_cache.get_statistics())

def print_results(pattern_name, instruction_stats, data_stats):
    print("\n" + "=" * 75)
    print(pattern_name)
    print("=" * 75)
    print("\nInstruction Cache")
    print("-" * 35)
    for key, value in instruction_stats.items():
        print(f"{key:20}: {value}")
    print("\nData Cache")
    print("-" * 35)
    for key, value in data_stats.items():
        print(f"{key:20}: {value}")

def main():
    patterns = {
        "Sequential Access": sequential_pattern(memory_size=4096, repetitions=2),
        "Repeated Access": repeated_pattern(working_set=64, repetitions=100),
        "Strided Access - 2 Words": strided_pattern(stride=2, memory_size=4096, repetitions=2),
        "Strided Access - 4 Words": strided_pattern(stride=4, memory_size=4096, repetitions=2),
        "Strided Access - 16 Words": strided_pattern(stride=16, memory_size=4096, repetitions=2),
        "Conflict Heavy Access": conflict_pattern()
    }

    for pattern_name, trace in patterns.items():
        i_stats, d_stats = simulate_pattern(pattern_name, trace)
        print_results(pattern_name, i_stats, d_stats)

if __name__ == "__main__":
    main()
