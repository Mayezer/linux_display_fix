/* Owned policy/caller calibration; not a copy or reproduction of the game. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

struct packet {
    int nw, nh, rw, rh, ew, eh, flags, zero, chain, scenario;
};

#define MARKER(name) __attribute__((noinline)) void name(struct packet *p) \
    { __asm__ volatile("" : : "r"(p) : "memory"); }
MARKER(fixture_native_dimensions)
MARKER(fixture_native_flag_branch)
MARKER(fixture_native_update_call)
MARKER(fixture_native_return)
MARKER(fixture_decision_initialize)

__attribute__((noinline)) void fixture_decision_update(struct packet *p)
{
    p->ew = p->rw;
    p->eh = p->rh;
    fixture_decision_initialize(p);
    __asm__ volatile(".globl fixture_init_after\nfixture_init_after:" : : : "memory");
}

__attribute__((noinline)) void fixture_decision_recreate(struct packet *p)
{
    fixture_decision_update(p);
    __asm__ volatile(".globl fixture_forced_after\nfixture_forced_after:" : : : "memory");
}

__attribute__((noinline)) void fixture_public_update(struct packet *p)
{
    fixture_decision_update(p);
    __asm__ volatile(".globl fixture_public_after\nfixture_public_after:" : : : "memory");
}

__attribute__((noinline)) static void native_update(struct packet *p)
{
    fixture_native_dimensions(p);
    if (p->chain) {
        p->zero = (p->flags & 3) == 0;
        fixture_native_flag_branch(p);
        if (!p->zero || (p->nw == p->rw && p->nh == p->rh)) goto finished;
    }
    if (!(p->nw | p->nh)) goto finished;
    if (!(p->flags & 2)) {
        p->rw = p->nw;
        p->rh = p->nh;
    }
    fixture_native_update_call(p);
    fixture_decision_update(p);
    __asm__ volatile(".globl fixture_native_after\nfixture_native_after:" : : : "memory");
finished:
    fixture_native_return(p);
}

static uint64_t code_hash(void)
{
    void (*sites[])(struct packet *) = {
        fixture_native_dimensions, fixture_native_flag_branch,
        fixture_native_update_call, fixture_native_return,
        fixture_decision_recreate, fixture_decision_update, fixture_decision_initialize
    };
    uint64_t hash = UINT64_C(1469598103934665603);
    for (unsigned i = 0; i < sizeof sites / sizeof sites[0]; i++) {
        const unsigned char *code = (const unsigned char *)sites[i];
        for (int j = 0; j < 16; j++) hash = (hash ^ code[j]) * UINT64_C(1099511628211);
    }
    return hash;
}

int main(void)
{
    struct packet external = {3440,1440,3440,1440,3440,1403,2,0,1,-1};
    fixture_decision_initialize(&external);
    __asm__ volatile(".globl fixture_initial_after\nfixture_initial_after:" : : : "memory");
    fixture_decision_recreate(&external);
    fixture_public_update(&external);
    struct packet cases[] = {
        {3440,1440,3440,1440,3440,1403,2,0,1,0},
        {3440,1440,3440,1440,3440,1440,0,0,1,1},
        {3440,1440,3440,1403,3440,1403,0,0,1,2},
        {3440,1440,3440,1440,3440,1403,2,0,0,3}
    };
    for (unsigned i = 0; i < sizeof cases / sizeof cases[0]; i++) {
        native_update(&cases[i]);
        printf("scenario=%u effective=%d\n", i, cases[i].eh);
    }
    if (getenv("LDF_FIXTURE_WAIT")) sleep(2);
    uint64_t after = code_hash();
    printf("guards_after=%016lx\n", (unsigned long)after);
    return 0;
}
