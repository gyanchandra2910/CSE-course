// Name: Gyan Chandra
// Experiment 05: Cache Coherence - Finding the Hidden Cost of Sharing

#include <algorithm>
#include <array>
#include <atomic>
#include <cerrno>
#include <chrono>
#include <cmath>
#include <condition_variable>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <filesystem>
#include <functional>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <mutex>
#include <numeric>
#include <set>
#include <sstream>
#include <stdexcept>
#include <streambuf>
#include <string>
#include <thread>
#include <tuple>
#include <vector>

#if defined(_WIN32)
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0601
#endif
#define NOMINMAX
#include <windows.h>
#if defined(_MSC_VER)
#include <intrin.h>
#elif defined(__GNUC__) && (defined(__i386__) || defined(__x86_64__))
#include <cpuid.h>
#endif
#elif defined(__linux__)
#include <linux/perf_event.h>
#include <pthread.h>
#include <sched.h>
#if defined(__i386__) || defined(__x86_64__)
#include <cpuid.h>
#endif
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <sys/utsname.h>
#include <time.h>
#include <unistd.h>
#elif defined(__APPLE__)
#include <mach/mach.h>
#include <mach/mach_time.h>
#include <sys/resource.h>
#endif

namespace {

namespace fs = std::filesystem;

#if defined(EXP05_CACHE_LINE_BYTES)
constexpr std::size_t CACHE_LINE_BYTES = EXP05_CACHE_LINE_BYTES;
#else
constexpr std::size_t CACHE_LINE_BYTES = 64;
#endif
constexpr std::size_t MAX_WORKERS = 64;
constexpr std::size_t MAX_GROUPS = 64;
constexpr std::size_t MODEL_ENTRIES = 1u << 18;  // 1 MiB of read-shared data.

constexpr const char* STUDENT_NAME = "Gyan Chandra";

struct Event {
    std::uint32_t feature_index;
    std::uint16_t group_id;
    std::uint16_t value;
};
static_assert(sizeof(Event) == 8, "The event record is expected to be 8 bytes.");

struct alignas(CACHE_LINE_BYTES) PaddedAtomicCounter {
    std::atomic<std::uint64_t> value{0};
    std::array<std::byte, CACHE_LINE_BYTES - sizeof(std::atomic<std::uint64_t>)> padding{};
};
static_assert(sizeof(PaddedAtomicCounter) == CACHE_LINE_BYTES,
              "A padded counter must occupy exactly one cache line.");
static_assert(std::atomic<std::uint64_t>::is_always_lock_free,
              "This benchmark requires lock-free 64-bit atomic operations.");

struct alignas(CACHE_LINE_BYTES) CompactCounterBank {
    std::array<std::atomic<std::uint64_t>, MAX_WORKERS> value{};
};

struct alignas(CACHE_LINE_BYTES) WorkerResult {
    std::uint64_t score_checksum = 0;
    std::uint64_t private_total = 0;
    std::array<std::uint64_t, MAX_GROUPS> local_groups{};
    double cpu_seconds = 0.0;
    std::uint64_t hardware_cycles = 0;
    bool cycles_available = false;
};

enum class Configuration {
    Baseline,
    TrueSharing,
    FalseSharing,
    FalseSharingFree,
    Redesigned,
};

struct Options {
    std::uint64_t events = 32ull * 1024ull * 1024ull;
    unsigned repetitions = 7;
    unsigned max_workers = 0;
    unsigned hot_groups = 4;
    bool pin_threads = true;
    bool warmup = true;
    bool single_mode = false;
    unsigned single_workers = 1;
    Configuration single_configuration = Configuration::Baseline;
    std::string assignment = "contiguous";
    std::string output_dir = "exp05_results";
    std::string compiler_flags = "not provided (use --compiler-flags)";
};

struct TrialMetrics {
    double wall_seconds = 0.0;
    double cpu_seconds = 0.0;
    std::uint64_t hardware_cycles = 0;
    std::uint64_t cache_references = 0;
    std::uint64_t cache_misses = 0;
    std::uint64_t counter_time_enabled = 0;
    std::uint64_t counter_time_running = 0;
    bool cycles_available = false;
    bool cache_counters_available = false;
    std::string hardware_counter_status = "not attempted";
    unsigned pinned_workers = 0;
    std::uint64_t score_checksum = 0;
    std::uint64_t aggregate_checksum = 0;
};

struct Result {
    Configuration configuration{};
    unsigned workers = 1;
    std::uint64_t events = 0;
    unsigned repetitions = 0;
    TrialMetrics median{};
    double throughput_mrecords = 0.0;
    double speedup = 0.0;
    double efficiency_percent = 0.0;
    double worker_cpu_utilization_percent = 0.0;
    double average_active_cores = 0.0;
    double cycles_per_event = 0.0;
    double cache_miss_rate_percent = 0.0;
    std::uint64_t hot_loop_atomic_writes = 0;
    std::uint64_t coherence_sensitive_writes = 0;
};

const char* config_key(Configuration config) {
    switch (config) {
        case Configuration::Baseline: return "baseline";
        case Configuration::TrueSharing: return "true_sharing";
        case Configuration::FalseSharing: return "false_sharing";
        case Configuration::FalseSharingFree: return "false_sharing_free";
        case Configuration::Redesigned: return "redesigned";
    }
    return "unknown";
}

const char* config_title(Configuration config) {
    switch (config) {
        case Configuration::Baseline: return "Baseline (private accumulation + read-shared model)";
        case Configuration::TrueSharing: return "Shared-data version (true sharing)";
        case Configuration::FalseSharing: return "False-sharing version (compact counters)";
        case Configuration::FalseSharingFree: return "False-sharing-free version (64-byte padding)";
        case Configuration::Redesigned: return "Redesigned version (per-worker groups + final reduction)";
    }
    return "Unknown";
}

Configuration parse_configuration(const std::string& text) {
    if (text == "baseline") return Configuration::Baseline;
    if (text == "true_sharing" || text == "shared") return Configuration::TrueSharing;
    if (text == "false_sharing" || text == "false") return Configuration::FalseSharing;
    if (text == "false_sharing_free" || text == "padded") return Configuration::FalseSharingFree;
    if (text == "redesigned" || text == "redesign") return Configuration::Redesigned;
    throw std::runtime_error("Unknown configuration: " + text);
}

std::uint64_t parse_u64(const std::string& value, const char* option) {
    std::size_t consumed = 0;
    const auto parsed = std::stoull(value, &consumed);
    if (consumed != value.size()) {
        throw std::runtime_error(std::string("Invalid value for ") + option + ": " + value);
    }
    return parsed;
}

void print_usage(const char* program) {
    std::cout
        << "Usage: " << program << " [options]\n"
        << "  --events N                 Number of input records (default: 33554432)\n"
        << "  --repetitions N            Timed repetitions; median is reported (default: 7)\n"
        << "  --max-workers N            Maximum workers (default: detected physical cores)\n"
        << "  --hot-groups N             True-shared group count, 1..64 (default: 4)\n"
        << "  --assignment MODE          contiguous or interleaved (default: contiguous)\n"
        << "  --output-dir DIRECTORY     Result directory (default: exp05_results)\n"
        << "  --compiler-flags TEXT      Record the exact flags used to build this executable\n"
        << "  --no-pin                   Disable best-effort thread affinity\n"
        << "  --no-warmup                Disable the short untimed warm-up\n"
        << "  --single CONFIG THREADS    Run only one configuration/thread count\n"
        << "                              CONFIG: baseline, true_sharing, false_sharing,\n"
        << "                                      false_sharing_free, redesigned\n"
        << "  --help                     Show this message\n";
}

Options parse_options(int argc, char** argv) {
    Options options;

    for (int i = 1; i < argc; ++i) {
        const std::string arg = argv[i];
        auto need_value = [&](const char* option) -> std::string {
            if (i + 1 >= argc) throw std::runtime_error(std::string("Missing value after ") + option);
            return argv[++i];
        };

        if (arg == "--events") {
            options.events = parse_u64(need_value("--events"), "--events");
        } else if (arg == "--repetitions") {
            options.repetitions = static_cast<unsigned>(parse_u64(need_value("--repetitions"), "--repetitions"));
        } else if (arg == "--max-workers") {
            options.max_workers = static_cast<unsigned>(parse_u64(need_value("--max-workers"), "--max-workers"));
        } else if (arg == "--hot-groups") {
            options.hot_groups = static_cast<unsigned>(parse_u64(need_value("--hot-groups"), "--hot-groups"));
        } else if (arg == "--assignment") {
            options.assignment = need_value("--assignment");
        } else if (arg == "--output-dir") {
            options.output_dir = need_value("--output-dir");
        } else if (arg == "--compiler-flags") {
            options.compiler_flags = need_value("--compiler-flags");
        } else if (arg == "--no-pin") {
            options.pin_threads = false;
        } else if (arg == "--no-warmup") {
            options.warmup = false;
        } else if (arg == "--single") {
            options.single_mode = true;
            options.single_configuration = parse_configuration(need_value("--single"));
            options.single_workers = static_cast<unsigned>(parse_u64(need_value("--single"), "--single"));
        } else if (arg == "--help" || arg == "-h") {
            print_usage(argv[0]);
            std::exit(0);
        } else {
            throw std::runtime_error("Unknown option: " + arg);
        }
    }

    if (options.events < 1024) throw std::runtime_error("--events must be at least 1024");
    if (options.repetitions < 1 || options.repetitions > 99) {
        throw std::runtime_error("--repetitions must be between 1 and 99");
    }
    if (options.max_workers > MAX_WORKERS) {
        throw std::runtime_error("--max-workers must be between 1 and 64");
    }
    if (options.single_workers < 1 || options.single_workers > MAX_WORKERS) {
        throw std::runtime_error("single-run worker count must be between 1 and 64");
    }
    if (options.hot_groups < 1 || options.hot_groups > MAX_GROUPS) {
        throw std::runtime_error("--hot-groups must be between 1 and 64");
    }
    if (options.assignment != "contiguous" && options.assignment != "interleaved") {
        throw std::runtime_error("--assignment must be contiguous or interleaved");
    }
    return options;
}

class TeeBuffer : public std::streambuf {
public:
    TeeBuffer(std::streambuf* first, std::streambuf* second) : first_(first), second_(second) {}

protected:
    int overflow(int character) override {
        if (character == traits_type::eof()) return traits_type::not_eof(character);
        const char value = static_cast<char>(character);
        const bool first_ok = first_->sputc(value) != traits_type::eof();
        const bool second_ok = second_->sputc(value) != traits_type::eof();
        return first_ok && second_ok ? character : traits_type::eof();
    }

    std::streamsize xsputn(const char* data, std::streamsize size) override {
        const auto first_written = first_->sputn(data, size);
        const auto second_written = second_->sputn(data, size);
        return std::min(first_written, second_written);
    }

    int sync() override {
        return first_->pubsync() == 0 && second_->pubsync() == 0 ? 0 : -1;
    }

private:
    std::streambuf* first_;
    std::streambuf* second_;
};

class ScopedCoutTee {
public:
    explicit ScopedCoutTee(std::streambuf* file_buffer)
        : buffer_(std::cout.rdbuf(), file_buffer), old_(std::cout.rdbuf(&buffer_)) {}

    ~ScopedCoutTee() {
        std::cout.flush();
        std::cout.rdbuf(old_);
    }

    ScopedCoutTee(const ScopedCoutTee&) = delete;
    ScopedCoutTee& operator=(const ScopedCoutTee&) = delete;

private:
    TeeBuffer buffer_;
    std::streambuf* old_;
};

std::string trim_copy(std::string text) {
    const auto first = text.find_first_not_of(" \t\r\n\0", 0);
    if (first == std::string::npos) return {};
    const auto last = text.find_last_not_of(" \t\r\n\0");
    return text.substr(first, last - first + 1);
}

std::string cpu_brand_string() {
#if defined(_MSC_VER) && (defined(_M_IX86) || defined(_M_X64))
    int registers[4]{};
    __cpuid(registers, static_cast<int>(0x80000000u));
    if (static_cast<unsigned>(registers[0]) < 0x80000004u) return "unknown";
    char brand[49]{};
    for (unsigned leaf = 0; leaf < 3; ++leaf) {
        __cpuid(registers, static_cast<int>(0x80000002u + leaf));
        std::memcpy(brand + leaf * 16, registers, 16);
    }
    return trim_copy(brand);
#elif defined(__GNUC__) && (defined(__i386__) || defined(__x86_64__))
    const unsigned maximum = __get_cpuid_max(0x80000000u, nullptr);
    if (maximum < 0x80000004u) return "unknown";
    char brand[49]{};
    for (unsigned leaf = 0; leaf < 3; ++leaf) {
        unsigned a = 0, b = 0, c = 0, d = 0;
        __get_cpuid(0x80000002u + leaf, &a, &b, &c, &d);
        std::memcpy(brand + leaf * 16 + 0, &a, 4);
        std::memcpy(brand + leaf * 16 + 4, &b, 4);
        std::memcpy(brand + leaf * 16 + 8, &c, 4);
        std::memcpy(brand + leaf * 16 + 12, &d, 4);
    }
    return trim_copy(brand);
#elif defined(_WIN32)
    const char* identifier = std::getenv("PROCESSOR_IDENTIFIER");
    return identifier ? identifier : "unknown";
#elif defined(__linux__)
    std::ifstream cpuinfo("/proc/cpuinfo");
    std::string line;
    while (std::getline(cpuinfo, line)) {
        const auto colon = line.find(':');
        if (colon != std::string::npos && line.substr(0, colon).find("model name") != std::string::npos) {
            return trim_copy(line.substr(colon + 1));
        }
    }
    return "unknown";
#else
    return "unknown";
#endif
}

std::string operating_system_string() {
#if defined(_WIN32)
    return "Microsoft Windows (64-bit build)";
#elif defined(__linux__)
    utsname information{};
    if (uname(&information) == 0) {
        return std::string(information.sysname) + " " + information.release + " " + information.machine;
    }
    return "Linux";
#elif defined(__APPLE__)
    return "macOS";
#else
    return "unknown";
#endif
}

struct CpuTarget {
    unsigned logical_cpu = 0;
    unsigned processor_group = 0;
    int package_id = -1;
    int core_id = -1;
    unsigned sibling_index = 0;
};

std::vector<CpuTarget> flatten_physical_first(std::vector<std::vector<CpuTarget>> cores) {
    std::vector<CpuTarget> result;
    std::size_t sibling = 0;
    bool added = true;
    while (added) {
        added = false;
        for (auto& core : cores) {
            if (sibling < core.size()) {
                core[sibling].sibling_index = static_cast<unsigned>(sibling);
                result.push_back(core[sibling]);
                added = true;
            }
        }
        ++sibling;
    }
    if (result.size() > MAX_WORKERS) result.resize(MAX_WORKERS);
    return result;
}

std::vector<CpuTarget> make_cpu_targets(unsigned logical_threads) {
#if defined(_WIN32)
    DWORD bytes = 0;
    GetLogicalProcessorInformationEx(RelationProcessorCore, nullptr, &bytes);
    if (GetLastError() == ERROR_INSUFFICIENT_BUFFER && bytes != 0) {
        std::vector<unsigned char> storage(bytes);
        auto* first = reinterpret_cast<PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX>(storage.data());
        if (GetLogicalProcessorInformationEx(RelationProcessorCore, first, &bytes)) {
            std::vector<std::vector<CpuTarget>> cores;
            unsigned char* pointer = storage.data();
            unsigned char* end = storage.data() + bytes;
            int core_id = 0;
            while (pointer < end) {
                auto* entry = reinterpret_cast<PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX>(pointer);
                if (entry->Relationship == RelationProcessorCore) {
                    std::vector<CpuTarget> siblings;
                    for (WORD group_index = 0; group_index < entry->Processor.GroupCount; ++group_index) {
                        const auto& group_mask = entry->Processor.GroupMask[group_index];
                        for (unsigned bit = 0; bit < sizeof(KAFFINITY) * 8; ++bit) {
                            if ((group_mask.Mask & (static_cast<KAFFINITY>(1) << bit)) != 0) {
                                siblings.push_back(CpuTarget{bit, group_mask.Group, -1, core_id, 0});
                            }
                        }
                    }
                    if (!siblings.empty()) cores.push_back(std::move(siblings));
                    ++core_id;
                }
                if (entry->Size == 0) break;
                pointer += entry->Size;
            }
            if (!cores.empty()) return flatten_physical_first(std::move(cores));
        }
    }
#elif defined(__linux__)
    cpu_set_t allowed;
    CPU_ZERO(&allowed);
    if (sched_getaffinity(0, sizeof(allowed), &allowed) == 0) {
        std::map<std::pair<int, int>, std::vector<CpuTarget>> grouped;
        for (unsigned cpu = 0; cpu < CPU_SETSIZE; ++cpu) {
            if (!CPU_ISSET(cpu, &allowed)) continue;
            std::ifstream core_file("/sys/devices/system/cpu/cpu" + std::to_string(cpu) + "/topology/core_id");
            std::ifstream package_file("/sys/devices/system/cpu/cpu" + std::to_string(cpu) +
                                       "/topology/physical_package_id");
            int core = static_cast<int>(cpu);
            int package = 0;
            (void)(core_file >> core);
            (void)(package_file >> package);
            grouped[{package, core}].push_back(CpuTarget{cpu, 0, package, core, 0});
        }
        if (!grouped.empty()) {
            std::vector<std::vector<CpuTarget>> cores;
            for (auto& item : grouped) cores.push_back(std::move(item.second));
            return flatten_physical_first(std::move(cores));
        }
    }
#endif
    std::vector<CpuTarget> fallback;
    const unsigned count = std::min<unsigned>(logical_threads, MAX_WORKERS);
    for (unsigned cpu = 0; cpu < count; ++cpu) {
        fallback.push_back(CpuTarget{cpu, 0, -1, static_cast<int>(cpu), 0});
    }
    return fallback;
}

unsigned physical_core_count(const std::vector<CpuTarget>& targets) {
    return static_cast<unsigned>(std::count_if(targets.begin(), targets.end(), [](const CpuTarget& target) {
        return target.sibling_index == 0;
    }));
}

std::size_t detected_cache_line_bytes() {
#if defined(_WIN32)
    DWORD bytes = 0;
    GetLogicalProcessorInformationEx(RelationCache, nullptr, &bytes);
    if (GetLastError() == ERROR_INSUFFICIENT_BUFFER && bytes != 0) {
        std::vector<unsigned char> storage(bytes);
        auto* first = reinterpret_cast<PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX>(storage.data());
        if (GetLogicalProcessorInformationEx(RelationCache, first, &bytes)) {
            unsigned char* pointer = storage.data();
            unsigned char* end = storage.data() + bytes;
            while (pointer < end) {
                auto* entry = reinterpret_cast<PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX>(pointer);
                if (entry->Relationship == RelationCache && entry->Cache.Level == 1 &&
                    (entry->Cache.Type == CacheData || entry->Cache.Type == CacheUnified)) {
                    return entry->Cache.LineSize;
                }
                if (entry->Size == 0) break;
                pointer += entry->Size;
            }
        }
    }
#elif defined(__linux__) && defined(_SC_LEVEL1_DCACHE_LINESIZE)
    const long bytes = sysconf(_SC_LEVEL1_DCACHE_LINESIZE);
    if (bytes > 0) return static_cast<std::size_t>(bytes);
#endif
    return 0;
}

std::string compiler_string() {
#if defined(__clang__)
    return std::string("Clang ") + __clang_version__;
#elif defined(_MSC_VER)
    return std::string("Microsoft C/C++ ") + std::to_string(_MSC_VER);
#elif defined(__GNUC__)
    return std::string("G++ ") + __VERSION__;
#else
    return "unknown";
#endif
}

class StartGate {
public:
    explicit StartGate(unsigned expected) : expected_(expected) {}

    void worker_ready_and_wait() {
        std::unique_lock<std::mutex> lock(mutex_);
        ++ready_;
        ready_cv_.notify_one();
        go_cv_.wait(lock, [&] { return go_; });
    }

    void wait_until_ready() {
        std::unique_lock<std::mutex> lock(mutex_);
        ready_cv_.wait(lock, [&] { return ready_ == expected_; });
    }

    void release() {
        {
            std::lock_guard<std::mutex> lock(mutex_);
            go_ = true;
        }
        go_cv_.notify_all();
    }

private:
    const unsigned expected_;
    unsigned ready_ = 0;
    bool go_ = false;
    std::mutex mutex_;
    std::condition_variable ready_cv_;
    std::condition_variable go_cv_;
};

double current_thread_cpu_seconds() {
#if defined(_WIN32)
    FILETIME creation{}, exit{}, kernel{}, user{};
    if (!GetThreadTimes(GetCurrentThread(), &creation, &exit, &kernel, &user)) return 0.0;
    ULARGE_INTEGER k{}, u{};
    k.LowPart = kernel.dwLowDateTime;
    k.HighPart = kernel.dwHighDateTime;
    u.LowPart = user.dwLowDateTime;
    u.HighPart = user.dwHighDateTime;
    return static_cast<double>(k.QuadPart + u.QuadPart) * 1.0e-7;
#elif defined(__linux__)
    timespec ts{};
    if (clock_gettime(CLOCK_THREAD_CPUTIME_ID, &ts) != 0) return 0.0;
    return static_cast<double>(ts.tv_sec) + static_cast<double>(ts.tv_nsec) * 1.0e-9;
#else
    return 0.0;
#endif
}

std::uint64_t current_thread_hardware_cycles() {
#if defined(_WIN32)
    ULONG64 cycles = 0;
    return QueryThreadCycleTime(GetCurrentThread(), &cycles) ? static_cast<std::uint64_t>(cycles) : 0;
#else
    return 0;
#endif
}

#if defined(__linux__)
int open_perf_counter(std::uint64_t config) {
    perf_event_attr attr{};
    attr.type = PERF_TYPE_HARDWARE;
    attr.size = sizeof(attr);
    attr.config = config;
    attr.disabled = 1;
    attr.inherit = 1;
    attr.exclude_kernel = 1;
    attr.exclude_hv = 1;
    attr.read_format = PERF_FORMAT_TOTAL_TIME_ENABLED | PERF_FORMAT_TOTAL_TIME_RUNNING;
    return static_cast<int>(syscall(__NR_perf_event_open, &attr, 0, -1, -1, 0));
}
#endif

class HardwareCounters {
public:
    HardwareCounters() {
#if defined(__linux__)
        cycles_fd_ = open_with_error(PERF_COUNT_HW_CPU_CYCLES, cycles_open_error_);
        refs_fd_ = open_with_error(PERF_COUNT_HW_CACHE_REFERENCES, refs_open_error_);
        misses_fd_ = open_with_error(PERF_COUNT_HW_CACHE_MISSES, misses_open_error_);
#endif
    }

    ~HardwareCounters() {
#if defined(__linux__)
        if (cycles_fd_ >= 0) close(cycles_fd_);
        if (refs_fd_ >= 0) close(refs_fd_);
        if (misses_fd_ >= 0) close(misses_fd_);
#endif
    }

    HardwareCounters(const HardwareCounters&) = delete;
    HardwareCounters& operator=(const HardwareCounters&) = delete;

    void start() {
#if defined(__linux__)
        cycles_started_ = start_fd(cycles_fd_, cycles_start_error_);
        refs_started_ = start_fd(refs_fd_, refs_start_error_);
        misses_started_ = start_fd(misses_fd_, misses_start_error_);
#endif
    }

    void stop(TrialMetrics& metrics) {
#if defined(__linux__)
        const CounterReading cycles = stop_fd(cycles_fd_, cycles_started_,
                                               cycles_open_error_, cycles_start_error_);
        const CounterReading references = stop_fd(refs_fd_, refs_started_,
                                                   refs_open_error_, refs_start_error_);
        const CounterReading misses = stop_fd(misses_fd_, misses_started_,
                                              misses_open_error_, misses_start_error_);

        if (cycles.available) {
            metrics.hardware_cycles = cycles.scaled_value;
            metrics.counter_time_enabled = cycles.time_enabled;
            metrics.counter_time_running = cycles.time_running;
            metrics.cycles_available = true;
        }
        if (references.available && misses.available) {
            metrics.cache_references = references.scaled_value;
            metrics.cache_misses = misses.scaled_value;
            metrics.cache_counters_available = true;
        }

        std::ostringstream status;
        status << "cycles=" << cycles.status
               << "; cache_references=" << references.status
               << "; cache_misses=" << misses.status;
        metrics.hardware_counter_status = status.str();
#endif
    }

private:
#if defined(__linux__)
    struct CounterReading {
        std::uint64_t scaled_value = 0;
        std::uint64_t time_enabled = 0;
        std::uint64_t time_running = 0;
        bool available = false;
        std::string status;
    };

    static int open_with_error(std::uint64_t config, std::string& error) {
        const int fd = open_perf_counter(config);
        if (fd < 0) error = std::strerror(errno);
        return fd;
    }

    static bool start_fd(int fd, std::string& error) {
        if (fd < 0) return false;
        if (ioctl(fd, PERF_EVENT_IOC_RESET, 0) == -1 ||
            ioctl(fd, PERF_EVENT_IOC_ENABLE, 0) == -1) {
            error = std::strerror(errno);
            return false;
        }
        return true;
    }

    static CounterReading stop_fd(int fd, bool started,
                                  const std::string& open_error,
                                  const std::string& start_error) {
        CounterReading result;
        if (fd < 0) {
            result.status = "open failed: " + open_error;
            return result;
        }
        if (!started) {
            result.status = "start failed: " + start_error;
            return result;
        }
        if (ioctl(fd, PERF_EVENT_IOC_DISABLE, 0) == -1) {
            result.status = std::string("stop failed: ") + std::strerror(errno);
            return result;
        }

        std::array<std::uint64_t, 3> data{};
        const auto bytes = read(fd, data.data(), sizeof(data));
        if (bytes != static_cast<ssize_t>(sizeof(data)) || data[2] == 0) {
            result.status = "read failed or counter never ran";
            return result;
        }

        result.time_enabled = data[1];
        result.time_running = data[2];
        if (data[2] < data[1]) {
            const long double adjusted = static_cast<long double>(data[0]) *
                                         static_cast<long double>(data[1]) /
                                         static_cast<long double>(data[2]);
            result.scaled_value = static_cast<std::uint64_t>(adjusted + 0.5L);
            result.status = "available (multiplexing-scaled)";
        } else {
            result.scaled_value = data[0];
            result.status = "available";
        }
        result.available = true;
        return result;
    }

    int cycles_fd_ = -1;
    int refs_fd_ = -1;
    int misses_fd_ = -1;
    bool cycles_started_ = false;
    bool refs_started_ = false;
    bool misses_started_ = false;
    std::string cycles_open_error_;
    std::string refs_open_error_;
    std::string misses_open_error_;
    std::string cycles_start_error_;
    std::string refs_start_error_;
    std::string misses_start_error_;
#endif
};

bool pin_current_thread(const CpuTarget& target) {
#if defined(_WIN32)
    GROUP_AFFINITY affinity{};
    affinity.Group = static_cast<WORD>(target.processor_group);
    affinity.Mask = static_cast<KAFFINITY>(1) << target.logical_cpu;
    return SetThreadGroupAffinity(GetCurrentThread(), &affinity, nullptr) != 0;
#elif defined(__linux__)
    cpu_set_t affinity;
    CPU_ZERO(&affinity);
    CPU_SET(target.logical_cpu, &affinity);
    return pthread_setaffinity_np(pthread_self(), sizeof(affinity), &affinity) == 0;
#else
    (void)target;
    return false;
#endif
}

std::uint64_t splitmix64(std::uint64_t& state) {
    std::uint64_t z = (state += 0x9e3779b97f4a7c15ull);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ull;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebull;
    return z ^ (z >> 31);
}

std::vector<Event> make_events(std::uint64_t count) {
    std::vector<Event> events(static_cast<std::size_t>(count));
    std::uint64_t state = 0x4353434f48455245ull;
    for (std::uint64_t i = 0; i < count; ++i) {
        const auto x = splitmix64(state);
        events[static_cast<std::size_t>(i)] = Event{
            static_cast<std::uint32_t>(x & (MODEL_ENTRIES - 1)),
            static_cast<std::uint16_t>((x >> 20) & (MAX_GROUPS - 1)),
            static_cast<std::uint16_t>(1 + ((x >> 40) & 7)),
        };
    }
    return events;
}

std::vector<std::uint32_t> make_model() {
    std::vector<std::uint32_t> model(MODEL_ENTRIES);
    std::uint64_t state = 0x5245414453484152ull;
    for (auto& value : model) value = static_cast<std::uint32_t>(splitmix64(state));
    return model;
}

class WorkloadState {
public:
    void reset(unsigned workers) {
        for (auto& counter : shared_groups_) counter.value.store(0, std::memory_order_relaxed);
        for (unsigned i = 0; i < workers; ++i) {
            compact_.value[i].store(0, std::memory_order_relaxed);
            padded_[i].value.store(0, std::memory_order_relaxed);
            worker_results_[i] = WorkerResult{};
        }
    }

    std::array<PaddedAtomicCounter, MAX_GROUPS> shared_groups_{};
    CompactCounterBank compact_{};
    std::array<PaddedAtomicCounter, MAX_WORKERS> padded_{};
    std::array<WorkerResult, MAX_WORKERS> worker_results_{};
};

inline void process_one_event(
    Configuration config,
    unsigned worker,
    unsigned hot_groups,
    const Event& event,
    std::uint64_t index,
    const std::vector<std::uint32_t>& model,
    WorkloadState& state,
    std::uint64_t& local_score,
    std::uint64_t& local_total,
    std::array<std::uint64_t, MAX_GROUPS>& local_groups) {

    const std::uint64_t parameter = model[event.feature_index];  // Common read-only sharing.
    const std::uint64_t transformed =
        (parameter * 0x9e3779b1ull + static_cast<std::uint64_t>(event.value) * 17ull + index) & 0xffffull;
    const std::uint64_t delta = 1ull + (transformed & 7ull);
    local_score += transformed;
    const unsigned group = event.group_id % hot_groups;

    switch (config) {
        case Configuration::Baseline:
            local_total += delta;
            break;
        case Configuration::TrueSharing:
            state.shared_groups_[group].value.fetch_add(delta, std::memory_order_relaxed);
            break;
        case Configuration::FalseSharing:
            state.compact_.value[worker].fetch_add(delta, std::memory_order_relaxed);
            break;
        case Configuration::FalseSharingFree:
            state.padded_[worker].value.fetch_add(delta, std::memory_order_relaxed);
            break;
        case Configuration::Redesigned:
            local_groups[group] += delta;
            break;
    }
}

TrialMetrics run_trial(
    Configuration config,
    unsigned workers,
    std::uint64_t event_count,
    unsigned hot_groups,
    const std::string& assignment,
    bool pin_threads,
    const std::vector<CpuTarget>& cpu_targets,
    const std::vector<Event>& events,
    const std::vector<std::uint32_t>& model,
    WorkloadState& state) {

    state.reset(workers);
    StartGate gate(workers);
    std::atomic<unsigned> pinned{0};
    HardwareCounters counters;  // Open before thread creation so Linux counters can inherit.
    std::vector<std::thread> threads;
    threads.reserve(workers);

    for (unsigned worker = 0; worker < workers; ++worker) {
        threads.emplace_back([&, worker] {
            if (pin_threads && worker < cpu_targets.size() && pin_current_thread(cpu_targets[worker])) {
                pinned.fetch_add(1, std::memory_order_relaxed);
            }
            gate.worker_ready_and_wait();

            const double worker_cpu_start = current_thread_cpu_seconds();
            const std::uint64_t worker_cycles_start = current_thread_hardware_cycles();
            std::uint64_t local_score = 0;
            std::uint64_t local_total = 0;
            std::array<std::uint64_t, MAX_GROUPS> local_groups{};

            if (assignment == "contiguous") {
                const std::uint64_t begin = (event_count * worker) / workers;
                const std::uint64_t end = (event_count * (worker + 1)) / workers;
                for (std::uint64_t i = begin; i < end; ++i) {
                    process_one_event(config, worker, hot_groups, events[static_cast<std::size_t>(i)], i,
                                      model, state, local_score, local_total, local_groups);
                }
            } else {
                for (std::uint64_t i = worker; i < event_count; i += workers) {
                    process_one_event(config, worker, hot_groups, events[static_cast<std::size_t>(i)], i,
                                      model, state, local_score, local_total, local_groups);
                }
            }

            auto& result = state.worker_results_[worker];
            const std::uint64_t worker_cycles_end = current_thread_hardware_cycles();
            const double worker_cpu_end = current_thread_cpu_seconds();
            result.score_checksum = local_score;
            result.private_total = local_total;
            result.local_groups = local_groups;
            result.cpu_seconds = std::max(0.0, worker_cpu_end - worker_cpu_start);
            if (worker_cycles_start != 0 && worker_cycles_end >= worker_cycles_start) {
                result.hardware_cycles = worker_cycles_end - worker_cycles_start;
                result.cycles_available = true;
            }
        });
    }

    gate.wait_until_ready();
    counters.start();
    const auto wall_start = std::chrono::steady_clock::now();
    gate.release();
    for (auto& thread : threads) thread.join();

    TrialMetrics metrics;
    metrics.pinned_workers = pinned.load(std::memory_order_relaxed);

    for (unsigned worker = 0; worker < workers; ++worker) {
        metrics.score_checksum += state.worker_results_[worker].score_checksum;
        metrics.cpu_seconds += state.worker_results_[worker].cpu_seconds;
#if defined(_WIN32)
        metrics.hardware_cycles += state.worker_results_[worker].hardware_cycles;
        metrics.cycles_available = metrics.cycles_available || state.worker_results_[worker].cycles_available;
#endif
    }

    // Final reduction is intentionally inside the timed pipeline.
    const double reduction_cpu_start = current_thread_cpu_seconds();
#if defined(_WIN32)
    const std::uint64_t reduction_cycles_start = current_thread_hardware_cycles();
#endif
    switch (config) {
        case Configuration::Baseline:
            for (unsigned worker = 0; worker < workers; ++worker) {
                metrics.aggregate_checksum += state.worker_results_[worker].private_total;
            }
            break;
        case Configuration::TrueSharing:
            for (unsigned group = 0; group < hot_groups; ++group) {
                metrics.aggregate_checksum += state.shared_groups_[group].value.load(std::memory_order_relaxed);
            }
            break;
        case Configuration::FalseSharing:
            for (unsigned worker = 0; worker < workers; ++worker) {
                metrics.aggregate_checksum += state.compact_.value[worker].load(std::memory_order_relaxed);
            }
            break;
        case Configuration::FalseSharingFree:
            for (unsigned worker = 0; worker < workers; ++worker) {
                metrics.aggregate_checksum += state.padded_[worker].value.load(std::memory_order_relaxed);
            }
            break;
        case Configuration::Redesigned:
            for (unsigned worker = 0; worker < workers; ++worker) {
                for (unsigned group = 0; group < hot_groups; ++group) {
                    metrics.aggregate_checksum += state.worker_results_[worker].local_groups[group];
                }
            }
            break;
    }
#if defined(_WIN32)
    const std::uint64_t reduction_cycles_end = current_thread_hardware_cycles();
#endif
    const double reduction_cpu_end = current_thread_cpu_seconds();
    metrics.cpu_seconds += std::max(0.0, reduction_cpu_end - reduction_cpu_start);
#if defined(_WIN32)
    if (reduction_cycles_start != 0 && reduction_cycles_end >= reduction_cycles_start) {
        metrics.hardware_cycles += reduction_cycles_end - reduction_cycles_start;
        metrics.cycles_available = true;
    }
    metrics.hardware_counter_status = metrics.cycles_available
        ? "Windows QueryThreadCycleTime available; cache events unavailable"
        : "Windows QueryThreadCycleTime unavailable";
#endif

    const auto wall_end = std::chrono::steady_clock::now();
    counters.stop(metrics);
    metrics.wall_seconds = std::chrono::duration<double>(wall_end - wall_start).count();
    return metrics;
}

std::vector<unsigned> worker_counts(unsigned max_workers) {
    std::vector<unsigned> counts;
    for (unsigned value = 1; value <= max_workers;) {
        counts.push_back(value);
        if (value > max_workers / 2) break;
        value *= 2;
    }
    if (counts.empty() || counts.back() != max_workers) counts.push_back(max_workers);
    return counts;
}

TrialMetrics select_median(std::vector<TrialMetrics> trials) {
    std::sort(trials.begin(), trials.end(), [](const auto& left, const auto& right) {
        return left.wall_seconds < right.wall_seconds;
    });
    return trials[trials.size() / 2];
}

Result benchmark_one(
    Configuration config,
    unsigned workers,
    const Options& options,
    const std::vector<CpuTarget>& cpu_targets,
    const std::vector<Event>& events,
    const std::vector<std::uint32_t>& model,
    WorkloadState& state) {

    if (options.warmup) {
        const std::uint64_t warmup_events = std::min<std::uint64_t>(options.events, 1ull << 20);
        (void)run_trial(config, workers, warmup_events, options.hot_groups, options.assignment,
                        options.pin_threads, cpu_targets, events, model, state);
    }

    std::vector<TrialMetrics> trials;
    trials.reserve(options.repetitions);
    for (unsigned repetition = 0; repetition < options.repetitions; ++repetition) {
        trials.push_back(run_trial(config, workers, options.events, options.hot_groups,
                                   options.assignment, options.pin_threads, cpu_targets, events, model, state));
    }

    Result result;
    result.configuration = config;
    result.workers = workers;
    result.events = options.events;
    result.repetitions = options.repetitions;
    result.median = select_median(std::move(trials));
    result.throughput_mrecords =
        (static_cast<double>(options.events) / 1.0e6) / result.median.wall_seconds;
    result.average_active_cores = result.median.cpu_seconds / result.median.wall_seconds;
    result.worker_cpu_utilization_percent =
        100.0 * result.average_active_cores / static_cast<double>(workers);
    if (result.median.cycles_available) {
        result.cycles_per_event = static_cast<double>(result.median.hardware_cycles) /
                                  static_cast<double>(options.events);
    }
    if (result.median.cache_counters_available && result.median.cache_references != 0) {
        result.cache_miss_rate_percent =
            100.0 * static_cast<double>(result.median.cache_misses) /
            static_cast<double>(result.median.cache_references);
    }
    if (config == Configuration::TrueSharing || config == Configuration::FalseSharing ||
        config == Configuration::FalseSharingFree) {
        result.hot_loop_atomic_writes = options.events;
    }
    if (workers > 1 && (config == Configuration::TrueSharing || config == Configuration::FalseSharing)) {
        result.coherence_sensitive_writes = options.events;
    }
    return result;
}

std::string optional_integer(bool available, std::uint64_t value) {
    return available ? std::to_string(value) : std::string();
}

std::string optional_float(bool available, double value, int precision = 4) {
    if (!available) return {};
    std::ostringstream out;
    out << std::fixed << std::setprecision(precision) << value;
    return out.str();
}

std::string csv_quote(const std::string& value) {
    std::string escaped;
    escaped.reserve(value.size() + 2);
    escaped.push_back('"');
    for (const char character : value) {
        if (character == '"') escaped.push_back('"');
        escaped.push_back(character);
    }
    escaped.push_back('"');
    return escaped;
}

void write_csv(const std::string& path, const std::vector<Result>& results,
               const Options& options, unsigned detected_threads) {
    std::ofstream out(path);
    if (!out) throw std::runtime_error("Could not open CSV output: " + path);
    out << "configuration,configuration_title,workers,detected_hardware_threads,events,event_bytes,"
           "model_bytes,hot_groups,assignment,repetitions,median_time_ms,throughput_mrecords_s,"
           "speedup,efficiency_pct,cpu_utilization_pct,average_active_cores,hardware_cycles,"
           "cycles_per_event,cache_references,cache_misses,cache_miss_rate_pct,"
           "counter_time_enabled_ns,counter_time_running_ns,hardware_counter_status,"
           "hot_loop_atomic_writes,coherence_sensitive_writes,pinned_workers,"
           "score_checksum,aggregate_checksum\n";
    for (const auto& result : results) {
        out << config_key(result.configuration) << ',' << csv_quote(config_title(result.configuration)) << ','
            << result.workers << ',' << detected_threads << ',' << result.events << ','
            << result.events * sizeof(Event) << ',' << MODEL_ENTRIES * sizeof(std::uint32_t) << ','
            << options.hot_groups << ',' << options.assignment << ',' << result.repetitions << ','
            << std::fixed << std::setprecision(6) << result.median.wall_seconds * 1000.0 << ','
            << result.throughput_mrecords << ','
            << optional_float(std::isfinite(result.speedup), result.speedup, 6) << ','
            << optional_float(std::isfinite(result.efficiency_percent), result.efficiency_percent, 6) << ','
            << result.worker_cpu_utilization_percent << ',' << result.average_active_cores << ','
            << optional_integer(result.median.cycles_available, result.median.hardware_cycles) << ','
            << optional_float(result.median.cycles_available, result.cycles_per_event, 6) << ','
            << optional_integer(result.median.cache_counters_available, result.median.cache_references) << ','
            << optional_integer(result.median.cache_counters_available, result.median.cache_misses) << ','
            << optional_float(result.median.cache_counters_available, result.cache_miss_rate_percent, 6) << ','
            << result.median.counter_time_enabled << ',' << result.median.counter_time_running << ','
            << csv_quote(result.median.hardware_counter_status) << ','
            << result.hot_loop_atomic_writes << ',' << result.coherence_sensitive_writes << ','
            << result.median.pinned_workers << ',' << result.median.score_checksum << ','
            << result.median.aggregate_checksum << '\n';
    }
}

std::string cpu_target_description(const CpuTarget& target) {
    std::ostringstream out;
#if defined(_WIN32)
    out << "group " << target.processor_group << ", logical CPU " << target.logical_cpu;
#else
    out << "logical CPU " << target.logical_cpu;
    if (target.package_id >= 0) out << ", package " << target.package_id;
#endif
    if (target.core_id >= 0) out << ", core " << target.core_id;
    out << ", sibling index " << target.sibling_index;
    return out.str();
}

void print_layout(const WorkloadState& state, std::size_t detected_line_bytes) {
    const auto compact0 = reinterpret_cast<std::uintptr_t>(&state.compact_.value[0]);
    const auto compact1 = reinterpret_cast<std::uintptr_t>(&state.compact_.value[1]);
    const auto padded0 = reinterpret_cast<std::uintptr_t>(&state.padded_[0]);
    const auto padded1 = reinterpret_cast<std::uintptr_t>(&state.padded_[1]);
    const auto shared0 = reinterpret_cast<std::uintptr_t>(&state.shared_groups_[0]);
    const auto shared1 = reinterpret_cast<std::uintptr_t>(&state.shared_groups_[1]);

    const bool verified = detected_line_bytes == CACHE_LINE_BYTES;
    std::cout << "\nDATA LAYOUT CHECK\n"
              << "--------------------------------------------------------------------------\n"
              << "Padding/alignment size       : " << CACHE_LINE_BYTES << " bytes\n"
              << "Detected L1 data-line size   : ";
    if (detected_line_bytes == 0) std::cout << "unavailable\n";
    else std::cout << detected_line_bytes << " bytes\n";
    std::cout << "Cache-line verification      : "
              << (detected_line_bytes == 0 ? "NOT AVAILABLE" : (verified ? "PASS" : "MISMATCH")) << '\n'
              << "Compact counter stride       : " << (compact1 - compact0) << " bytes\n"
              << "Compact counters per line    : " << CACHE_LINE_BYTES / (compact1 - compact0) << "\n"
              << "Padded counter stride        : " << (padded1 - padded0) << " bytes\n"
              << "True-shared group stride     : " << (shared1 - shared0) << " bytes\n"
              << "Interpretation                : compact counters can share a cache line;\n"
              << "                                padded/group counters occupy separate lines.\n";
    if (detected_line_bytes != 0 && !verified) {
        std::cout << "WARNING                       : change CACHE_LINE_BYTES to the detected size,\n"
                  << "                                rebuild, and rerun before using the results.\n";
    }
}

void print_result_table(Configuration config, const std::vector<Result>& results) {
    std::cout << "\n" << config_title(config) << "\n"
              << "----------------------------------------------------------------------------------------------------\n"
              << std::left << std::setw(8) << "Workers"
              << std::right << std::setw(12) << "Time(ms)"
              << std::setw(14) << "Mrec/s"
              << std::setw(11) << "Speedup"
              << std::setw(10) << "Eff(%)"
              << std::setw(12) << "CPU use(%)"
              << std::setw(14) << "Cycles/item"
              << std::setw(11) << "Pinned" << '\n';

    for (const auto& result : results) {
        if (result.configuration != config) continue;
        std::ostringstream cycles;
        if (result.median.cycles_available) cycles << std::fixed << std::setprecision(2) << result.cycles_per_event;
        else cycles << "N/A";
        std::ostringstream pinned;
        pinned << result.median.pinned_workers << '/' << result.workers;
        std::ostringstream speedup;
        if (std::isfinite(result.speedup)) speedup << std::fixed << std::setprecision(3) << result.speedup;
        else speedup << "N/A";
        std::ostringstream efficiency;
        if (std::isfinite(result.efficiency_percent)) {
            efficiency << std::fixed << std::setprecision(3) << result.efficiency_percent;
        } else {
            efficiency << "N/A";
        }
        std::cout << std::left << std::setw(8) << result.workers
                  << std::right << std::fixed << std::setprecision(3)
                  << std::setw(12) << result.median.wall_seconds * 1000.0
                  << std::setw(14) << result.throughput_mrecords
                  << std::setw(11) << speedup.str()
                  << std::setw(10) << efficiency.str()
                  << std::setw(12) << result.worker_cpu_utilization_percent
                  << std::setw(14) << cycles.str()
                  << std::setw(11) << pinned.str() << '\n';
    }
}

void print_max_worker_comparison(const std::vector<Result>& results) {
    unsigned max_workers = 0;
    for (const auto& result : results) max_workers = std::max(max_workers, result.workers);
    std::cout << "\nMAX-WORKER COMPARISON (" << max_workers << " workers)\n"
              << "----------------------------------------------------------------------------------------------------\n"
              << std::left << std::setw(23) << "Configuration"
              << std::right << std::setw(12) << "Time(ms)"
              << std::setw(12) << "Speedup"
              << std::setw(14) << "Mrec/s"
              << std::setw(17) << "Atomic writes"
              << std::setw(18) << "Sensitive writes" << '\n';
    for (const auto& result : results) {
        if (result.workers != max_workers) continue;
        std::cout << std::left << std::setw(23) << config_key(result.configuration)
                  << std::right << std::fixed << std::setprecision(3)
                  << std::setw(12) << result.median.wall_seconds * 1000.0
                  << std::setw(12) << result.speedup
                  << std::setw(14) << result.throughput_mrecords
                  << std::setw(17) << result.hot_loop_atomic_writes
                  << std::setw(18) << result.coherence_sensitive_writes << '\n';
    }
    std::cout << "\nSensitive writes are an instrumentation proxy, not measured ownership transfers.\n";
}

bool validate(const std::vector<Result>& results) {
    if (results.empty()) return false;
    const auto expected_score = results.front().median.score_checksum;
    const auto expected_aggregate = results.front().median.aggregate_checksum;
    for (const auto& result : results) {
        if (result.median.score_checksum != expected_score ||
            result.median.aggregate_checksum != expected_aggregate ||
            !std::isfinite(result.median.wall_seconds) || result.median.wall_seconds <= 0.0) {
            return false;
        }
    }
    return true;
}

void write_max_worker_summary(const fs::path& path, const std::vector<Result>& results) {
    unsigned max_workers = 0;
    for (const auto& result : results) max_workers = std::max(max_workers, result.workers);
    std::ofstream out(path);
    if (!out) throw std::runtime_error("Could not write summary CSV: " + path.string());
    out << "configuration,workers,median_time_ms,throughput_mrecords_s,speedup,efficiency_pct,"
           "cpu_utilization_pct,hardware_cycles,cycles_per_event,cache_references,cache_misses,"
           "cache_miss_rate_pct,hot_loop_atomic_writes,coherence_sensitive_writes\n";
    for (const auto& result : results) {
        if (result.workers != max_workers) continue;
        out << config_key(result.configuration) << ',' << result.workers << ','
            << std::fixed << std::setprecision(6) << result.median.wall_seconds * 1000.0 << ','
            << result.throughput_mrecords << ',' << result.speedup << ',' << result.efficiency_percent << ','
            << result.worker_cpu_utilization_percent << ','
            << optional_integer(result.median.cycles_available, result.median.hardware_cycles) << ','
            << optional_float(result.median.cycles_available, result.cycles_per_event, 6) << ','
            << optional_integer(result.median.cache_counters_available, result.median.cache_references) << ','
            << optional_integer(result.median.cache_counters_available, result.median.cache_misses) << ','
            << optional_float(result.median.cache_counters_available, result.cache_miss_rate_percent, 6) << ','
            << result.hot_loop_atomic_writes << ',' << result.coherence_sensitive_writes << '\n';
    }
}

std::string svg_escape(const std::string& text) {
    std::string escaped;
    escaped.reserve(text.size());
    for (const char character : text) {
        switch (character) {
            case '&': escaped += "&amp;"; break;
            case '<': escaped += "&lt;"; break;
            case '>': escaped += "&gt;"; break;
            case '\"': escaped += "&quot;"; break;
            case '\'': escaped += "&apos;"; break;
            default: escaped += character; break;
        }
    }
    return escaped;
}

std::string axis_number(double value) {
    std::ostringstream out;
    if (std::abs(value) >= 1000.0) out << std::fixed << std::setprecision(0) << value;
    else if (std::abs(value) >= 100.0) out << std::fixed << std::setprecision(1) << value;
    else out << std::fixed << std::setprecision(2) << value;
    return out.str();
}

const char* chart_label(Configuration config) {
    switch (config) {
        case Configuration::Baseline: return "Baseline";
        case Configuration::TrueSharing: return "True sharing";
        case Configuration::FalseSharing: return "False sharing";
        case Configuration::FalseSharingFree: return "Padded counters";
        case Configuration::Redesigned: return "Redesigned";
    }
    return "Unknown";
}

const char* chart_color(Configuration config) {
    switch (config) {
        case Configuration::Baseline: return "#4C78A8";
        case Configuration::TrueSharing: return "#E45756";
        case Configuration::FalseSharing: return "#F58518";
        case Configuration::FalseSharingFree: return "#72B7B2";
        case Configuration::Redesigned: return "#54A24B";
    }
    return "#333333";
}

struct ChartSeries {
    std::string label;
    std::string color;
    std::vector<double> values;
    bool dashed = false;
};

std::vector<unsigned> chart_workers(const std::vector<Result>& results) {
    std::set<unsigned> unique;
    for (const auto& result : results) unique.insert(result.workers);
    return {unique.begin(), unique.end()};
}

std::vector<ChartSeries> make_metric_series(
    const std::vector<Result>& results,
    const std::vector<unsigned>& workers,
    const std::function<double(const Result&)>& getter) {

    const std::array<Configuration, 5> configurations{
        Configuration::Baseline, Configuration::TrueSharing, Configuration::FalseSharing,
        Configuration::FalseSharingFree, Configuration::Redesigned};
    std::vector<ChartSeries> series;
    for (const auto config : configurations) {
        ChartSeries current{chart_label(config), chart_color(config), {}, false};
        for (const unsigned worker : workers) {
            double value = std::numeric_limits<double>::quiet_NaN();
            for (const auto& result : results) {
                if (result.configuration == config && result.workers == worker) {
                    value = getter(result);
                    break;
                }
            }
            current.values.push_back(value);
        }
        series.push_back(std::move(current));
    }
    return series;
}

void write_line_chart(
    const fs::path& path,
    const std::string& title,
    const std::string& y_label,
    const std::vector<unsigned>& workers,
    const std::vector<ChartSeries>& series) {

    constexpr double width = 1200.0;
    constexpr double height = 720.0;
    constexpr double left = 115.0;
    constexpr double right = 55.0;
    constexpr double top = 175.0;
    constexpr double bottom = 85.0;
    const double plot_width = width - left - right;
    const double plot_height = height - top - bottom;

    double y_max = 0.0;
    for (const auto& item : series) {
        for (const double value : item.values) {
            if (std::isfinite(value)) y_max = std::max(y_max, value);
        }
    }
    y_max = y_max > 0.0 ? y_max * 1.10 : 1.0;

    auto x_position = [&](std::size_t index) {
        return workers.size() <= 1 ? left + plot_width / 2.0
                                   : left + plot_width * static_cast<double>(index) /
                                                static_cast<double>(workers.size() - 1);
    };
    auto y_position = [&](double value) { return top + plot_height * (1.0 - value / y_max); };

    std::ofstream out(path);
    if (!out) throw std::runtime_error("Could not write SVG graph: " + path.string());
    out << "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
        << "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1200\" height=\"720\" viewBox=\"0 0 1200 720\">\n"
        << "<rect width=\"1200\" height=\"720\" fill=\"white\"/>\n"
        << "<text x=\"600\" y=\"45\" text-anchor=\"middle\" font-family=\"Arial\" font-size=\"30\" font-weight=\"bold\">"
        << svg_escape(title) << "</text>\n";

    for (std::size_t index = 0; index < series.size(); ++index) {
        const double legend_x = 130.0 + static_cast<double>(index % 3) * 345.0;
        const double legend_y = 82.0 + static_cast<double>(index / 3) * 42.0;
        out << "<line x1=\"" << legend_x << "\" y1=\"" << legend_y
            << "\" x2=\"" << legend_x + 42.0 << "\" y2=\"" << legend_y
            << "\" stroke=\"" << series[index].color << "\" stroke-width=\"5\""
            << (series[index].dashed ? " stroke-dasharray=\"9,8\"" : "") << "/>\n"
            << "<circle cx=\"" << legend_x + 21.0 << "\" cy=\"" << legend_y
            << "\" r=\"6\" fill=\"" << series[index].color << "\"/>\n"
            << "<text x=\"" << legend_x + 55.0 << "\" y=\"" << legend_y + 7.0
            << "\" font-family=\"Arial\" font-size=\"21\">" << svg_escape(series[index].label)
            << "</text>\n";
    }

    for (unsigned tick = 0; tick <= 5; ++tick) {
        const double value = y_max * tick / 5.0;
        const double y = y_position(value);
        out << "<line x1=\"" << left << "\" y1=\"" << y << "\" x2=\"" << left + plot_width
            << "\" y2=\"" << y << "\" stroke=\"#D6D6D6\" stroke-width=\"1\" stroke-dasharray=\"6,5\"/>\n"
            << "<text x=\"" << left - 15.0 << "\" y=\"" << y + 7.0
            << "\" text-anchor=\"end\" font-family=\"Arial\" font-size=\"18\">"
            << axis_number(value) << "</text>\n";
    }

    out << "<line x1=\"" << left << "\" y1=\"" << top << "\" x2=\"" << left
        << "\" y2=\"" << top + plot_height << "\" stroke=\"black\" stroke-width=\"2\"/>\n"
        << "<line x1=\"" << left << "\" y1=\"" << top + plot_height << "\" x2=\""
        << left + plot_width << "\" y2=\"" << top + plot_height
        << "\" stroke=\"black\" stroke-width=\"2\"/>\n";

    for (std::size_t index = 0; index < workers.size(); ++index) {
        const double x = x_position(index);
        out << "<line x1=\"" << x << "\" y1=\"" << top + plot_height << "\" x2=\"" << x
            << "\" y2=\"" << top + plot_height + 8.0 << "\" stroke=\"black\" stroke-width=\"2\"/>\n"
            << "<text x=\"" << x << "\" y=\"" << top + plot_height + 34.0
            << "\" text-anchor=\"middle\" font-family=\"Arial\" font-size=\"19\">"
            << workers[index] << "</text>\n";
    }

    for (const auto& item : series) {
        std::ostringstream points;
        for (std::size_t index = 0; index < item.values.size(); ++index) {
            if (!std::isfinite(item.values[index])) continue;
            points << x_position(index) << ',' << y_position(item.values[index]) << ' ';
        }
        out << "<polyline fill=\"none\" stroke=\"" << item.color << "\" stroke-width=\"4\" points=\""
            << points.str() << "\"" << (item.dashed ? " stroke-dasharray=\"9,8\"" : "") << "/>\n";
        for (std::size_t index = 0; index < item.values.size(); ++index) {
            if (!std::isfinite(item.values[index])) continue;
            out << "<circle cx=\"" << x_position(index) << "\" cy=\"" << y_position(item.values[index])
                << "\" r=\"6\" fill=\"" << item.color << "\"/>\n";
        }
    }

    out << "<text x=\"" << left + plot_width / 2.0 << "\" y=\"690\" text-anchor=\"middle\" "
        << "font-family=\"Arial\" font-size=\"22\">Worker threads</text>\n"
        << "<text x=\"28\" y=\"" << top + plot_height / 2.0 << "\" text-anchor=\"middle\" "
        << "font-family=\"Arial\" font-size=\"22\" transform=\"rotate(-90 28 " << top + plot_height / 2.0
        << ")\">" << svg_escape(y_label) << "</text>\n</svg>\n";
}

void write_bar_chart(const fs::path& path, const std::vector<Result>& results) {
    unsigned max_workers = 0;
    for (const auto& result : results) max_workers = std::max(max_workers, result.workers);
    std::vector<const Result*> selected;
    for (const auto& result : results) if (result.workers == max_workers) selected.push_back(&result);
    double y_max = 0.0;
    for (const auto* result : selected) y_max = std::max(y_max, result->median.wall_seconds * 1000.0);
    y_max = y_max > 0.0 ? y_max * 1.16 : 1.0;

    constexpr double width = 1200.0;
    constexpr double height = 720.0;
    constexpr double left = 110.0;
    constexpr double right = 45.0;
    constexpr double top = 100.0;
    constexpr double bottom = 135.0;
    const double plot_width = width - left - right;
    const double plot_height = height - top - bottom;
    const double slot = plot_width / static_cast<double>(selected.size());
    const double bar_width = slot * 0.64;

    std::ofstream out(path);
    if (!out) throw std::runtime_error("Could not write SVG graph: " + path.string());
    out << "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
        << "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1200\" height=\"720\" viewBox=\"0 0 1200 720\">\n"
        << "<rect width=\"1200\" height=\"720\" fill=\"white\"/>\n"
        << "<text x=\"600\" y=\"48\" text-anchor=\"middle\" font-family=\"Arial\" font-size=\"30\" font-weight=\"bold\">"
        << "Configuration Comparison at " << max_workers << " Workers</text>\n";

    for (unsigned tick = 0; tick <= 5; ++tick) {
        const double value = y_max * tick / 5.0;
        const double y = top + plot_height * (1.0 - value / y_max);
        out << "<line x1=\"" << left << "\" y1=\"" << y << "\" x2=\"" << left + plot_width
            << "\" y2=\"" << y << "\" stroke=\"#D6D6D6\" stroke-width=\"1\" stroke-dasharray=\"6,5\"/>\n"
            << "<text x=\"" << left - 15.0 << "\" y=\"" << y + 7.0
            << "\" text-anchor=\"end\" font-family=\"Arial\" font-size=\"18\">"
            << axis_number(value) << "</text>\n";
    }
    out << "<line x1=\"" << left << "\" y1=\"" << top << "\" x2=\"" << left
        << "\" y2=\"" << top + plot_height << "\" stroke=\"black\" stroke-width=\"2\"/>\n"
        << "<line x1=\"" << left << "\" y1=\"" << top + plot_height << "\" x2=\""
        << left + plot_width << "\" y2=\"" << top + plot_height
        << "\" stroke=\"black\" stroke-width=\"2\"/>\n";

    for (std::size_t index = 0; index < selected.size(); ++index) {
        const auto* result = selected[index];
        const double value = result->median.wall_seconds * 1000.0;
        const double x = left + slot * static_cast<double>(index) + (slot - bar_width) / 2.0;
        const double bar_height = plot_height * value / y_max;
        const double y = top + plot_height - bar_height;
        out << "<rect x=\"" << x << "\" y=\"" << y << "\" width=\"" << bar_width
            << "\" height=\"" << bar_height << "\" fill=\"" << chart_color(result->configuration) << "\"/>\n"
            << "<text x=\"" << x + bar_width / 2.0 << "\" y=\"" << y - 10.0
            << "\" text-anchor=\"middle\" font-family=\"Arial\" font-size=\"18\">"
            << axis_number(value) << "</text>\n"
            << "<text x=\"" << x + bar_width / 2.0 << "\" y=\"" << top + plot_height + 32.0
            << "\" text-anchor=\"middle\" font-family=\"Arial\" font-size=\"17\" transform=\"rotate(18 "
            << x + bar_width / 2.0 << ' ' << top + plot_height + 32.0 << ")\">"
            << svg_escape(chart_label(result->configuration)) << "</text>\n";
    }
    out << "<text x=\"28\" y=\"" << top + plot_height / 2.0 << "\" text-anchor=\"middle\" "
        << "font-family=\"Arial\" font-size=\"22\" transform=\"rotate(-90 28 " << top + plot_height / 2.0
        << ")\">Median execution time (ms)</text>\n</svg>\n";
}

std::vector<std::string> write_graphs(const fs::path& directory, const std::vector<Result>& results) {
    const auto workers = chart_workers(results);
    std::vector<std::string> files;

    auto add_line = [&](const std::string& filename, const std::string& title, const std::string& y_label,
                        const std::function<double(const Result&)>& getter,
                        bool include_ideal = false) {
        auto series = make_metric_series(results, workers, getter);
        if (include_ideal) {
            ChartSeries ideal{"Ideal speedup", "#777777", {}, true};
            for (const unsigned worker : workers) ideal.values.push_back(static_cast<double>(worker));
            series.insert(series.begin(), std::move(ideal));
        }
        write_line_chart(directory / filename, title, y_label, workers, series);
        files.push_back(filename);
    };

    add_line("execution_time_vs_workers.svg", "Execution Time vs Worker Threads",
             "Median execution time (ms)",
             [](const Result& result) { return result.median.wall_seconds * 1000.0; });
    add_line("speedup_vs_workers.svg", "Speedup vs Worker Threads",
             "Speedup over same configuration at 1 worker",
             [](const Result& result) { return result.speedup; }, true);
    add_line("throughput_vs_workers.svg", "Throughput vs Worker Threads",
             "Throughput (million records/s)",
             [](const Result& result) { return result.throughput_mrecords; });
    add_line("cpu_utilization_vs_workers.svg", "CPU Utilization vs Worker Threads",
             "Worker CPU utilization (%)",
             [](const Result& result) { return result.worker_cpu_utilization_percent; });

    bool cycles_available = false;
    bool cache_available = false;
    for (const auto& result : results) {
        cycles_available = cycles_available || result.median.cycles_available;
        cache_available = cache_available || result.median.cache_counters_available;
    }
    if (cycles_available) {
        add_line("hardware_cycles_vs_workers.svg", "Hardware Cycles vs Worker Threads",
                 "Summed hardware cycles per input record",
                 [](const Result& result) {
                     return result.median.cycles_available ? result.cycles_per_event
                                                           : std::numeric_limits<double>::quiet_NaN();
                 });
    }
    if (cache_available) {
        add_line("cache_miss_rate_vs_workers.svg", "Hardware Cache Miss Rate vs Worker Threads",
                 "Cache miss rate (%)",
                 [](const Result& result) {
                     return result.median.cache_counters_available ? result.cache_miss_rate_percent
                                                                   : std::numeric_limits<double>::quiet_NaN();
                 });
    }
    write_bar_chart(directory / "max_worker_comparison.svg", results);
    files.push_back("max_worker_comparison.svg");
    return files;
}

void write_system_info_file(
    const fs::path& path,
    const Options& options,
    unsigned logical_threads,
    unsigned physical_cores,
    std::size_t detected_line_bytes,
    const std::vector<CpuTarget>& cpu_targets) {
    std::ofstream out(path);
    if (!out) throw std::runtime_error("Could not write system information: " + path.string());
    out << "Student name: " << STUDENT_NAME << '\n'
        << "Operating system: " << operating_system_string() << '\n'
        << "Processor: " << cpu_brand_string() << '\n'
        << "Physical cores: " << physical_cores << '\n'
        << "Logical processors: " << logical_threads << '\n'
        << "Compiler: " << compiler_string() << '\n'
        << "Compiler flags supplied by user: " << options.compiler_flags << '\n'
        << "Padding/alignment size: " << CACHE_LINE_BYTES << " bytes\n"
        << "Detected L1 data cache-line size: ";
    if (detected_line_bytes == 0) out << "unavailable\n";
    else out << detected_line_bytes << " bytes\n";
    out
        << "Dataset: " << options.events << " events (" << options.events * sizeof(Event) << " bytes)\n"
        << "Read-shared model: " << MODEL_ENTRIES * sizeof(std::uint32_t) << " bytes\n"
        << "Timed repetitions: " << options.repetitions << " (median)\n"
        << "Thread assignment: " << options.assignment << '\n'
        << "Thread affinity requested: " << (options.pin_threads ? "yes" : "no") << '\n'
        << "Timing: synchronized worker body plus final reduction; data generation excluded\n"
        << "CPU placement order: one logical CPU per physical core first, then SMT siblings\n";
    for (std::size_t i = 0; i < cpu_targets.size(); ++i) {
        out << "Worker slot " << i << ": " << cpu_target_description(cpu_targets[i]) << '\n';
    }
}

void write_hardware_note(const fs::path& path, bool cycles_available, bool cache_available,
                         const std::vector<Result>& results) {
    std::ofstream out(path);
    if (!out) throw std::runtime_error("Could not write hardware-counter note: " + path.string());
    out << "EXP-05 hardware-counter availability\n\n"
        << "Hardware cycle counter available: " << (cycles_available ? "YES" : "NO") << '\n'
        << "Hardware cache counters available: " << (cache_available ? "YES" : "NO") << "\n\n";
#if defined(_WIN32)
    out << "Windows worker-thread cycles were collected with QueryThreadCycleTime and summed.\n"
        << "Portable Windows code does not expose generic cache-miss counters. Blank cache-counter fields are not errors.\n";
#elif defined(__linux__)
    if (cache_available) {
        out << "Linux perf_event supplied user-space cycles, cache references, and cache misses.\n"
            << "Each inherited event was read independently and scaled if multiplexing occurred.\n";
    } else {
        out << "The Linux kernel or VM did not permit perf_event cache counters. Do not invent missing values.\n";
    }
#else
    out << "This platform did not expose portable hardware cache counters to the program.\n";
#endif
    out << "Generic cache events are supporting evidence, not direct ownership-transfer measurements.\n"
        << "coherence_sensitive_writes is a program-instrumentation proxy, not a measured ownership-transfer count.\n\n"
        << "Observed counter status messages:\n";
    std::set<std::string> statuses;
    for (const auto& result : results) statuses.insert(result.median.hardware_counter_status);
    for (const auto& status : statuses) out << "- " << status << '\n';
}

}  // namespace

int main(int argc, char** argv) {
    try {
        Options options = parse_options(argc, argv);
        const unsigned detected_threads = std::max(1u, std::thread::hardware_concurrency());
        const auto cpu_targets = make_cpu_targets(detected_threads);
        unsigned physical_cores = physical_core_count(cpu_targets);
        if (physical_cores == 0) physical_cores = std::min<unsigned>(detected_threads, MAX_WORKERS);
        if (options.max_workers == 0) options.max_workers = physical_cores;
        if (options.max_workers < 1 || options.max_workers > cpu_targets.size()) {
            throw std::runtime_error("--max-workers exceeds the available CPU placement targets");
        }
        if (options.single_mode && options.single_workers > cpu_targets.size()) {
            throw std::runtime_error("single-run worker count exceeds the available CPU placement targets");
        }

        const std::size_t cache_line_bytes = detected_cache_line_bytes();
        if (cache_line_bytes != 0 && cache_line_bytes != CACHE_LINE_BYTES) {
            throw std::runtime_error(
                "Detected cache-line size is " + std::to_string(cache_line_bytes) +
                " bytes, but the program was built for " + std::to_string(CACHE_LINE_BYTES) +
                " bytes. Rebuild with -DEXP05_CACHE_LINE_BYTES=" + std::to_string(cache_line_bytes));
        }

        const unsigned maximum_used_workers = options.single_mode ? options.single_workers : options.max_workers;
        std::vector<CpuTarget> used_cpu_targets(cpu_targets.begin(),
                                                cpu_targets.begin() + maximum_used_workers);
        const fs::path result_directory = fs::absolute(options.output_dir);
        fs::create_directories(result_directory);

        const std::array<const char*, 10> generated_files{
            "exp05_terminal_output.txt",
            "system_info.txt",
            "hardware_counter_note.txt",
            "exp05_scaling_results.csv",
            "exp05_max_worker_summary.csv",
            "execution_time_vs_workers.svg",
            "speedup_vs_workers.svg",
            "throughput_vs_workers.svg",
            "cpu_utilization_vs_workers.svg",
            "hardware_cycles_vs_workers.svg",
        };
        for (const char* filename : generated_files) fs::remove(result_directory / filename);
        fs::remove(result_directory / "cache_miss_rate_vs_workers.svg");
        fs::remove(result_directory / "max_worker_comparison.svg");

        std::ofstream terminal_log(result_directory / "exp05_terminal_output.txt");
        if (!terminal_log) throw std::runtime_error("Could not create exp05_terminal_output.txt");
        ScopedCoutTee tee(terminal_log.rdbuf());

        write_system_info_file(result_directory / "system_info.txt", options, detected_threads,
                               physical_cores, cache_line_bytes, used_cpu_targets);

        std::cout << "==============================================================================\n"
                  << "EXP-05 HOST SYSTEM AND METHODOLOGY\n"
                  << "==============================================================================\n"
                  << "Student name                  : " << STUDENT_NAME << "\n"
                  << "Operating system              : " << operating_system_string() << "\n"
                  << "Processor                     : " << cpu_brand_string() << "\n"
                  << "Physical cores                : " << physical_cores << "\n"
                  << "Logical processors            : " << detected_threads << "\n"
                  << "Compiler                      : " << compiler_string() << "\n"
                  << "Compiler flags                : " << options.compiler_flags << "\n"
                  << "Run profile                   : " << (options.single_mode ? "SINGLE" : "FULL") << "\n\n"
                  << "Preparing deterministic input data (excluded from timing)..." << std::flush;

        const auto events = make_events(options.events);
        const auto model = make_model();
        WorkloadState state;
        std::cout << " done\n\n";

        std::cout << "==============================================================================\n"
                  << "EXP-05: CACHE COHERENCE - FINDING THE HIDDEN COST OF SHARING\n"
                  << "==============================================================================\n"
                  << "Input records                 : " << options.events << " ("
                  << std::fixed << std::setprecision(2)
                  << static_cast<double>(options.events * sizeof(Event)) / (1024.0 * 1024.0) << " MiB)\n"
                  << "Read-shared model             : " << MODEL_ENTRIES << " entries (1.00 MiB)\n"
                  << "Detected hardware threads     : " << detected_threads << "\n"
                  << "Maximum workers tested        : "
                  << (options.single_mode ? options.single_workers : options.max_workers) << "\n"
                  << "Timed repetitions             : " << options.repetitions << " (median reported)\n"
                  << "Thread-to-data assignment     : " << options.assignment << "\n"
                  << "Hot true-shared groups        : " << options.hot_groups << "\n"
                  << "Thread affinity requested     : " << (options.pin_threads ? "yes" : "no") << "\n"
                  << "CPU placement policy          : physical cores first, then SMT siblings\n"
                  << "Timing scope                  : worker body + final reduction; data/setup excluded\n"
                  << "Atomic memory order           : relaxed (atomicity without extra ordering)\n";

#if defined(_WIN32)
        std::cout << "Hardware measurement          : Windows QueryThreadCycleTime (summed worker cycles)\n";
#elif defined(__linux__)
        std::cout << "Hardware measurement          : Linux perf_event cycles/cache events when permitted\n";
#else
        std::cout << "Hardware measurement          : platform counters unavailable; timing/CPU use only\n";
#endif

        print_layout(state, cache_line_bytes);

        std::cout << "\nCPU PLACEMENT PLAN\n"
                  << "--------------------------------------------------------------------------\n";
        for (std::size_t i = 0; i < used_cpu_targets.size(); ++i) {
            std::cout << "Worker slot " << std::setw(2) << i << " -> "
                      << cpu_target_description(used_cpu_targets[i]) << '\n';
        }

        const std::array<Configuration, 5> configurations{
            Configuration::Baseline,
            Configuration::TrueSharing,
            Configuration::FalseSharing,
            Configuration::FalseSharingFree,
            Configuration::Redesigned,
        };
        const auto counts = options.single_mode
            ? std::vector<unsigned>{options.single_workers}
            : worker_counts(options.max_workers);

        std::vector<Result> results;
        for (const auto config : configurations) {
            if (options.single_mode && config != options.single_configuration) continue;
            std::vector<Result> config_results;
            for (const unsigned workers : counts) {
                std::cout << "Running " << config_key(config) << " with " << workers << " worker(s)..." << std::flush;
                auto result = benchmark_one(config, workers, options, cpu_targets, events, model, state);
                std::cout << " done (" << std::fixed << std::setprecision(3)
                          << result.median.wall_seconds * 1000.0 << " ms)\n";
                config_results.push_back(result);
            }

            const double one_worker_time = config_results.front().median.wall_seconds;
            for (auto& result : config_results) {
                if (options.single_mode) {
                    result.speedup = std::numeric_limits<double>::quiet_NaN();
                    result.efficiency_percent = std::numeric_limits<double>::quiet_NaN();
                } else {
                    result.speedup = one_worker_time / result.median.wall_seconds;
                    result.efficiency_percent = 100.0 * result.speedup / result.workers;
                }
                results.push_back(result);
            }
            print_result_table(config, results);
        }

        if (!options.single_mode) print_max_worker_comparison(results);

        const bool valid = validate(results);
        std::cout << "\nAUTOMATIC VALIDATION\n"
                  << "--------------------------------------------------------------------------\n"
                  << "Same useful-work checksum in every run : " << (valid ? "PASS" : "FAIL") << "\n"
                  << "Same aggregate result in every run      : " << (valid ? "PASS" : "FAIL") << "\n"
                  << "All measured times are positive         : " << (valid ? "PASS" : "FAIL") << "\n";

        bool any_cycles = false;
        bool any_cache = false;
        for (const auto& result : results) {
            any_cycles = any_cycles || result.median.cycles_available;
            any_cache = any_cache || result.median.cache_counters_available;
        }
        std::cout << "Hardware cycle counter available        : " << (any_cycles ? "YES" : "NO") << "\n"
                  << "Hardware cache counters available       : " << (any_cache ? "YES" : "NO") << "\n";
        if (!any_cache) {
            std::cout << "Note: cache-miss fields will be blank; this is valid when the OS/VM does not expose them.\n";
        }

        write_csv((result_directory / "exp05_scaling_results.csv").string(),
                  results, options, detected_threads);
        if (!options.single_mode) {
            write_max_worker_summary(result_directory / "exp05_max_worker_summary.csv", results);
        }
        write_hardware_note(result_directory / "hardware_counter_note.txt", any_cycles, any_cache, results);
        const auto graph_files = options.single_mode ? std::vector<std::string>{}
                                                     : write_graphs(result_directory, results);

        std::cout << "\n==============================================================================\n"
                  << "OUTPUT FILES\n"
                  << "==============================================================================\n"
                  << "Results directory             : " << result_directory.string() << "\n"
                  << "CSV tables                    : " << (options.single_mode ? 1 : 2) << "\n"
                  << "SVG graphs                    : " << graph_files.size() << "\n";
        for (const auto& filename : graph_files) std::cout << "  - " << filename << '\n';
        std::cout << "Terminal log                  : exp05_terminal_output.txt\n"
                  << "System information            : system_info.txt\n"
                  << "Hardware-counter note         : hardware_counter_note.txt\n"
                  << "\n" << (options.single_mode ? "SINGLE" : "FULL") << " PROFILE COMPLETED "
                  << (valid ? "SUCCESSFULLY" : "WITH VALIDATION FAILURE") << "\n";
        if (!valid) return 2;
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "ERROR: " << error.what() << "\n";
        print_usage(argv[0]);
        return 1;
    }
}
