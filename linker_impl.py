#!/usr/bin/env python3
"""Simple object file linker — symbol resolution, relocation."""
import sys

class ObjectFile:
    def __init__(self, name):
        self.name = name; self.sections = {}; self.symbols = {}; self.relocations = []
    def add_section(self, name, data): self.sections[name] = data
    def define_symbol(self, name, section, offset): self.symbols[name] = (section, offset)
    def add_relocation(self, section, offset, symbol): self.relocations.append((section, offset, symbol))

class Linker:
    def __init__(self): self.objects = []; self.global_symbols = {}; self.output = bytearray()
    def add_object(self, obj): self.objects.append(obj)
    def resolve_symbols(self):
        errors = []
        for obj in self.objects:
            for sym, (section, offset) in obj.symbols.items():
                if sym in self.global_symbols:
                    errors.append(f"Duplicate symbol: {sym}")
                self.global_symbols[sym] = (obj.name, section, offset)
        return errors
    def link(self):
        errors = self.resolve_symbols()
        if errors: return None, errors
        section_offsets = {}; offset = 0
        for obj in self.objects:
            for sec_name, data in obj.sections.items():
                key = (obj.name, sec_name)
                section_offsets[key] = offset
                self.output.extend(data); offset += len(data)
        # Apply relocations
        for obj in self.objects:
            for sec, rel_off, sym in obj.relocations:
                if sym not in self.global_symbols:
                    errors.append(f"Undefined symbol: {sym}"); continue
                target_obj, target_sec, target_off = self.global_symbols[sym]
                abs_target = section_offsets[(target_obj, target_sec)] + target_off
                abs_reloc = section_offsets[(obj.name, sec)] + rel_off
                # Write 4-byte address
                for i in range(4):
                    if abs_reloc+i < len(self.output):
                        self.output[abs_reloc+i] = (abs_target >> (i*8)) & 0xFF
        return bytes(self.output), errors

def main():
    main_obj = ObjectFile("main.o")
    main_obj.add_section(".text", bytearray([0xE8,0,0,0,0,0xC3]))  # call + ret
    main_obj.define_symbol("_start", ".text", 0)
    main_obj.add_relocation(".text", 1, "helper")
    lib_obj = ObjectFile("lib.o")
    lib_obj.add_section(".text", bytearray([0x90,0x90,0xC3]))  # nop nop ret
    lib_obj.define_symbol("helper", ".text", 0)
    linker = Linker(); linker.add_object(main_obj); linker.add_object(lib_obj)
    binary, errors = linker.link()
    print(f"Linked: {len(binary)} bytes, errors: {errors}")
    print(f"Symbols: {linker.global_symbols}")
    print(f"Hex: {binary.hex()}")

if __name__ == "__main__": main()
