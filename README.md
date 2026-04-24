# mythroad GCC 编译版

使用 `arm-none-eabi-gcc` 编译 mythroad 运行时，生成 `cfunction.ext`（即 vmrp.mrp），用于 vmrp 模拟器运行 MRP 应用。

原版使用 ARMCC RWPI 模式编译，本版本用 GCC 重写了 ARMCC 独有的 `mr_helper.lib` 相关功能，其余源码不变。

## 由来

本项目的源码来源于 [vmrp](https://github.com/vmrp/vmrp) 中的 `mythroad/` 文件夹，原代码依赖 ARMCC（ADS1.2）编译，其中 `mr_helper.lib` 为闭源二进制，无法用 GCC 编译。

本版本在原 mythroad 源码基础上，用 C 重写了 `mr_helper.lib` 中的关键函数（`mr_c_function_load`、`mr_extHelper`、`mrc_malloc`、`mrc_free`），并编写了独立的 GCC 构建脚本，使其完全脱离 ARMCC 工具链。

## 感谢

- **vmrp** — https://github.com/vmrp/vmrp — MRP 模拟器，本项目的上游，mythroad 源码来源于此
- **MythroadSDK** — https://github.com/vmrp/MythroadSDK — 斯凯 MRP 早期研究，包含 `mr_helper.lib` 等闭源二进制文件及 SDK 工具
- **mrpoid** — https://github.com/Yichou/mrpoid2018 — 安卓平台 MRP 模拟器，vmrp 早期参考了其实现原理

## 原版 ARMCC 构建环境

原版使用斯凯 SDK 标配的 ARMCC 工具链编译，以下为完整清单：

| 工具 / 文件 | 版本 | 说明 |
|---|---|---|
| **ARMCC** (armcc) | ADS 1.2 | ARM 老牌编译器，编译 `mr_helper.lib` 的同一版本 |
| **mr_helper.lib** | — | ADS 1.2 编译的闭源库，包含 `mr_c_function_load`、`mr_extHelper`、`mrc_malloc` 等。来源于 [MythroadSDK](https://github.com/vmrp/MythroadSDK) 的 `compiler2/` 目录 |
| **Node.js** | 任意 | 用于 `node genR9R10.js 0 1` 生成 ARMCC 格式的 `r9r10.s` |
| **mrpbuilder.NET.exe** | — | 斯凯 SDK 自带的打包工具，从 .axf 提取生成 vmrp.mrp。来源于 [MythroadSDK](https://github.com/vmrp/MythroadSDK) |

### 原版构建流程

```bash
# 1. 生成 ARMCC 格式的 r9r10.s
cd asm
node genR9R10.js 0 1

# 2. 用 ADS 1.2 打开 build/mr_vm_full.mpr 工程文件编译

# 3. 用 mrpbuilder.NET.exe 从 .axf 提取生成 vmrp.mrp
```

### ARMCC vs GCC 关键差异

原版 ARMCC 使用 **RWPI 模式**（`--apcs=/rwpi`），全局变量通过 R9+偏移访问，每个 ext 有独立的 RW 段。GCC 不支持 bare-metal RWPI，因此全局变量为固定地址，所有子 ext 共享同一份。这是 ARMCC 一个编译选项就解决的问题，GCC 版需要手动处理。

## 依赖

| 工具 | 说明 |
|---|---|
| [arm-none-eabi-gcc](https://developer.arm.com/tools-and-software/open-source-software/developer-tools/gnu-toolchain) 10.3+ | ARM 交叉编译工具链，需加入 PATH |
| Python 3 | 运行构建脚本 |
| Node.js（可选） | 仅当 `asm/r9r10.s` 不存在时需要重新生成 |

## 构建

```bash
cd build
python build_gcc.py
```

产物：
- `build/tmp/cfunction.ext` — 脱壳 ext 文件
- `build/vmrp.mrp` — 打包后的 MRP 文件（内含 cfunction.ext）

## 使用

将 `build/tmp/cfunction.ext` 放入 vmrp 模拟器的文件系统中即可。

## 新增/修改的文件

| 文件 | 说明 |
|---|---|
| `build/build_gcc.py` | GCC 构建脚本（替代原版 ARMCC 编译流程） |
| `build/main.c` | `mrc_init` / `mrc_event` 事件分发（DSM_INIT / MR_START_DSM 等） |
| `build/mr_helper_glue.c` | GCC 版 `mr_c_function_load`、`mr_extHelper`、`mrc_malloc`、`mrc_free`（替代闭源的 `mr_helper.lib`） |
| `build/vmrp.ld` | 链接脚本（`.text` 基址 0x80008，`.text.init` 段放最前面） |
| `asm/r9r10.s` | R9/R10 修复汇编（由 `genR9R10.js` 生成，122 个 `asm_*` 包装函数） |
| `asm/globalValue.s` | 代码段内固定地址变量存储 |

## 与原版的差异

- **RWPI → 固定地址**：原版 ARMCC 使用 RWPI 模式，全局变量通过 R9+偏移访问，每个 ext 有独立的 RW 段。GCC 版全局变量为固定地址，所有子 ext 共享同一份。嵌套子 ext（case 802 套 case 802）可能存在状态冲突。
- **mr_helper.lib 替换**：原版 `mr_helper.lib`（ADS1.2 闭源）中的 `mr_c_function_load`、`mr_extHelper` 等函数用 C 重写。
- **setjmp/longjmp**：使用内联汇编实现，保存/恢复 ARM 寄存器（r4-r11, sp, lr）。

## 项目结构

```
mythroad/
├── build/                  ← 构建目录
│   ├── build_gcc.py            构建脚本
│   ├── main.c                  事件分发入口
│   ├── mr_helper_glue.c        mr_helper.lib 替代实现
│   ├── vmrp.ld                 链接脚本
│   └── tmp/                    编译中间产物（自动生成）
├── asm/                    ← 汇编
│   ├── genR9R10.js              r9r10.s 生成器
│   ├── r9r10.s                  R9/R10 修复包装函数
│   └── globalValue.s            全局值存储
├── src/                    ← Lua VM 源码
├── include/                ← 头文件
├── mythroad.c              ← mythroad 主逻辑（Lua 绑定、事件处理）
├── mythroad_mini.c         ← 精简版（不使用）
├── dsm.c                   ← DSM 层（平台函数分发）
├── mem.c                   ← 内存池管理
├── fixR9.c                 ← R9/R10 跨 ext 边界修复
├── mr_graphics.c           ← 图形绘制
├── mr_inflate.c            ← 解压缩
├── mr_unzip.c              ← ZIP 解包
├── encode.c                ← Base64 编解码
├── md5.c                   ← MD5 哈希
├── string.c / printf.c     ← 工具函数
├── other.c / strtol.c      ← 其他工具
├── Makefile                ← 原版 ARMCC/GCC 构建脚本
└── unused/                 ← 未使用的文件
```
