/* Owned boundary fixture; validates observer events, not vendor UI semantics. */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

struct packet { int pending, width, height, desktop_width, desktop_height, native; };
#define PROBE(name) __attribute__((noinline)) void fixture_##name(struct packet *p) \
    { __asm__ volatile("" : : "r"(p) : "memory"); }
PROBE(pending_return)
PROBE(current_return)
PROBE(desktop_return)
PROBE(selection)

int main(void)
{
    for (int scenario = 0; scenario < 3; scenario++) {
        struct packet p = {scenario == 2, 3440, scenario ? 1440 : 1403, 3440, 1440, 0};
        fixture_pending_return(&p);
        if (!p.pending) fixture_current_return(&p);
        fixture_desktop_return(&p);
        p.native = p.width == p.desktop_width && p.height == p.desktop_height;
        fixture_selection(&p);
        printf("scenario=%d pending=%d native=%d\n", scenario, p.pending, p.native);
    }
    if (getenv("LDF_SELECTOR_FIXTURE_WAIT")) sleep(3);
    return 0;
}
