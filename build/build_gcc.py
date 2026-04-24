import os, subprocess, sys, zipfile

GCC = "arm-none-eabi-gcc"
AS = "arm-none-eabi-as"
OBJCOPY = "arm-none-eabi-objcopy"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BUILD_DIR = BASE_DIR
MYTHROAD_DIR = os.path.dirname(BASE_DIR)
ASM_DIR = os.path.join(MYTHROAD_DIR, "asm")
TMP_DIR = os.path.join(BUILD_DIR, "tmp")
os.makedirs(TMP_DIR, exist_ok=True)

r9r10_path = os.path.join(ASM_DIR, "r9r10.s")
if not os.path.exists(r9r10_path):
    gen_script = os.path.join(ASM_DIR, "genR9R10.js")
    if os.path.exists(gen_script):
        print("Generating r9r10.s...")
        subprocess.run(["node", gen_script, "1", "1"], cwd=ASM_DIR, check=True)
    else:
        print("ERROR: r9r10.s not found and genR9R10.js not found")
        sys.exit(1)

DEFINES = ["TARGET_MOD", "MTK_MOD", "MR_PLAT_DRAWTEXT", "DSM_FULL"]
INCLUDES = [
    os.path.join(MYTHROAD_DIR, "include"),
    os.path.join(MYTHROAD_DIR, "src"),
    MYTHROAD_DIR,
]

C_FLAGS = " ".join(
    [f"-D{d}" for d in DEFINES]
    + [f"-I{inc}" for inc in INCLUDES]
    + [
        "-c",
        "-O2",
        "-marm",
        "-march=armv5te",
        "-mlong-calls",
        "-mthumb-interwork",
        "-funsigned-char",
        "-fno-omit-frame-pointer",
        "-nostdlib",
        "-ffreestanding",
        "-Wall",
    ]
)

AS_FLAGS = "-march=armv5te -mthumb-interwork"

SOURCES = [
    "mr_helper_glue.c",
    os.path.join(TMP_DIR, "setjmp_impl.c"),
    "main.c",
    "../src/mr_api.c",
    "../src/mr_debug.c",
    "../src/mr_do.c",
    "../src/mr_dump.c",
    "../src/mr_func.c",
    "../src/mr_gc.c",
    "../src/mr_mem.c",
    "../src/mr_opcodes.c",
    "../src/mr_object.c",
    "../src/mr_state.c",
    "../src/mr_string.c",
    "../src/mr_table.c",
    "../src/mr_tm.c",
    "../src/mr_undump.c",
    "../src/mr_vm.c",
    "../src/mr_zio.c",
    "../src/parser/mr_code.c",
    "../src/parser/mr_lex.c",
    "../src/parser/mr_parser.c",
    "../src/lib/mr_auxlib.c",
    "../src/lib/mr_auxiliar.c",
    "../src/lib/mr_baselib.c",
    "../src/lib/mr_tablib.c",
    "../src/lib/mr_strlib.c",
    "../src/lib/mr_socket_target.c",
    "../src/lib/mr_tcp_target.c",
    "../src/lib/mr_iolib_target.c",
    "../mythroad.c",
    "../encode.c",
    "../mr_pluto.c",
    "../mr_unzip.c",
    "../mr_base64.c",
    "../mr_graphics.c",
    "../mr_inflate.c",
    "../string.c",
    "../printf.c",
    "../other.c",
    "../strtol.c",
    "../strtoul.c",
    "../dsm.c",
    "../fixR9.c",
    "../asm/r9r10.s",
    "../asm/globalValue.s",
    "../md5.c",
    "../mem.c",
]

SETJMP_IMPL = r"""
#include <stdint.h>
typedef int jmp_buf[26];
int setjmp(jmp_buf buf) {
    __asm__ volatile (
        "str sp, [%0, #0]    \n"
        "str lr, [%0, #4]    \n"
        "str r4, [%0, #8]    \n"
        "str r5, [%0, #12]   \n"
        "str r6, [%0, #16]   \n"
        "str r7, [%0, #20]   \n"
        "str r8, [%0, #24]   \n"
        "str r9, [%0, #28]   \n"
        "str r10,[%0, #32]   \n"
        "str r11,[%0, #36]   \n"
        :
        : "r"(buf)
        : "memory"
    );
    return 0;
}
__attribute__((noreturn)) void longjmp(jmp_buf buf, int val) {
    if (val == 0) val = 1;
    __asm__ volatile (
        "ldr sp, [%0, #0]    \n"
        "ldr lr, [%0, #4]    \n"
        "ldr r4, [%0, #8]    \n"
        "ldr r5, [%0, #12]   \n"
        "ldr r6, [%0, #16]   \n"
        "ldr r7, [%0, #20]   \n"
        "ldr r8, [%0, #24]   \n"
        "ldr r9, [%0, #28]   \n"
        "ldr r10,[%0, #32]   \n"
        "ldr r11,[%0, #36]   \n"
        "mov r0, %1           \n"
        "bx lr                \n"
        :
        : "r"(buf), "r"(val)
        : "memory"
    );
    __builtin_unreachable();
}
"""
with open(os.path.join(TMP_DIR, "setjmp_impl.c"), "w") as f:
    f.write(SETJMP_IMPL)

obj_files = []

for i, src in enumerate(SOURCES):
    src_path = os.path.normpath(os.path.join(BUILD_DIR, src))
    obj_name = os.path.basename(src).replace(".c", ".o").replace(".s", ".o")
    obj_path = os.path.join(TMP_DIR, f"mr_{i}_{obj_name}")

    if src.endswith(".s"):
        cmd = f'{AS} {AS_FLAGS} -o "{obj_path}" "{src_path}"'
    else:
        cmd = f'{GCC} {C_FLAGS} -o "{obj_path}" "{src_path}"'

    print(f"[{i+1}/{len(SOURCES)}] {os.path.basename(src)}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"ERROR compiling {src}:")
        print(result.stderr)
        sys.exit(1)
    if result.stderr:
        print(result.stderr)
    obj_files.append(obj_path)

print(f"\nLinking {len(obj_files)} objects...")
elf_path = os.path.join(TMP_DIR, "vmrp.elf")
link_flags = " ".join(
    [
        "-nostartfiles",
        "-nostdlib",
        "-static",
        "-T",
        os.path.join(BUILD_DIR, "vmrp.ld"),
        "-marm",
        "-march=armv5te",
        "-mthumb-interwork",
    ]
)
obj_list = " ".join(f'"{o}"' for o in obj_files)
libgcc = subprocess.check_output([GCC, "--print-libgcc-file-name"], text=True).strip()
cmd = f'{GCC} {link_flags} -o "{elf_path}" {obj_list} "{libgcc}"'
result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
if result.returncode != 0:
    print("ERROR linking:")
    print(result.stderr)
    sys.exit(1)
if result.stderr:
    print(result.stderr)

print("Converting to binary...")
ext_bin_path = os.path.join(TMP_DIR, "cfunction.bin")
cmd = f'{OBJCOPY} -O binary "{elf_path}" "{ext_bin_path}"'
result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
if result.returncode != 0:
    print("ERROR objcopy:")
    print(result.stderr)
    sys.exit(1)

with open(ext_bin_path, "rb") as f:
    bin_data = f.read()

ext_data = b"MRPGCMAP" + bin_data
ext_path = os.path.join(TMP_DIR, "cfunction.ext")
with open(ext_path, "wb") as f:
    f.write(ext_data)

print("Packaging vmrp.mrp...")
mrp_path = os.path.join(BUILD_DIR, "vmrp.mrp")
with zipfile.ZipFile(mrp_path, "w", zipfile.ZIP_DEFLATED) as zf:
    zf.write(ext_path, "cfunction.ext")

print(f"\nDone! Output files:")
print(f"  ELF:       {elf_path}")
print(f"  ext:       {ext_path} ({len(ext_data)} bytes)")
print(f"  vmrp.mrp:  {mrp_path}")
