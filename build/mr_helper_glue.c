#include <stdint.h>

typedef int32_t (*mr_table_func)();

#define HEADER_BASE 0x80000

#define GET_MR_TABLE() (*(mr_table_func **)(HEADER_BASE))
#define GET_MR_C_FUNCTION_P() (*(void **)(HEADER_BASE + 4))

typedef struct {
    uint8_t *start_of_ER_RW;
    uint32_t ER_RW_Length;
    int32_t ext_type;
    void *mrc_extChunk;
    int32_t stack;
} mr_c_function_st_glue;

extern int32_t mrc_event(int32_t code, int32_t param0, int32_t param1);
extern int32_t mrc_init(void);
extern int32_t mrc_exitApp(void);
extern int32_t mrc_pause(void);
extern int32_t mrc_resume(void);

void *mrc_malloc(uint32_t len) {
    mr_table_func *tbl = GET_MR_TABLE();
    typedef void *(*malloc_t)(uint32_t);
    malloc_t f = (malloc_t)tbl[0x00 / 4];
    uint32_t *p = (uint32_t *)f(len + sizeof(uint32_t));
    if (p) {
        *p = len;
        return p + 1;
    }
    return 0;
}

void mrc_free(void *param) {
    if (!param) return;
    mr_table_func *tbl = GET_MR_TABLE();
    typedef void (*free_t)(void *, uint32_t);
    free_t f = (free_t)tbl[0x04 / 4];
    uint32_t *p = (uint32_t *)param - 1;
    f(p, *p + sizeof(uint32_t));
}

int32_t mr_extHelper(void *p, int32_t code, uint8_t *input, int32_t input_len) {
    int32_t ret = 0;
    if (code >= 9) return 0;
    switch (code) {
        case 0:
            ret = mrc_init();
            break;
        case 1: {
            int32_t *ev = (int32_t *)input;
            ret = mrc_event(ev[0], ev[1], ev[2]);
            if (ev[0] == 0x08)
                mrc_exitApp();
            break;
        }
        case 4:
            ret = mrc_pause();
            break;
        case 5:
            ret = mrc_resume();
            break;
        default:
            break;
    }
    return ret;
}

__attribute__((section(".text.init")))
int32_t mr_c_function_load(int32_t code) {
    mr_table_func *tbl = GET_MR_TABLE();

    typedef int32_t (*c_function_new_t)(void *, int32_t);
    c_function_new_t cfn = (c_function_new_t)tbl[0x64 / 4];

    if (code == 1) {
        if (cfn((void *)(uintptr_t)mr_extHelper, sizeof(mr_c_function_st_glue)) == -1) {
            return -1;
        }
        mr_c_function_st_glue *cfp = (mr_c_function_st_glue *)GET_MR_C_FUNCTION_P();
        cfp->ext_type = 1;
    } else {
        if (cfn((void *)(uintptr_t)mr_extHelper, sizeof(mr_c_function_st_glue)) == -1) {
            return -1;
        }
        mr_c_function_st_glue *cfp = (mr_c_function_st_glue *)GET_MR_C_FUNCTION_P();
        cfp->ext_type = 0;
    }

    mr_c_function_st_glue *cfp = (mr_c_function_st_glue *)GET_MR_C_FUNCTION_P();
    cfp->ER_RW_Length = 0;
    cfp->start_of_ER_RW = (uint8_t *)HEADER_BASE;

    return 0;
}
