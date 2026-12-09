/* Temporary SDL3 app-boundary probe. No keyboard/text payloads are recorded. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

/* Sniper uses an older glibc than the build host. */
__asm__(".symver dlopen,dlopen@GLIBC_2.2.5");
__asm__(".symver dlsym,dlsym@GLIBC_2.2.5");
__asm__(".symver dladdr,dladdr@GLIBC_2.2.5");

typedef union Event {
    struct {
        uint32_t type, reserved;
        uint64_t timestamp;
        uint32_t window;
        int32_t data1, data2;
    } window;
    uint64_t alignment;
    unsigned char padding[128];
} Event;
_Static_assert(sizeof(Event) == 128, "SDL3 event ABI");
_Static_assert(sizeof(void *) == 8, "x86_64 probe only");
typedef bool (*Filter)(void *, Event *);

static bool (*init_real)(uint32_t);
static bool (*subsystem_real)(uint32_t);
static bool (*watch_real)(Filter, void *);
static bool (*poll_real)(Event *);
static bool (*wait_real)(Event *);
static bool (*timeout_real)(Event *, int32_t);
static int (*peep_real)(Event *, int, int, uint32_t, uint32_t);
static void (*filter_real)(Filter, void *);
static void (*enabled_real)(uint32_t, bool);
static void (*flush_real)(uint32_t);
static void (*flush_range_real)(uint32_t, uint32_t);
static bool (*size_real)(void *, int *, int *);
static bool (*pixels_real)(void *, int *, int *);
static int trace_fd = -1;
static atomic_bool watched;
static atomic_ulong calls[10];
static atomic_ulong sequence;
static atomic_bool log_failed;

static bool selected(uint32_t type)
{
    switch (type) {
    case 0x202: case 0x203: case 0x205: case 0x206: case 0x207:
    case 0x209: case 0x20a: case 0x20b: case 0x217: case 0x218: case 0x219:
        return true;
    default:
        return false;
    }
}

static void record_at(const char *stage, const char *api, const Event *event,
                      uint32_t a, uint32_t b, void *caller)
{
    int saved_errno = errno;
    if (trace_fd >= 0 && !atomic_load(&log_failed)) {
        struct timespec now;
        char line[768], module[96] = "";
        uintptr_t offset = 0;
        Dl_info info;
        if (caller && dladdr(caller, &info) && info.dli_fname && info.dli_fbase) {
            const char *name = strrchr(info.dli_fname, '/');
            name = name ? name + 1 : info.dli_fname;
            size_t i = 0;
            for (; name[i] && i + 1 < sizeof(module); i++) {
                unsigned char c = (unsigned char)name[i];
                module[i] = ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
                             (c >= '0' && c <= '9') || c == '.' || c == '_' || c == '-') ? c : '?';
            }
            module[i] = 0;
            offset = (uintptr_t)caller - (uintptr_t)info.dli_fbase;
        }
        clock_gettime(CLOCK_MONOTONIC, &now);
        int length = snprintf(line, sizeof(line),
            "{\"seq\":%lu,\"mono_ns\":%llu,\"pid\":%ld,\"tid\":%ld,"
            "\"stage\":\"%s\",\"api\":\"%s\",\"type\":%u,\"window\":%u,"
            "\"data1\":%d,\"data2\":%d,\"a\":%u,\"b\":%u,"
            "\"caller_module\":\"%s\",\"caller_offset\":%llu}\n",
            atomic_fetch_add(&sequence, 1),
            (unsigned long long)now.tv_sec * 1000000000ULL + now.tv_nsec,
            (long)getpid(), (long)syscall(SYS_gettid), stage, api,
            event ? event->window.type : 0, event ? event->window.window : 0,
            event ? event->window.data1 : 0, event ? event->window.data2 : 0,
            a, b, module, (unsigned long long)offset);
        if (length > 0 && (size_t)length < sizeof(line)) {
            ssize_t result;
            do { result = write(trace_fd, line, (size_t)length); }
            while (result < 0 && errno == EINTR);
            if (result != length) {
                atomic_store(&log_failed, true);
            }
        }
    }
    errno = saved_errno;
}

static void record(const char *stage, const char *api, const Event *event,
                   uint32_t a, uint32_t b)
{
    record_at(stage, api, event, a, b, NULL);
}

static void first(unsigned index, const char *api)
{
    if (atomic_fetch_add(&calls[index], 1) == 0)
        record("first_call", api, NULL, 0, 0);
}

static void returned(const char *api, const Event *event, void *caller)
{
    if (event && selected(event->window.type))
        record_at("dequeue", api, event, 0, 0, caller);
}

static bool watcher(void *unused, Event *event)
{
    (void)unused;
    if (event && selected(event->window.type))
        record("watch", "SDL_AddEventWatch", event, 0, 0);
    return true;
}

static void install_watch(void)
{
    int saved_errno = errno;
    bool expected = false;
    if (atomic_compare_exchange_strong(&watched, &expected, true)) {
        bool ok = watch_real(watcher, NULL);
        atomic_store(&watched, ok);
        record("watch_installed", "SDL_AddEventWatch", NULL, ok, 0);
    }
    errno = saved_errno;
}

static bool traced_init(uint32_t flags)
{
    first(0, "SDL_Init");
    bool result = init_real(flags);
    if (result) install_watch();
    return result;
}
static bool traced_subsystem(uint32_t flags)
{
    first(1, "SDL_InitSubSystem");
    bool result = subsystem_real(flags);
    if (result) install_watch();
    return result;
}
static __attribute__((noinline)) bool traced_poll(Event *event)
{
    first(2, "SDL_PollEvent");
    bool result = poll_real(event);
    if (result) returned("SDL_PollEvent", event, __builtin_extract_return_addr(__builtin_return_address(0)));
    return result;
}
static __attribute__((noinline)) bool traced_wait(Event *event)
{
    first(3, "SDL_WaitEvent");
    bool result = wait_real(event);
    if (result) returned("SDL_WaitEvent", event, __builtin_extract_return_addr(__builtin_return_address(0)));
    return result;
}
static __attribute__((noinline)) bool traced_timeout(Event *event, int32_t timeout)
{
    first(4, "SDL_WaitEventTimeout");
    bool result = timeout_real(event, timeout);
    if (result) returned("SDL_WaitEventTimeout", event, __builtin_extract_return_addr(__builtin_return_address(0)));
    return result;
}
static __attribute__((noinline)) int traced_peep(Event *events, int count, int action, uint32_t min, uint32_t max)
{
    first(5, "SDL_PeepEvents");
    int result = peep_real(events, count, action, min, max);
    if (events && action == 2 && result > 0 && result <= count)
        for (int index = 0; index < result; index++)
            returned("SDL_PeepEvents", &events[index], __builtin_extract_return_addr(__builtin_return_address(0)));
    return result;
}
static void traced_filter(Filter filter, void *userdata)
{
    first(6, "SDL_SetEventFilter");
    filter_real(filter, userdata);
    record("filter_installed", "SDL_SetEventFilter", NULL, filter != NULL, 0);
}
static void traced_enabled(uint32_t type, bool enabled)
{
    first(7, "SDL_SetEventEnabled");
    enabled_real(type, enabled);
    if (selected(type)) record("event_enabled", "SDL_SetEventEnabled", NULL, type, enabled);
}
static void traced_flush(uint32_t type)
{
    first(8, "SDL_FlushEvent");
    record("flush", "SDL_FlushEvent", NULL, type, type);
    flush_real(type);
}
static void traced_flush_range(uint32_t min, uint32_t max)
{
    first(9, "SDL_FlushEvents");
    record("flush", "SDL_FlushEvents", NULL, min, max);
    flush_range_real(min, max);
}

/* Keep changed size queries per caller/window without recording every frame. */
static void queried(const char *api, bool pixels, void *window, int *w, int *h, void *caller)
{
    static _Thread_local struct Query {
        void *caller, *window;
        int w, h;
        bool used, pixels;
    } seen[32];
    static _Thread_local bool overflow;
    struct Query *entry = NULL;
    int width = w ? *w : -1, height = h ? *h : -1;
    for (size_t i = 0; i < 32; i++) {
        if (seen[i].used && seen[i].caller == caller && seen[i].window == window &&
            seen[i].pixels == pixels) {
            if (seen[i].w == width && seen[i].h == height) return;
            entry = &seen[i];
            break;
        }
        if (!seen[i].used && !entry) entry = &seen[i];
    }
    if (!entry) {
        if (!overflow) record_at("query_capacity_reached", api, NULL, 32, 0, caller);
        overflow = true;
        return;
    }
    *entry = (struct Query){caller, window, width, height, true, pixels};
    Event event = {0};
    memcpy(&event.window.window, window, sizeof(event.window.window));
    event.window.data1 = width;
    event.window.data2 = height;
    record_at("size_query", api, &event, (w ? 1 : 0) | (h ? 2 : 0), 0, caller);
}

static __attribute__((noinline)) bool traced_size(void *window, int *w, int *h)
{
    bool result = size_real(window, w, h);
    int saved_errno = errno;
    if (result && window)
        queried("SDL_GetWindowSize", false, window, w, h,
                __builtin_extract_return_addr(__builtin_return_address(0)));
    errno = saved_errno;
    return result;
}

static __attribute__((noinline)) bool traced_pixels(void *window, int *w, int *h)
{
    bool result = pixels_real(window, w, h);
    int saved_errno = errno;
    if (result && window)
        queried("SDL_GetWindowSizeInPixels", true, window, w, h,
                __builtin_extract_return_addr(__builtin_return_address(0)));
    errno = saved_errno;
    return result;
}

/* Decode this vendor's x86_64 public jump stub without calling an SDL API. */
static void *target(void *vendor, const char *name)
{
    unsigned char *stub = dlsym(vendor, name);
    int32_t displacement;
    void *result;
    if (stub && memcmp(stub, "\x40\x0f\xb6\xf6", 4) == 0) stub += 4;
    if (!stub || stub[0] != 0xff || stub[1] != 0x25) return NULL;
    memcpy(&displacement, stub + 2, sizeof(displacement));
    memcpy(&result, stub + 6 + displacement, sizeof(result));
    return result;
}

__attribute__((visibility("default")))
int SDL_DYNAPI_entry(uint32_t version, void *output, uint32_t bytes)
{
    const char *library = getenv("LDF_SDL_REAL_LIBRARY");
    const char *log = getenv("LDF_SDL_TRACE_LOG");
    if (!library || library[0] != '/' || !log || log[0] != '/' ||
        !output || bytes % sizeof(void *) || bytes > 1024 * 1024) return -1;
    trace_fd = open(log, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW | O_APPEND, 0600);
    if (trace_fd < 0) return -1;
    void *vendor = dlopen(library, RTLD_NOW | RTLD_NOLOAD);
    if (!vendor) { record("refused", "vendor_not_loaded", NULL, 0, 0); return -1; }
    int (*entry)(uint32_t, void *, uint32_t) = dlsym(vendor, "SDL_DYNAPI_entry");
    Dl_info owner, shim, resolved;
    if (!entry || !dladdr((void *)entry, &owner) || !dladdr((void *)record, &shim) ||
        owner.dli_fbase == shim.dli_fbase) {
        record("refused", "vendor_entry", NULL, 0, 0); return -1;
    }
    int result = entry(version, output, bytes);
    if (result != 0) { record("refused", "vendor_table", NULL, version, bytes); return result; }
    void **table = output;
    struct Hook { const char *name; void *replacement; void *original; size_t slot; } hooks[] = {
        {"SDL_Init", traced_init, NULL, 0},
        {"SDL_InitSubSystem", traced_subsystem, NULL, 0},
        {"SDL_PollEvent", traced_poll, NULL, 0},
        {"SDL_WaitEvent", traced_wait, NULL, 0},
        {"SDL_WaitEventTimeout", traced_timeout, NULL, 0},
        {"SDL_PeepEvents", traced_peep, NULL, 0},
        {"SDL_SetEventFilter", traced_filter, NULL, 0},
        {"SDL_SetEventEnabled", traced_enabled, NULL, 0},
        {"SDL_FlushEvent", traced_flush, NULL, 0},
        {"SDL_FlushEvents", traced_flush_range, NULL, 0},
        {"SDL_GetWindowSize", traced_size, NULL, 0},
        {"SDL_GetWindowSizeInPixels", traced_pixels, NULL, 0},
        {"SDL_AddEventWatch", NULL, NULL, 0}
    };
    for (size_t h = 0; h < sizeof(hooks) / sizeof(hooks[0]); h++) {
        size_t matches = 0;
        hooks[h].original = target(vendor, hooks[h].name);
        if (!hooks[h].original || !dladdr(hooks[h].original, &resolved) ||
            resolved.dli_fbase != owner.dli_fbase) {
            record("refused", hooks[h].name, NULL, h, 0); return -1;
        }
        for (size_t i = 0; i < bytes / sizeof(void *); i++)
            if (table[i] == hooks[h].original) { hooks[h].slot = i; matches++; }
        if (matches != 1) { record("refused", hooks[h].name, NULL, h, matches); return -1; }
    }
    init_real = hooks[0].original;
    subsystem_real = hooks[1].original;
    poll_real = hooks[2].original;
    wait_real = hooks[3].original;
    timeout_real = hooks[4].original;
    peep_real = hooks[5].original;
    filter_real = hooks[6].original;
    enabled_real = hooks[7].original;
    flush_real = hooks[8].original;
    flush_range_real = hooks[9].original;
    size_real = hooks[10].original;
    pixels_real = hooks[11].original;
    watch_real = hooks[12].original;
    for (size_t h = 0; h < 12; h++) table[hooks[h].slot] = hooks[h].replacement;
    record("ready", "SDL_DYNAPI_entry", NULL, version, bytes);
    return 0;
}

__attribute__((destructor)) static void finished(void)
{
    for (unsigned i = 0; i < 10; i++)
        if (atomic_load(&calls[i])) record("call_count", "summary", NULL, i, atomic_load(&calls[i]));
    if (trace_fd >= 0) close(trace_fd);
}
