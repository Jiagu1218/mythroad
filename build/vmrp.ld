OUTPUT_FORMAT("elf32-littlearm")
ENTRY(mr_c_function_load)

SECTIONS
{
    .text 0x80008 : {
        *(.text.init)
        *(.text .text.*)
    }
    .rodata : {
        *(.rodata .rodata.*)
    }
    .data : {
        *(.data .data.*)
    }
    .bss : {
        *(.bss .bss.*)
        *(COMMON)
    }

    /DISCARD/ : {
        *(.ARM.attributes)
        *(.comment)
        *(.ARM.exidx*)
    }
}
