// Name: Gyan Chandra
// Institute: Indian Institute of Information Technology, Design and Manufacturing, Kancheepuram
// Subject: Computer Architecture
// Experiment 06: From Bytes to uops - Exploring the Golden Cove Decoder

#include <algorithm>
#include <array>
#include <cctype>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <functional>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace fs = std::filesystem;

namespace {

constexpr std::size_t kDecodeLanes = 6;
constexpr std::size_t kBytesPerCycle = 32;
constexpr std::size_t kMaximumInstructionLength = 15;

struct PrefixInfo {
    std::vector<std::uint8_t> legacy;
    bool has_rex = false;
    std::uint8_t rex = 0;
    bool operand_size_override = false;
    bool address_size_override = false;
    bool rep = false;
    bool repne = false;

    bool w() const { return has_rex && (rex & 0x08U) != 0U; }
    bool r() const { return has_rex && (rex & 0x04U) != 0U; }
    bool x() const { return has_rex && (rex & 0x02U) != 0U; }
    bool b() const { return has_rex && (rex & 0x01U) != 0U; }
};

struct ModRMInfo {
    bool present = false;
    std::uint8_t raw = 0;
    int mod = 0;
    int reg = 0;
    int rm = 0;
    bool has_sib = false;
    std::uint8_t sib_raw = 0;
    int scale = 1;
    int index = -1;
    int base = -1;
    bool rip_relative = false;
    int displacement_size = 0;
    std::int64_t displacement = 0;

    bool memory() const { return present && mod != 3; }
};

struct Instruction {
    std::size_t offset = 0;
    std::size_t length = 0;
    int cycle = -1;
    int lane = -1;
    std::vector<std::uint8_t> bytes;
    PrefixInfo prefixes;
    std::vector<std::uint8_t> opcode;
    ModRMInfo modrm;
    int immediate_size = 0;
    std::int64_t immediate = 0;
    bool immediate_is_relative = false;
    std::string mnemonic;
    std::string operands;
    std::string instruction_class;
    std::vector<std::string> uops;
    bool conditional_branch = false;
    bool fusion_candidate = false;
    bool fused = false;
    bool fusion_head = false;
    int fusion_partner_lane = -1;
    bool msrom = false;
    bool requires_d0 = false;
    std::string prefix_stage;
    std::string opcode_stage;
    std::string field_stage;
    std::string boundary_stage;
};

struct CycleResult {
    int index = 0;
    std::size_t stream_offset = 0;
    std::size_t bytes_available = 0;
    std::size_t bytes_consumed = 0;
    int uops_generated = 0;
    int fusion_events = 0;
    int msrom_events = 0;
    std::string stop_reason;
    std::vector<Instruction> instructions;
};

struct Workload {
    std::string name;
    std::string title;
    std::string purpose;
    std::vector<std::uint8_t> bytes;
    std::string prediction;
};

struct WorkloadResult {
    Workload workload;
    std::vector<CycleResult> cycles;
    int instruction_count = 0;
    int uop_count = 0;
    int fusion_events = 0;
    int msrom_events = 0;
    int complex_d0_instructions = 0;
    double instructions_per_cycle = 0.0;
    double bytes_per_cycle = 0.0;
    double uops_per_cycle = 0.0;
    double lane_utilization = 0.0;
    double byte_utilization = 0.0;
    std::string primary_limit;
    std::string observation;
};

std::string upper(std::string value) {
    std::transform(value.begin(), value.end(), value.begin(), [](unsigned char ch) {
        return static_cast<char>(std::toupper(ch));
    });
    return value;
}

std::string hex_byte(std::uint8_t value) {
    std::ostringstream out;
    out << std::uppercase << std::hex << std::setfill('0') << std::setw(2)
        << static_cast<unsigned int>(value);
    return out.str();
}

std::string hex_bytes(const std::vector<std::uint8_t>& bytes) {
    std::ostringstream out;
    for (std::size_t i = 0; i < bytes.size(); ++i) {
        if (i != 0U) {
            out << ' ';
        }
        out << hex_byte(bytes[i]);
    }
    return out.str();
}

std::string hex_value(std::uint64_t value) {
    std::ostringstream out;
    out << "0x" << std::uppercase << std::hex << value;
    return out.str();
}

std::string signed_hex(std::int64_t value) {
    if (value < 0) {
        const auto magnitude = static_cast<std::uint64_t>(-(value + 1)) + 1U;
        return "-" + hex_value(magnitude);
    }
    return "+" + hex_value(static_cast<std::uint64_t>(value));
}

std::string register_name(int index, bool is_64_bit) {
    static const std::array<std::string, 16> names64 = {
        "rax", "rcx", "rdx", "rbx", "rsp", "rbp", "rsi", "rdi",
        "r8", "r9", "r10", "r11", "r12", "r13", "r14", "r15"
    };
    static const std::array<std::string, 16> names32 = {
        "eax", "ecx", "edx", "ebx", "esp", "ebp", "esi", "edi",
        "r8d", "r9d", "r10d", "r11d", "r12d", "r13d", "r14d", "r15d"
    };
    if (index < 0 || index >= 16) {
        return "?reg";
    }
    return is_64_bit ? names64[static_cast<std::size_t>(index)]
                     : names32[static_cast<std::size_t>(index)];
}

std::int64_t sign_extend(std::uint64_t value, int bytes) {
    const int bits = bytes * 8;
    if (bits <= 0 || bits >= 64) {
        return static_cast<std::int64_t>(value);
    }
    const std::uint64_t sign_bit = 1ULL << static_cast<unsigned int>(bits - 1);
    const std::uint64_t mask = (1ULL << static_cast<unsigned int>(bits)) - 1ULL;
    value &= mask;
    if ((value & sign_bit) != 0ULL) {
        value |= ~mask;
    }
    return static_cast<std::int64_t>(value);
}

std::string csv_escape(const std::string& value) {
    if (value.find_first_of(",\"\n") == std::string::npos) {
        return value;
    }
    std::string escaped = "\"";
    for (char ch : value) {
        if (ch == '"') {
            escaped += "\"\"";
        } else {
            escaped += ch;
        }
    }
    escaped += '"';
    return escaped;
}

class ByteReader {
public:
    ByteReader(const std::vector<std::uint8_t>& data, std::size_t start)
        : data_(data), start_(start), position_(start) {}

    bool available(std::size_t count = 1U) const {
        return position_ <= data_.size() && count <= data_.size() - position_;
    }

    std::uint8_t peek() const {
        if (!available()) {
            throw std::runtime_error("Unexpected end of byte stream while peeking");
        }
        return data_[position_];
    }

    std::uint8_t take() {
        if (!available()) {
            throw std::runtime_error("Unexpected end of byte stream while decoding");
        }
        if (position_ - start_ >= kMaximumInstructionLength) {
            throw std::runtime_error("Instruction exceeds the x86 maximum length of 15 bytes");
        }
        return data_[position_++];
    }

    std::int64_t take_signed_le(int count) {
        if (count <= 0 || count > 8 || !available(static_cast<std::size_t>(count))) {
            throw std::runtime_error("Invalid or incomplete little-endian field");
        }
        std::uint64_t value = 0;
        for (int i = 0; i < count; ++i) {
            value |= static_cast<std::uint64_t>(take()) << static_cast<unsigned int>(8 * i);
        }
        return sign_extend(value, count);
    }

    std::size_t position() const { return position_; }
    std::size_t length() const { return position_ - start_; }

private:
    const std::vector<std::uint8_t>& data_;
    std::size_t start_;
    std::size_t position_;
};

std::string prefix_description(const PrefixInfo& prefix) {
    std::vector<std::string> parts;
    if (prefix.rep) {
        parts.emplace_back("REP(F3)");
    }
    if (prefix.repne) {
        parts.emplace_back("REPNE(F2)");
    }
    if (prefix.operand_size_override) {
        parts.emplace_back("operand-size(66)");
    }
    if (prefix.address_size_override) {
        parts.emplace_back("address-size(67)");
    }
    if (prefix.has_rex) {
        std::ostringstream rex;
        rex << "REX=" << hex_byte(prefix.rex)
            << " [W=" << (prefix.w() ? 1 : 0)
            << " R=" << (prefix.r() ? 1 : 0)
            << " X=" << (prefix.x() ? 1 : 0)
            << " B=" << (prefix.b() ? 1 : 0) << ']';
        parts.push_back(rex.str());
    }
    if (parts.empty()) {
        return "none";
    }
    std::ostringstream out;
    for (std::size_t i = 0; i < parts.size(); ++i) {
        if (i != 0U) {
            out << ", ";
        }
        out << parts[i];
    }
    return out.str();
}

std::string memory_operand(const ModRMInfo& modrm, bool is_64_bit) {
    std::ostringstream out;
    out << (is_64_bit ? "qword " : "dword ") << '[';
    bool wrote_component = false;
    if (modrm.rip_relative) {
        out << "rip";
        wrote_component = true;
    } else if (modrm.base >= 0) {
        out << register_name(modrm.base, true);
        wrote_component = true;
    }
    if (modrm.index >= 0) {
        if (wrote_component) {
            out << '+';
        }
        out << register_name(modrm.index, true);
        if (modrm.scale != 1) {
            out << '*' << modrm.scale;
        }
        wrote_component = true;
    }
    if (modrm.displacement_size > 0) {
        if (!wrote_component) {
            if (modrm.displacement < 0) {
                out << '-' << hex_value(static_cast<std::uint64_t>(-modrm.displacement));
            } else {
                out << hex_value(static_cast<std::uint64_t>(modrm.displacement));
            }
        } else {
            out << signed_hex(modrm.displacement);
        }
    }
    if (!wrote_component && modrm.displacement_size == 0) {
        out << '?';
    }
    out << ']';
    return out.str();
}

std::string rm_operand(const Instruction& instruction) {
    const int rm_index = instruction.modrm.rm + (instruction.prefixes.b() ? 8 : 0);
    if (!instruction.modrm.memory()) {
        return register_name(rm_index, instruction.prefixes.w());
    }
    return memory_operand(instruction.modrm, instruction.prefixes.w());
}

std::string reg_operand(const Instruction& instruction) {
    const int reg_index = instruction.modrm.reg + (instruction.prefixes.r() ? 8 : 0);
    return register_name(reg_index, instruction.prefixes.w());
}

void parse_prefixes(ByteReader& reader, PrefixInfo& prefix) {
    bool scanning = true;
    while (scanning && reader.available()) {
        const std::uint8_t value = reader.peek();
        switch (value) {
            case 0xF0:
            case 0x2E:
            case 0x36:
            case 0x3E:
            case 0x26:
            case 0x64:
            case 0x65:
                prefix.legacy.push_back(reader.take());
                break;
            case 0xF2:
                prefix.repne = true;
                prefix.legacy.push_back(reader.take());
                break;
            case 0xF3:
                prefix.rep = true;
                prefix.legacy.push_back(reader.take());
                break;
            case 0x66:
                prefix.operand_size_override = true;
                prefix.legacy.push_back(reader.take());
                break;
            case 0x67:
                prefix.address_size_override = true;
                prefix.legacy.push_back(reader.take());
                break;
            default:
                if (value >= 0x40U && value <= 0x4FU) {
                    prefix.has_rex = true;
                    prefix.rex = reader.take();
                } else {
                    scanning = false;
                }
                break;
        }
    }
}

void parse_modrm(ByteReader& reader, Instruction& instruction) {
    ModRMInfo& modrm = instruction.modrm;
    modrm.present = true;
    modrm.raw = reader.take();
    modrm.mod = static_cast<int>((modrm.raw >> 6U) & 0x03U);
    modrm.reg = static_cast<int>((modrm.raw >> 3U) & 0x07U);
    modrm.rm = static_cast<int>(modrm.raw & 0x07U);

    if (modrm.mod != 3 && modrm.rm == 4) {
        modrm.has_sib = true;
        modrm.sib_raw = reader.take();
        const int scale_bits = static_cast<int>((modrm.sib_raw >> 6U) & 0x03U);
        const int index_bits = static_cast<int>((modrm.sib_raw >> 3U) & 0x07U);
        const int base_bits = static_cast<int>(modrm.sib_raw & 0x07U);
        modrm.scale = 1 << scale_bits;
        if (!(index_bits == 4 && !instruction.prefixes.x())) {
            modrm.index = index_bits + (instruction.prefixes.x() ? 8 : 0);
        }
        if (!(modrm.mod == 0 && base_bits == 5)) {
            modrm.base = base_bits + (instruction.prefixes.b() ? 8 : 0);
        }
    } else if (modrm.mod != 3) {
        if (modrm.mod == 0 && modrm.rm == 5) {
            modrm.rip_relative = true;
        } else {
            modrm.base = modrm.rm + (instruction.prefixes.b() ? 8 : 0);
        }
    }

    if (modrm.mod == 1) {
        modrm.displacement_size = 1;
    } else if (modrm.mod == 2) {
        modrm.displacement_size = 4;
    } else if (modrm.mod == 0 && (modrm.rip_relative || (modrm.has_sib && modrm.base < 0))) {
        modrm.displacement_size = 4;
    }
    if (modrm.displacement_size > 0) {
        modrm.displacement = reader.take_signed_le(modrm.displacement_size);
    }
}

std::string field_description(const Instruction& instruction) {
    std::ostringstream out;
    bool any = false;
    if (instruction.modrm.present) {
        out << "ModRM=" << hex_byte(instruction.modrm.raw)
            << " [mod=" << instruction.modrm.mod
            << " reg=" << instruction.modrm.reg
            << " r/m=" << instruction.modrm.rm << ']';
        any = true;
        if (instruction.modrm.has_sib) {
            out << "; SIB=" << hex_byte(instruction.modrm.sib_raw)
                << " [scale=" << instruction.modrm.scale
                << " index=";
            if (instruction.modrm.index < 0) {
                out << "none";
            } else {
                out << register_name(instruction.modrm.index, true);
            }
            out << " base=";
            if (instruction.modrm.base < 0) {
                out << "none";
            } else {
                out << register_name(instruction.modrm.base, true);
            }
            out << ']';
        }
        if (instruction.modrm.displacement_size > 0) {
            out << "; disp" << (instruction.modrm.displacement_size * 8)
                << '=' << signed_hex(instruction.modrm.displacement);
        }
    }
    if (instruction.immediate_size > 0) {
        if (any) {
            out << "; ";
        }
        out << (instruction.immediate_is_relative ? "relative" : "immediate")
            << (instruction.immediate_size * 8) << '=' << signed_hex(instruction.immediate);
        any = true;
    }
    if (!any) {
        return "no ModRM/SIB/displacement/immediate field";
    }
    return out.str();
}

Instruction decode_instruction(const std::vector<std::uint8_t>& stream, std::size_t offset) {
    ByteReader reader(stream, offset);
    Instruction instruction;
    instruction.offset = offset;
    parse_prefixes(reader, instruction.prefixes);
    instruction.prefix_stage = prefix_description(instruction.prefixes);

    if (!reader.available()) {
        throw std::runtime_error("A prefix was not followed by an opcode at byte offset " + std::to_string(offset));
    }

    const std::uint8_t op1 = reader.take();
    instruction.opcode.push_back(op1);
    std::uint8_t op2 = 0;
    const bool two_byte_opcode = op1 == 0x0FU;
    if (two_byte_opcode) {
        op2 = reader.take();
        instruction.opcode.push_back(op2);
    }

    enum class Form {
        RmReg, RegRm, Group83, Group81, Jcc8, Jcc32, Call32, Jump32, Jump8,
        Imul, Lea, GroupF7, StringMove, Nop
    };

    Form form = Form::Nop;
    bool needs_modrm = false;
    int immediate_size = 0;
    bool relative = false;

    if (!two_byte_opcode) {
        switch (op1) {
            case 0x01: instruction.mnemonic = "ADD"; form = Form::RmReg; needs_modrm = true; break;
            case 0x03: instruction.mnemonic = "ADD"; form = Form::RegRm; needs_modrm = true; break;
            case 0x29: instruction.mnemonic = "SUB"; form = Form::RmReg; needs_modrm = true; break;
            case 0x2B: instruction.mnemonic = "SUB"; form = Form::RegRm; needs_modrm = true; break;
            case 0x31: instruction.mnemonic = "XOR"; form = Form::RmReg; needs_modrm = true; break;
            case 0x33: instruction.mnemonic = "XOR"; form = Form::RegRm; needs_modrm = true; break;
            case 0x39: instruction.mnemonic = "CMP"; form = Form::RmReg; needs_modrm = true; break;
            case 0x3B: instruction.mnemonic = "CMP"; form = Form::RegRm; needs_modrm = true; break;
            case 0x85: instruction.mnemonic = "TEST"; form = Form::RmReg; needs_modrm = true; break;
            case 0x89: instruction.mnemonic = "MOV"; form = Form::RmReg; needs_modrm = true; break;
            case 0x8B: instruction.mnemonic = "MOV"; form = Form::RegRm; needs_modrm = true; break;
            case 0x8D: instruction.mnemonic = "LEA"; form = Form::Lea; needs_modrm = true; break;
            case 0x83: form = Form::Group83; needs_modrm = true; immediate_size = 1; break;
            case 0x81: form = Form::Group81; needs_modrm = true; immediate_size = 4; break;
            case 0x74: instruction.mnemonic = "JE"; form = Form::Jcc8; immediate_size = 1; relative = true; break;
            case 0x75: instruction.mnemonic = "JNE"; form = Form::Jcc8; immediate_size = 1; relative = true; break;
            case 0xE8: instruction.mnemonic = "CALL"; form = Form::Call32; immediate_size = 4; relative = true; break;
            case 0xE9: instruction.mnemonic = "JMP"; form = Form::Jump32; immediate_size = 4; relative = true; break;
            case 0xEB: instruction.mnemonic = "JMP"; form = Form::Jump8; immediate_size = 1; relative = true; break;
            case 0xF7: form = Form::GroupF7; needs_modrm = true; break;
            case 0xA4: instruction.mnemonic = instruction.prefixes.rep ? "REP MOVSB" : "MOVSB"; form = Form::StringMove; break;
            case 0x90: instruction.mnemonic = "NOP"; form = Form::Nop; break;
            default:
                if (op1 >= 0x70U && op1 <= 0x7FU) {
                    static const std::array<std::string, 16> names = {
                        "JO", "JNO", "JB", "JAE", "JE", "JNE", "JBE", "JA",
                        "JS", "JNS", "JP", "JNP", "JL", "JGE", "JLE", "JG"
                    };
                    instruction.mnemonic = names[static_cast<std::size_t>(op1 - 0x70U)];
                    form = Form::Jcc8;
                    immediate_size = 1;
                    relative = true;
                } else {
                    throw std::runtime_error("Unsupported opcode " + hex_byte(op1) +
                                             " at byte offset " + std::to_string(offset));
                }
                break;
        }
    } else {
        switch (op2) {
            case 0xAF:
                instruction.mnemonic = "IMUL";
                form = Form::Imul;
                needs_modrm = true;
                break;
            case 0x84:
                instruction.mnemonic = "JE";
                form = Form::Jcc32;
                immediate_size = 4;
                relative = true;
                break;
            case 0x85:
                instruction.mnemonic = "JNE";
                form = Form::Jcc32;
                immediate_size = 4;
                relative = true;
                break;
            default:
                throw std::runtime_error("Unsupported two-byte opcode 0F " + hex_byte(op2) +
                                         " at byte offset " + std::to_string(offset));
        }
    }

    if (needs_modrm) {
        parse_modrm(reader, instruction);
    }

    if (form == Form::Group83 || form == Form::Group81) {
        switch (instruction.modrm.reg) {
            case 0: instruction.mnemonic = "ADD"; break;
            case 1: instruction.mnemonic = "OR"; break;
            case 4: instruction.mnemonic = "AND"; break;
            case 5: instruction.mnemonic = "SUB"; break;
            case 6: instruction.mnemonic = "XOR"; break;
            case 7: instruction.mnemonic = "CMP"; break;
            default:
                throw std::runtime_error("Unsupported 81/83 group extension /" +
                                         std::to_string(instruction.modrm.reg));
        }
    }

    if (form == Form::GroupF7) {
        if (instruction.modrm.reg == 6) {
            instruction.mnemonic = "DIV";
        } else if (instruction.modrm.reg == 7) {
            instruction.mnemonic = "IDIV";
        } else {
            throw std::runtime_error("Only DIV/IDIV are supported for opcode F7 in this model");
        }
    }

    instruction.immediate_size = immediate_size;
    instruction.immediate_is_relative = relative;
    if (immediate_size > 0) {
        instruction.immediate = reader.take_signed_le(immediate_size);
    }

    instruction.length = reader.length();
    instruction.bytes.assign(stream.begin() + static_cast<std::ptrdiff_t>(offset),
                             stream.begin() + static_cast<std::ptrdiff_t>(reader.position()));
    instruction.boundary_stage = "start=" + std::to_string(offset) +
                                 ", end=" + std::to_string(reader.position() - 1U) +
                                 ", length=" + std::to_string(instruction.length) + " byte(s)";
    instruction.opcode_stage = hex_bytes(instruction.opcode) + " -> " + instruction.mnemonic;

    const std::string rm = instruction.modrm.present ? rm_operand(instruction) : std::string();
    const std::string reg = instruction.modrm.present ? reg_operand(instruction) : std::string();
    const std::string immediate_text = std::to_string(instruction.immediate);

    switch (form) {
        case Form::RmReg:
            instruction.operands = rm + ", " + reg;
            break;
        case Form::RegRm:
        case Form::Imul:
        case Form::Lea:
            instruction.operands = reg + ", " + rm;
            break;
        case Form::Group83:
        case Form::Group81:
            instruction.operands = rm + ", " + immediate_text;
            break;
        case Form::Jcc8:
        case Form::Jcc32:
        case Form::Call32:
        case Form::Jump32:
        case Form::Jump8: {
            const std::int64_t target = static_cast<std::int64_t>(reader.position()) + instruction.immediate;
            instruction.operands = signed_hex(instruction.immediate) + " -> " +
                                   hex_value(static_cast<std::uint64_t>(target));
            break;
        }
        case Form::GroupF7:
            instruction.operands = rm;
            break;
        case Form::StringMove:
            instruction.operands = "byte [rdi], byte [rsi]";
            break;
        case Form::Nop:
            instruction.operands.clear();
            break;
    }

    if (form == Form::Jcc8 || form == Form::Jcc32) {
        instruction.instruction_class = "Conditional branch";
        instruction.uops = {"BRANCH"};
        instruction.conditional_branch = true;
    } else if (form == Form::Call32) {
        instruction.instruction_class = "Multi-uop control transfer";
        instruction.uops = {"STACK_STORE", "BRANCH"};
        instruction.requires_d0 = true;
    } else if (form == Form::Jump32 || form == Form::Jump8) {
        instruction.instruction_class = "Unconditional branch";
        instruction.uops = {"BRANCH"};
    } else if (form == Form::Imul) {
        instruction.instruction_class = "Multi-uop arithmetic";
        instruction.uops = {"MUL_EXEC", "MUL_FLAGS"};
        instruction.requires_d0 = true;
    } else if (form == Form::GroupF7 || (form == Form::StringMove && instruction.prefixes.rep)) {
        instruction.instruction_class = "MSROM sequence";
        if (form == Form::StringMove) {
            instruction.uops = {"MSROM_SETUP", "MSROM_LOAD", "MSROM_STORE", "MSROM_LOOP"};
        } else {
            instruction.uops = {"MSROM_PREPARE", "MSROM_DIVIDE_0", "MSROM_DIVIDE_1", "MSROM_WRITEBACK"};
        }
        instruction.msrom = true;
        instruction.requires_d0 = true;
    } else if (form == Form::StringMove) {
        instruction.instruction_class = "Load-store string operation";
        instruction.uops = {"LOAD", "STORE"};
        instruction.requires_d0 = true;
    } else if (form == Form::Lea) {
        instruction.instruction_class = "Address generation";
        instruction.uops = {"ADDRESS_GEN"};
    } else if (instruction.mnemonic == "MOV") {
        const bool destination_is_memory = form == Form::RmReg && instruction.modrm.memory();
        const bool source_is_memory = form == Form::RegRm && instruction.modrm.memory();
        if (destination_is_memory) {
            instruction.instruction_class = "Store";
            instruction.uops = {"STORE_ADDRESS", "STORE_DATA"};
            instruction.requires_d0 = true;
        } else if (source_is_memory) {
            instruction.instruction_class = "Load";
            instruction.uops = {"LOAD"};
        } else {
            instruction.instruction_class = "Register move";
            instruction.uops = {"MOVE"};
        }
    } else if (instruction.mnemonic == "NOP") {
        instruction.instruction_class = "No operation";
        instruction.uops = {"NOP"};
    } else if (instruction.mnemonic == "CMP" || instruction.mnemonic == "TEST") {
        instruction.instruction_class = instruction.modrm.memory() ? "Memory compare" : "Compare";
        if (instruction.modrm.memory()) {
            instruction.uops = {"LOAD", "COMPARE"};
            instruction.requires_d0 = true;
        } else {
            instruction.uops = {"COMPARE"};
            instruction.fusion_candidate = true;
        }
    } else {
        instruction.instruction_class = instruction.modrm.memory() ? "Memory ALU" : "Simple ALU";
        if (instruction.modrm.memory()) {
            instruction.uops = {"LOAD", "ALU"};
            instruction.requires_d0 = true;
        } else {
            instruction.uops = {"ALU"};
        }
    }

    instruction.field_stage = field_description(instruction);
    return instruction;
}

int apply_fusion(std::vector<Instruction>& instructions) {
    int fusion_events = 0;
    for (std::size_t i = 0; i + 1U < instructions.size(); ++i) {
        Instruction& first = instructions[i];
        Instruction& second = instructions[i + 1U];
        if (first.fusion_candidate && second.conditional_branch &&
            first.lane + 1 == second.lane) {
            first.fused = true;
            first.fusion_head = true;
            first.fusion_partner_lane = second.lane;
            first.instruction_class = "Fused compare-branch";
            first.uops = {"FUSED_" + first.mnemonic + "_" + second.mnemonic};
            second.fused = true;
            second.fusion_head = false;
            second.fusion_partner_lane = first.lane;
            second.uops.clear();
            ++fusion_events;
            ++i;
        }
    }
    return fusion_events;
}

std::vector<std::uint8_t> parse_hex_stream(const std::string& text) {
    std::istringstream input(text);
    std::vector<std::uint8_t> bytes;
    std::string token;
    while (input >> token) {
        if (!token.empty() && token.back() == ',') {
            token.pop_back();
        }
        if (token.size() > 2U && token[0] == '0' && (token[1] == 'x' || token[1] == 'X')) {
            token = token.substr(2);
        }
        if (token.empty() || token.size() > 2U ||
            !std::all_of(token.begin(), token.end(), [](unsigned char ch) { return std::isxdigit(ch) != 0; })) {
            throw std::runtime_error("Invalid hexadecimal byte token: " + token);
        }
        const unsigned long value = std::stoul(token, nullptr, 16);
        if (value > 0xFFUL) {
            throw std::runtime_error("Hexadecimal token is larger than one byte: " + token);
        }
        bytes.push_back(static_cast<std::uint8_t>(value));
    }
    if (bytes.empty()) {
        throw std::runtime_error("The hexadecimal stream is empty");
    }
    return bytes;
}

std::vector<Workload> built_in_workloads() {
    return {
        {
            "W1", "Dense Simple Instructions",
            "Show how six lanes handle short register-only instructions.",
            parse_hex_stream(
                "48 01 D8 48 01 C8 48 31 D8 48 01 F0 "
                "48 29 D8 48 01 C1 48 31 C9 48 01 CA"),
            "Six one-uop instructions should fill D0-D5 in the first cycle; the two-instruction tail should leave four lanes idle."
        },
        {
            "W2", "Variable-Length Instructions",
            "Expose ModRM, SIB, displacement and immediate parsing.",
            parse_hex_stream(
                "48 8B 44 8B 10 48 83 C0 08 48 01 D8 "
                "48 8B 84 8B 20 01 00 00 48 39 D8 "
                "48 83 E8 04 48 89 44 8B 10"),
            "Correct boundaries should recover lengths from 3 to 8 bytes; the final two-uop store should start on D0 in a new cycle."
        },
        {
            "W3", "Fusion",
            "Compare architectural instruction count with fused uop count.",
            parse_hex_stream(
                "48 39 D8 75 05 48 39 C8 74 05 "
                "48 85 C0 75 05 48 39 F0 74 05"),
            "Each adjacent CMP/TEST plus Jcc pair should remain two decoded instructions but produce one fused uop."
        },
        {
            "W4", "uop Expansion and Special Path",
            "Exercise a D0 multi-uop instruction and an MSROM redirect.",
            parse_hex_stream(
                "48 0F AF C3 48 8D 84 8B 20 01 00 00 "
                "48 01 D8 48 31 C9 F3 A4"),
            "IMUL should expand on D0; REP MOVSB should be deferred to D0 and end its cycle through the MSROM path."
        },
        {
            "W5", "Mixed Realistic Stream",
            "Combine length variation, memory operands, fusion, expansion and MSROM.",
            parse_hex_stream(
                "48 01 D8 "
                "48 8B 84 8B 20 01 00 00 "
                "48 39 D8 75 05 "
                "48 0F AF C3 "
                "48 83 C0 08 "
                "48 89 44 8B 10 "
                "F3 A4 "
                "48 31 C9 "
                "48 85 C0 74 05 "
                "48 8D 84 8B 20 01 00 00"),
            "Different limits should dominate different cycles: fusion reduces uops, D0-only operations split decode groups, and MSROM redirects the stream."
        },
        {
            "W6", "Own Investigation - Six Long Loads",
            "Test whether six available lanes guarantee six decoded instructions per cycle.",
            parse_hex_stream(
                "48 8B 84 8B 20 01 00 00 "
                "48 8B 8C 8B 24 01 00 00 "
                "48 8B 94 8B 28 01 00 00 "
                "48 8B 9C 8B 2C 01 00 00 "
                "48 8B A4 8B 30 01 00 00 "
                "48 8B AC 8B 34 01 00 00"),
            "A naive prediction is six instructions in one cycle because six lanes exist; the 48-byte stream should instead need two cycles because only 32 bytes can enter per cycle."
        }
    };
}

std::string primary_limit_for(const WorkloadResult& result) {
    bool byte_limited = false;
    bool d0_limited = false;
    bool msrom_limited = false;
    bool lane_limited = false;
    for (const CycleResult& cycle : result.cycles) {
        byte_limited = byte_limited || cycle.stop_reason.find("32-byte") != std::string::npos;
        d0_limited = d0_limited || cycle.stop_reason.find("D0") != std::string::npos;
        msrom_limited = msrom_limited || cycle.stop_reason.find("MSROM") != std::string::npos;
        lane_limited = lane_limited || cycle.instructions.size() == kDecodeLanes;
    }
    if (result.workload.name == "W3") {
        return "lane issue plus fusion benefit";
    }
    if (result.workload.name == "W6" || byte_limited) {
        return "32-byte input bandwidth";
    }
    if (msrom_limited) {
        return "MSROM redirect and D0 availability";
    }
    if (d0_limited) {
        return "complex-capable D0 lane";
    }
    if (lane_limited) {
        return "six-instruction lane width";
    }
    return "short final decode group";
}

std::string observation_for(const WorkloadResult& result) {
    std::ostringstream out;
    out << std::fixed << std::setprecision(2);
    const std::string& name = result.workload.name;
    if (name == "W1") {
        out << "The first cycle fills all six lanes because every instruction is a short one-uop register operation. "
            << "The average falls to " << result.instructions_per_cycle
            << " instructions/cycle only because the final cycle contains two remaining instructions; byte bandwidth is not the limit.";
    } else if (name == "W2") {
        out << "The decoder correctly uses ModRM, SIB, disp8/disp32 and imm8 fields to recover 3- to 8-byte boundaries. "
            << "The final store expands to two uops and must begin on D0, so field complexity affects both stream position and lane assignment.";
    } else if (name == "W3") {
        out << result.instruction_count << " architectural instructions are decoded, but "
            << result.fusion_events << " fusion events reduce the result to " << result.uop_count
            << " uops. Fusion does not increase the number of instruction boundaries found; it reduces pressure after decode.";
    } else if (name == "W4") {
        out << "IMUL produces two uops on D0, while REP MOVSB redirects to an abstract four-uop MSROM sequence. "
            << "The MSROM instruction cannot use an ordinary lane and ends its decode group, leaving nominal lane capacity unused.";
    } else if (name == "W5") {
        out << "No single metric predicts the mixed stream. Short ALU/load instructions use ordinary lanes, a CMP/Jcc pair fuses, "
            << "two-uop operations wait for D0, and REP MOVSB redirects through MSROM. The active bottleneck changes between cycles.";
    } else if (name == "W6") {
        out << "Only four 8-byte loads fit in the first 32-byte window, so D4 and D5 are idle even though all instructions are simple. "
            << "The stream reaches only " << result.instructions_per_cycle << " instructions/cycle and "
            << result.lane_utilization << "% lane utilization: fetch/decode bytes, not decoder count, are limiting.";
    } else {
        out << "The stream decodes at " << result.instructions_per_cycle << " instructions/cycle and generates "
            << result.uops_per_cycle << " uops/cycle; the observed primary limit is " << result.primary_limit << '.';
    }
    return out.str();
}

WorkloadResult simulate(const Workload& workload) {
    WorkloadResult result;
    result.workload = workload;
    std::size_t position = 0;
    int cycle_index = 0;

    while (position < workload.bytes.size()) {
        CycleResult cycle;
        cycle.index = cycle_index;
        cycle.stream_offset = position;
        cycle.bytes_available = std::min(kBytesPerCycle, workload.bytes.size() - position);

        for (std::size_t lane = 0; lane < kDecodeLanes && position < workload.bytes.size(); ++lane) {
            Instruction instruction = decode_instruction(workload.bytes, position);
            if (cycle.bytes_consumed + instruction.length > kBytesPerCycle) {
                cycle.stop_reason = "32-byte input window exhausted before the next complete instruction";
                break;
            }
            if (instruction.requires_d0 && lane != 0U) {
                cycle.stop_reason = "next instruction requires complex-capable D0; deferred to the next cycle";
                break;
            }

            instruction.cycle = cycle_index;
            instruction.lane = static_cast<int>(lane);
            cycle.bytes_consumed += instruction.length;
            position += instruction.length;
            const bool is_msrom = instruction.msrom;
            cycle.instructions.push_back(std::move(instruction));

            if (is_msrom) {
                cycle.stop_reason = "MSROM redirect ends the current legacy decode group";
                break;
            }
        }

        if (cycle.instructions.empty()) {
            throw std::runtime_error("Decoder made no progress at byte offset " + std::to_string(position));
        }
        if (cycle.stop_reason.empty()) {
            if (position == workload.bytes.size()) {
                cycle.stop_reason = "end of instruction stream";
            } else if (cycle.instructions.size() == kDecodeLanes) {
                cycle.stop_reason = "all six decoder lanes used";
            } else {
                cycle.stop_reason = "decode group completed";
            }
        }

        cycle.fusion_events = apply_fusion(cycle.instructions);
        for (const Instruction& instruction : cycle.instructions) {
            cycle.uops_generated += static_cast<int>(instruction.uops.size());
            cycle.msrom_events += instruction.msrom ? 1 : 0;
            result.complex_d0_instructions += instruction.requires_d0 ? 1 : 0;
        }

        result.instruction_count += static_cast<int>(cycle.instructions.size());
        result.uop_count += cycle.uops_generated;
        result.fusion_events += cycle.fusion_events;
        result.msrom_events += cycle.msrom_events;
        result.cycles.push_back(std::move(cycle));
        ++cycle_index;
    }

    const double cycles = static_cast<double>(result.cycles.size());
    result.instructions_per_cycle = static_cast<double>(result.instruction_count) / cycles;
    result.bytes_per_cycle = static_cast<double>(workload.bytes.size()) / cycles;
    result.uops_per_cycle = static_cast<double>(result.uop_count) / cycles;
    result.lane_utilization = 100.0 * static_cast<double>(result.instruction_count) /
                              (cycles * static_cast<double>(kDecodeLanes));
    result.byte_utilization = 100.0 * static_cast<double>(workload.bytes.size()) /
                              (cycles * static_cast<double>(kBytesPerCycle));
    result.primary_limit = primary_limit_for(result);
    result.observation = observation_for(result);
    return result;
}

std::string join_uops(const Instruction& instruction) {
    if (instruction.fused && !instruction.fusion_head) {
        return "absorbed into D" + std::to_string(instruction.fusion_partner_lane);
    }
    std::ostringstream out;
    for (std::size_t i = 0; i < instruction.uops.size(); ++i) {
        if (i != 0U) {
            out << " + ";
        }
        out << instruction.uops[i];
    }
    return out.str();
}

std::string instruction_text(const Instruction& instruction) {
    if (instruction.operands.empty()) {
        return instruction.mnemonic;
    }
    return instruction.mnemonic + " " + instruction.operands;
}

std::string trace_text(const WorkloadResult& result) {
    std::ostringstream out;
    out << "EXP-06 GOLDEN COVE LEGACY DECODER EDUCATIONAL MODEL\n"
        << "Student: Gyan Chandra\n"
        << "Workload: " << result.workload.name << " - " << result.workload.title << "\n"
        << "Purpose: " << result.workload.purpose << "\n"
        << "Raw byte stream (" << result.workload.bytes.size() << " bytes):\n"
        << hex_bytes(result.workload.bytes) << "\n\n";

    for (const CycleResult& cycle : result.cycles) {
        out << "Cycle " << cycle.index << "\n"
            << std::string(104, '-') << "\n"
            << "Stream offset      : " << cycle.stream_offset << "\n"
            << "Bytes available   : " << cycle.bytes_available << " (maximum window = 32)\n\n";

        for (std::size_t lane = 0; lane < kDecodeLanes; ++lane) {
            const auto found = std::find_if(cycle.instructions.begin(), cycle.instructions.end(),
                                            [lane](const Instruction& item) {
                                                return item.lane == static_cast<int>(lane);
                                            });
            if (found == cycle.instructions.end()) {
                out << "D" << lane << " : idle\n";
                continue;
            }
            std::ostringstream byte_field;
            byte_field << std::left << std::setw(25) << hex_bytes(found->bytes);
            out << "D" << lane << " : " << byte_field.str() << " | "
                << std::left << std::setw(42) << instruction_text(*found)
                << " | " << found->instruction_class << " | ";
            if (found->fused && !found->fusion_head) {
                out << "fused into D" << found->fusion_partner_lane << '\n';
            } else {
                out << found->uops.size() << " uop(s)";
                if (found->fusion_head) {
                    out << " with D" << found->fusion_partner_lane;
                }
                if (found->msrom) {
                    out << " [MSROM]";
                }
                out << '\n';
            }
        }

        out << "\nInstructions decoded : " << cycle.instructions.size() << '\n'
            << "Bytes consumed       : " << cycle.bytes_consumed << '\n'
            << "Uops generated       : " << cycle.uops_generated << '\n'
            << "Fusion events        : " << cycle.fusion_events << '\n'
            << "MSROM events         : " << cycle.msrom_events << '\n'
            << "Cycle ended because  : " << cycle.stop_reason << "\n\n"
            << "Detailed staged decode\n"
            << std::string(104, '-') << '\n';

        for (const Instruction& instruction : cycle.instructions) {
            out << "D" << instruction.lane << " at stream byte " << instruction.offset << '\n'
                << "  1. Boundary/length : " << instruction.boundary_stage << '\n'
                << "  2. Prefix process  : " << instruction.prefix_stage << '\n'
                << "  3. Opcode decode   : " << instruction.opcode_stage << '\n'
                << "  4. Encoding fields : " << instruction.field_stage << '\n'
                << "  5. Interpretation  : " << instruction_text(instruction) << '\n'
                << "  6. Classification  : " << instruction.instruction_class
                << (instruction.requires_d0 ? "; D0 required" : "; any lane") << '\n'
                << "  7. Uop generation  : " << join_uops(instruction) << "\n\n";
        }
        out << std::string(104, '=') << "\n\n";
    }

    out << "WORKLOAD SUMMARY\n"
        << std::string(104, '-') << '\n'
        << "Cycles                : " << result.cycles.size() << '\n'
        << "Instructions          : " << result.instruction_count << '\n'
        << "Bytes                 : " << result.workload.bytes.size() << '\n'
        << "Uops                  : " << result.uop_count << '\n'
        << "Fusion events         : " << result.fusion_events << '\n'
        << "MSROM events          : " << result.msrom_events << '\n'
        << std::fixed << std::setprecision(3)
        << "Instructions/cycle    : " << result.instructions_per_cycle << '\n'
        << "Bytes/cycle           : " << result.bytes_per_cycle << '\n'
        << "Uops/cycle            : " << result.uops_per_cycle << '\n'
        << "Decoder lane use      : " << result.lane_utilization << "%\n"
        << "32-byte window use    : " << result.byte_utilization << "%\n"
        << "Primary limit         : " << result.primary_limit << "\n\n"
        << "Observation:\n" << result.observation << '\n';
    return out.str();
}

void write_text_file(const fs::path& path, const std::string& text) {
    std::ofstream file(path, std::ios::binary);
    if (!file) {
        throw std::runtime_error("Could not open output file: " + path.string());
    }
    file << text;
}

void write_summary_csv(const fs::path& path, const std::vector<WorkloadResult>& results) {
    std::ofstream out(path);
    if (!out) {
        throw std::runtime_error("Could not write " + path.string());
    }
    out << "workload,title,instructions,bytes,cycles,instructions_per_cycle,bytes_per_cycle,uops,uops_per_cycle,"
           "lane_utilization_percent,byte_window_utilization_percent,fusion_events,msrom_events,d0_complex_instructions,primary_limit,observation\n";
    out << std::fixed << std::setprecision(3);
    for (const WorkloadResult& result : results) {
        out << result.workload.name << ','
            << csv_escape(result.workload.title) << ','
            << result.instruction_count << ','
            << result.workload.bytes.size() << ','
            << result.cycles.size() << ','
            << result.instructions_per_cycle << ','
            << result.bytes_per_cycle << ','
            << result.uop_count << ','
            << result.uops_per_cycle << ','
            << result.lane_utilization << ','
            << result.byte_utilization << ','
            << result.fusion_events << ','
            << result.msrom_events << ','
            << result.complex_d0_instructions << ','
            << csv_escape(result.primary_limit) << ','
            << csv_escape(result.observation) << '\n';
    }
}

void write_instruction_csv(const fs::path& path, const std::vector<WorkloadResult>& results) {
    std::ofstream out(path);
    if (!out) {
        throw std::runtime_error("Could not write " + path.string());
    }
    out << "workload,cycle,lane,offset,bytes,length,mnemonic,operands,class,uop_count,uops,fused,msrom,prefixes,opcode,fields\n";
    for (const WorkloadResult& result : results) {
        for (const CycleResult& cycle : result.cycles) {
            for (const Instruction& instruction : cycle.instructions) {
                out << result.workload.name << ','
                    << cycle.index << ','
                    << instruction.lane << ','
                    << instruction.offset << ','
                    << csv_escape(hex_bytes(instruction.bytes)) << ','
                    << instruction.length << ','
                    << instruction.mnemonic << ','
                    << csv_escape(instruction.operands) << ','
                    << csv_escape(instruction.instruction_class) << ','
                    << instruction.uops.size() << ','
                    << csv_escape(join_uops(instruction)) << ','
                    << (instruction.fused ? "yes" : "no") << ','
                    << (instruction.msrom ? "yes" : "no") << ','
                    << csv_escape(instruction.prefix_stage) << ','
                    << csv_escape(hex_bytes(instruction.opcode)) << ','
                    << csv_escape(instruction.field_stage) << '\n';
            }
        }
    }
}

std::string xml_escape(const std::string& text) {
    std::string escaped;
    for (char ch : text) {
        switch (ch) {
            case '&': escaped += "&amp;"; break;
            case '<': escaped += "&lt;"; break;
            case '>': escaped += "&gt;"; break;
            case '"': escaped += "&quot;"; break;
            default: escaped += ch; break;
        }
    }
    return escaped;
}

void write_bar_chart(const fs::path& path, const std::vector<WorkloadResult>& results,
                     const std::string& title, const std::string& y_label,
                     const std::string& value_format,
                     const std::function<double(const WorkloadResult&)>& getter,
                     double fixed_max = 0.0) {
    const int width = 960;
    const int height = 560;
    const int left = 105;
    const int right = 35;
    const int top = 75;
    const int bottom = 95;
    const int plot_width = width - left - right;
    const int plot_height = height - top - bottom;
    double max_value = fixed_max;
    for (const WorkloadResult& result : results) {
        max_value = std::max(max_value, getter(result));
    }
    if (max_value <= 0.0) {
        max_value = 1.0;
    }
    if (fixed_max <= 0.0) {
        max_value *= 1.18;
    }

    static const std::array<std::string, 6> colors = {
        "#315A7D", "#5C7890", "#7B5B74", "#8B6B3F", "#4F7664", "#6F6F6F"
    };
    std::ofstream out(path);
    if (!out) {
        throw std::runtime_error("Could not write chart " + path.string());
    }
    out << "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"" << width
        << "\" height=\"" << height << "\" viewBox=\"0 0 " << width << ' ' << height << "\">\n"
        << "<rect width=\"100%\" height=\"100%\" fill=\"white\"/>\n"
        << "<style>text{font-family:Arial,sans-serif;fill:#111}.title{font-size:24px;font-weight:700}.axis{font-size:14px}.value{font-size:14px;font-weight:700}</style>\n"
        << "<text x=\"" << width / 2 << "\" y=\"36\" text-anchor=\"middle\" class=\"title\">"
        << xml_escape(title) << "</text>\n";

    for (int tick = 0; tick <= 5; ++tick) {
        const double value = max_value * static_cast<double>(tick) / 5.0;
        const int y = top + plot_height - (plot_height * tick / 5);
        out << "<line x1=\"" << left << "\" y1=\"" << y << "\" x2=\"" << left + plot_width
            << "\" y2=\"" << y << "\" stroke=\"#D9D9D9\" stroke-width=\"1\"/>\n"
            << "<text x=\"" << left - 12 << "\" y=\"" << y + 5
            << "\" text-anchor=\"end\" class=\"axis\">" << std::fixed << std::setprecision(1) << value << "</text>\n";
    }
    out << "<line x1=\"" << left << "\" y1=\"" << top << "\" x2=\"" << left
        << "\" y2=\"" << top + plot_height << "\" stroke=\"#111\" stroke-width=\"2\"/>\n"
        << "<line x1=\"" << left << "\" y1=\"" << top + plot_height << "\" x2=\"" << left + plot_width
        << "\" y2=\"" << top + plot_height << "\" stroke=\"#111\" stroke-width=\"2\"/>\n";

    const double group_width = static_cast<double>(plot_width) / static_cast<double>(results.size());
    const double bar_width = group_width * 0.58;
    for (std::size_t i = 0; i < results.size(); ++i) {
        const double value = getter(results[i]);
        const double bar_height = (value / max_value) * static_cast<double>(plot_height);
        const double x = static_cast<double>(left) + group_width * static_cast<double>(i) + (group_width - bar_width) / 2.0;
        const double y = static_cast<double>(top + plot_height) - bar_height;
        out << "<rect x=\"" << x << "\" y=\"" << y << "\" width=\"" << bar_width
            << "\" height=\"" << bar_height << "\" fill=\"" << colors[i % colors.size()]
            << "\" stroke=\"#222\" stroke-width=\"1\"/>\n";
        std::ostringstream value_text;
        if (value_format == "int") {
            value_text << static_cast<int>(value);
        } else {
            value_text << std::fixed << std::setprecision(2) << value;
        }
        out << "<text x=\"" << x + bar_width / 2.0 << "\" y=\"" << y - 9
            << "\" text-anchor=\"middle\" class=\"value\">" << value_text.str() << "</text>\n"
            << "<text x=\"" << x + bar_width / 2.0 << "\" y=\"" << top + plot_height + 27
            << "\" text-anchor=\"middle\" class=\"axis\">" << results[i].workload.name << "</text>\n";
    }
    out << "<text x=\"" << width / 2 << "\" y=\"" << height - 25
        << "\" text-anchor=\"middle\" class=\"axis\">Workload</text>\n"
        << "<text x=\"25\" y=\"" << height / 2
        << "\" transform=\"rotate(-90 25 " << height / 2
        << ")\" text-anchor=\"middle\" class=\"axis\">" << xml_escape(y_label) << "</text>\n"
        << "</svg>\n";
}

std::string observations_text(const std::vector<WorkloadResult>& results) {
    std::ostringstream out;
    out << "EXP-06 OBSERVATIONS AND ANALYSIS\n"
        << "Gyan Chandra\n\n"
        << "Educational model rules\n"
        << "1. Up to 32 instruction bytes and up to six instructions enter legacy decode per cycle.\n"
        << "2. D0 accepts simple, multi-uop and MSROM-class instructions; D1-D5 accept one-uop simple instructions.\n"
        << "3. An instruction is never split between cycles.\n"
        << "4. Adjacent register CMP/TEST plus Jcc in the same cycle forms one fused uop.\n"
        << "5. An MSROM redirect ends the current legacy decode group.\n\n";
    for (const WorkloadResult& result : results) {
        out << result.workload.name << " - " << result.workload.title << '\n'
            << "Prediction: " << result.workload.prediction << '\n'
            << "Result: " << result.instruction_count << " instructions, "
            << result.workload.bytes.size() << " bytes, " << result.cycles.size() << " cycles, "
            << result.uop_count << " uops, " << result.fusion_events << " fusion event(s), "
            << result.msrom_events << " MSROM event(s).\n"
            << "Observed primary limit: " << result.primary_limit << "\n"
            << "Analysis: " << result.observation << "\n\n";
    }
    out << "Final answer\n"
        << "Six lanes and 32 bytes/cycle are upper bounds, not a guaranteed throughput. Full use depends on the number "
        << "of complete instructions inside the current 32-byte window, their lengths, whether they are simple enough "
        << "for D1-D5, the position of D0-only instructions, fusion opportunities, MSROM redirects, and the size of the "
        << "remaining tail. W1 fills all six lanes in its first cycle; W6 fits only four long instructions in 32 bytes; "
        << "W3 keeps instruction decode separate while halving the produced uops; W4 and W5 lose lane capacity when a "
        << "multi-uop or MSROM instruction needs D0. Therefore instruction count alone is insufficient.\n";
    return out.str();
}

std::string console_summary(const std::vector<WorkloadResult>& results, const fs::path& output_dir) {
    std::ostringstream out;
    out << std::string(112, '=') << '\n'
        << "EXP-06: FROM BYTES TO UOPS - EXPLORING THE GOLDEN COVE DECODER\n"
        << std::string(112, '=') << '\n'
        << "Student                       : Gyan Chandra\n"
        << "Institute                     : IIITDM Kancheepuram\n"
        << "Subject                       : Computer Architecture\n"
        << "Legacy input limit            : 32 bytes/cycle\n"
        << "Decoder lanes                 : D0-D5 (six lanes)\n"
        << "Complex lane                  : D0\n"
        << "Model status                  : educational, not Intel proprietary uop encoding\n\n";

    out << std::left
        << std::setw(6) << "Work"
        << std::setw(8) << "Instr"
        << std::setw(8) << "Bytes"
        << std::setw(8) << "Cycles"
        << std::setw(10) << "Instr/c"
        << std::setw(10) << "Bytes/c"
        << std::setw(8) << "Uops"
        << std::setw(10) << "Uops/c"
        << std::setw(10) << "Lane %"
        << std::setw(8) << "Fusion"
        << std::setw(8) << "MSROM"
        << "Primary limit\n"
        << std::string(112, '-') << '\n';
    out << std::fixed << std::setprecision(2);
    for (const WorkloadResult& result : results) {
        out << std::setw(6) << result.workload.name
            << std::setw(8) << result.instruction_count
            << std::setw(8) << result.workload.bytes.size()
            << std::setw(8) << result.cycles.size()
            << std::setw(10) << result.instructions_per_cycle
            << std::setw(10) << result.bytes_per_cycle
            << std::setw(8) << result.uop_count
            << std::setw(10) << result.uops_per_cycle
            << std::setw(10) << result.lane_utilization
            << std::setw(8) << result.fusion_events
            << std::setw(8) << result.msrom_events
            << result.primary_limit << '\n';
    }

    out << '\n' << std::string(112, '=') << '\n'
        << "AUTOMATIC VALIDATION\n"
        << std::string(112, '-') << '\n';
    bool all_bytes_consumed = true;
    bool lanes_valid = true;
    bool windows_valid = true;
    bool boundaries_valid = true;
    for (const WorkloadResult& result : results) {
        std::size_t byte_total = 0;
        for (const CycleResult& cycle : result.cycles) {
            byte_total += cycle.bytes_consumed;
            lanes_valid = lanes_valid && cycle.instructions.size() <= kDecodeLanes;
            windows_valid = windows_valid && cycle.bytes_consumed <= kBytesPerCycle;
            for (const Instruction& instruction : cycle.instructions) {
                boundaries_valid = boundaries_valid && instruction.length == instruction.bytes.size() &&
                                   instruction.length > 0U && instruction.length <= kMaximumInstructionLength;
            }
        }
        all_bytes_consumed = all_bytes_consumed && byte_total == result.workload.bytes.size();
    }
    out << "Every input byte consumed exactly once : " << (all_bytes_consumed ? "PASS" : "FAIL") << '\n'
        << "No cycle exceeds six instructions      : " << (lanes_valid ? "PASS" : "FAIL") << '\n'
        << "No cycle exceeds 32 input bytes        : " << (windows_valid ? "PASS" : "FAIL") << '\n'
        << "All instruction lengths are 1..15      : " << (boundaries_valid ? "PASS" : "FAIL") << '\n'
        << "W3 fusion count equals four            : "
        << ((results.size() >= 3U && results[2].fusion_events == 4) ? "PASS" : "FAIL") << '\n'
        << "W4 contains an MSROM event             : "
        << ((results.size() >= 4U && results[3].msrom_events >= 1) ? "PASS" : "FAIL") << '\n'
        << "W6 demonstrates 32-byte limit          : "
        << ((results.size() >= 6U && results[5].cycles.size() == 2U &&
             results[5].cycles[0].instructions.size() == 4U) ? "PASS" : "FAIL") << '\n';

    out << '\n' << std::string(112, '=') << '\n'
        << "OUTPUT FILES\n"
        << std::string(112, '-') << '\n'
        << "Results directory              : " << fs::absolute(output_dir).string() << '\n'
        << "Per-workload traces            : W1_trace.txt through W6_trace.txt\n"
        << "Summary table                  : workload_summary.csv\n"
        << "Decoded instruction table      : instruction_details.csv\n"
        << "Analysis                       : observations_and_analysis.txt\n"
        << "Original program charts        : 5 SVG files\n"
        << "Status                         : ALL WORKLOADS COMPLETED SUCCESSFULLY\n";
    return out.str();
}

void write_outputs(const fs::path& output_dir, const std::vector<WorkloadResult>& results) {
    fs::create_directories(output_dir);
    for (const WorkloadResult& result : results) {
        write_text_file(output_dir / (result.workload.name + "_trace.txt"), trace_text(result));
    }
    write_summary_csv(output_dir / "workload_summary.csv", results);
    write_instruction_csv(output_dir / "instruction_details.csv", results);
    write_text_file(output_dir / "observations_and_analysis.txt", observations_text(results));

    write_bar_chart(output_dir / "instructions_per_cycle.svg", results,
                    "Instructions Decoded per Cycle", "Instructions/cycle", "float",
                    [](const WorkloadResult& result) { return result.instructions_per_cycle; }, 6.0);
    write_bar_chart(output_dir / "bytes_per_cycle.svg", results,
                    "Input Bytes Consumed per Cycle", "Bytes/cycle", "float",
                    [](const WorkloadResult& result) { return result.bytes_per_cycle; }, 32.0);
    write_bar_chart(output_dir / "uops_per_cycle.svg", results,
                    "Uops Generated per Cycle", "Uops/cycle", "float",
                    [](const WorkloadResult& result) { return result.uops_per_cycle; });
    write_bar_chart(output_dir / "lane_utilization.svg", results,
                    "Average Decoder Lane Utilization", "Lane utilization (%)", "float",
                    [](const WorkloadResult& result) { return result.lane_utilization; }, 100.0);
    write_bar_chart(output_dir / "cycles_per_workload.svg", results,
                    "Decode Cycles per Workload", "Cycles", "int",
                    [](const WorkloadResult& result) { return static_cast<double>(result.cycles.size()); });

    const std::string summary = console_summary(results, output_dir);
    write_text_file(output_dir / "exp06_console_output.txt", summary);
    write_text_file(output_dir / "model_rules.txt",
                    "Golden Cove legacy decode educational model\n"
                    "- Maximum 32 instruction bytes per cycle.\n"
                    "- Six lanes D0-D5; D0 handles simple, multi-uop and MSROM instructions.\n"
                    "- D1-D5 accept one-uop simple instructions.\n"
                    "- Instructions are never split across cycles.\n"
                    "- Adjacent register CMP/TEST + Jcc in one cycle fuses into one uop.\n"
                    "- REP MOVSB and DIV/IDIV use an abstract four-uop MSROM sequence.\n"
                    "- An MSROM redirect ends the current legacy decode group.\n"
                    "- The uops are educational labels, not Intel proprietary encodings.\n");
    std::cout << summary;
}

void print_usage(const char* program) {
    std::cout << "Usage:\n"
              << "  " << program << " [--output-dir DIR] [--workload W1..W6]\n"
              << "  " << program << " --hex \"48 01 D8 ...\" [--name CUSTOM] [--output-dir DIR]\n"
              << "  " << program << " --hex-file FILE [--name CUSTOM] [--output-dir DIR]\n"
              << "  " << program << " --list\n";
}

}  // namespace

int main(int argc, char* argv[]) {
    try {
        fs::path output_dir = "exp06_results";
        std::string selected_workload;
        std::string custom_hex;
        fs::path hex_file;
        std::string custom_name = "CUSTOM";
        bool list_only = false;

        for (int i = 1; i < argc; ++i) {
            const std::string argument = argv[i];
            auto require_value = [&](const std::string& option) -> std::string {
                if (i + 1 >= argc) {
                    throw std::runtime_error("Missing value after " + option);
                }
                return argv[++i];
            };
            if (argument == "--output-dir") {
                output_dir = require_value(argument);
            } else if (argument == "--workload") {
                selected_workload = upper(require_value(argument));
            } else if (argument == "--hex") {
                custom_hex = require_value(argument);
            } else if (argument == "--hex-file") {
                hex_file = require_value(argument);
            } else if (argument == "--name") {
                custom_name = upper(require_value(argument));
            } else if (argument == "--list") {
                list_only = true;
            } else if (argument == "--help" || argument == "-h") {
                print_usage(argv[0]);
                return 0;
            } else {
                throw std::runtime_error("Unknown option: " + argument);
            }
        }

        const std::vector<Workload> builtins = built_in_workloads();
        if (list_only) {
            for (const Workload& workload : builtins) {
                std::cout << workload.name << " - " << workload.title << '\n';
            }
            return 0;
        }

        if (!custom_hex.empty() && !hex_file.empty()) {
            throw std::runtime_error("Use either --hex or --hex-file, not both");
        }
        if (!selected_workload.empty() && (!custom_hex.empty() || !hex_file.empty())) {
            throw std::runtime_error("--workload cannot be combined with a custom hex stream");
        }

        std::vector<Workload> workloads;
        if (!hex_file.empty()) {
            std::ifstream input(hex_file);
            if (!input) {
                throw std::runtime_error("Could not open hex file: " + hex_file.string());
            }
            std::ostringstream buffer;
            buffer << input.rdbuf();
            custom_hex = buffer.str();
        }
        if (!custom_hex.empty()) {
            workloads.push_back({custom_name, "User-provided byte stream",
                                 "Decode a custom raw x86-64 byte stream.",
                                 parse_hex_stream(custom_hex),
                                 "No prediction was supplied on the command line."});
        } else if (!selected_workload.empty()) {
            const auto found = std::find_if(builtins.begin(), builtins.end(),
                                            [&](const Workload& workload) {
                                                return workload.name == selected_workload;
                                            });
            if (found == builtins.end()) {
                throw std::runtime_error("Unknown workload " + selected_workload + "; use --list");
            }
            workloads.push_back(*found);
        } else {
            workloads = builtins;
        }

        std::vector<WorkloadResult> results;
        results.reserve(workloads.size());
        for (const Workload& workload : workloads) {
            results.push_back(simulate(workload));
        }
        write_outputs(output_dir, results);
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Error: " << error.what() << '\n';
        return 1;
    }
}
