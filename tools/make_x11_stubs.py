#!/usr/bin/env python3
"""Generate no-op stub shared libraries so headless Blender (pip `bpy`) can load.

The manylinux `bpy` wheel links against X11/GL system libraries that a server
image may not ship. In background mode Blender never actually calls into them,
so tiny stub libraries with the right SONAME and exported symbol names are
enough to satisfy the ELF loader. Real X11 is not required.

Usage:  python3 tools/make_x11_stubs.py
Output: tools/stubs/*.so.1 (etc.)
"""
import glob
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, ".venv", "lib", "python3.11", "site-packages")
OUT = os.path.join(ROOT, "tools", "stubs")

# Library file name == SONAME we emulate.
STUB_LIBS = [
    "libXrender.so.1",
    "libXfixes.so.3",
    "libXi.so.6",
    "libXt.so.6",
    "libICE.so.6",
    "libSM.so.6",
    "libGL.so.1",
    "libGLX.so.0",
    "libOpenGL.so.0",
    "libxkbcommon.so.0",
    "libcuda.so.1",        # optional GPU back-ends referenced by Cycles
    "libamdhip64.so.6",
    "libze_loader.so.1",
]


def nm_symbols(path, defined):
    flag = "--defined-only" if defined else "--undefined-only"
    try:
        out = subprocess.run(
            ["nm", "-D", flag, path], capture_output=True, text=True, timeout=60
        ).stdout
    except Exception:
        return set()
    syms = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 3:
            name = parts[-1].split("@")[0]
            if name and re.fullmatch(r"[A-Za-z0-9_.$]+", name):
                syms.add(name)
        elif len(parts) == 2 and parts[0] == "U":
            syms.add(parts[-1].split("@")[0])
    return syms


def collect(patterns):
    files = set()
    for pat in patterns:
        files.update(glob.glob(pat, recursive=True))
    return sorted(f for f in files if os.path.isfile(f))


def main():
    os.makedirs(OUT, exist_ok=True)

    bpy_libs = collect([
        os.path.join(SITE, "bpy", "**", "*.so*"),
        os.path.join(SITE, "numpy", "**", "*.so*"),
        os.path.join(SITE, "numpy.libs", "*.so*"),
    ])
    system_libs = collect([
        "/usr/lib/x86_64-linux-gnu/*.so*",
        "/lib/x86_64-linux-gnu/*.so*",
        "/usr/lib/python3.11/lib-dynload/*.so*",
        "/usr/lib/x86_64-linux-gnu/libpython3.11.so*",
    ])
    # The interpreter process exports the Py* symbols used by extensions.
    exe = os.path.realpath(sys.executable)

    print(f"scanning {len(bpy_libs)} bundled + {len(system_libs)} system libraries ...")
    undef = set()
    for f in bpy_libs:
        undef |= nm_symbols(f, defined=False)
    defined = nm_symbols(exe, defined=True)
    for f in bpy_libs + system_libs:
        defined |= nm_symbols(f, defined=True)

    missing = sorted(undef - defined)
    print(f"{len(undef)} undefined symbols, {len(missing)} not covered by any real library")
    for s in missing[:20]:
        print("   ", s)
    if len(missing) > 20:
        print(f"    ... and {len(missing) - 20} more")

    c_lines = [
        "/* Auto-generated no-op stubs (tools/make_x11_stubs.py). */",
        "#define STUB(name) __attribute__((visibility(\"default\"))) void name(void) {}",
    ]
    for s in missing:
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", s):
            c_lines.append(f"STUB({s})")
        else:  # exotic names via assembler labels
            c_lines.append(f'__asm__(".globl {s}; {s} = stub_fallback");')
    c_lines.insert(2, "__attribute__((visibility(\"default\"))) void stub_fallback(void) {}")
    c_path = os.path.join(OUT, "stubs.c")
    with open(c_path, "w") as fh:
        fh.write("\n".join(c_lines) + "\n")

    for lib in STUB_LIBS:
        out = os.path.join(OUT, lib)
        r = subprocess.run(
            ["gcc", "-shared", "-fPIC", "-O1", "-o", out, c_path, f"-Wl,-soname,{lib}"],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            print(f"FAILED {lib}:\n{r.stderr}")
            return 1
        print("built", out)
    print("done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
