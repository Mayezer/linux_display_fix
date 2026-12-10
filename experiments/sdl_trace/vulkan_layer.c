/* Temporary explicit Vulkan layer: observe WSI extents, forward calls unchanged. */
#define _GNU_SOURCE
#include <vulkan/vk_layer.h>
#include <dlfcn.h>
#include <errno.h>
#include <execinfo.h>
#include <fcntl.h>
#include <inttypes.h>
#include <pthread.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

/* Match the older glibc in Steam Linux Runtime sniper. */
__asm__(".symver pthread_mutex_lock,pthread_mutex_lock@GLIBC_2.2.5");
__asm__(".symver pthread_mutex_unlock,pthread_mutex_unlock@GLIBC_2.2.5");
__asm__(".symver dladdr,dladdr@GLIBC_2.2.5");
__asm__(".symver backtrace,backtrace@GLIBC_2.2.5");

typedef struct Instance {
    VkInstance handle;
    PFN_vkGetInstanceProcAddr gipa;
    PFN_GetPhysicalDeviceProcAddr gpdpa;
    struct Instance *next;
} Instance;
typedef struct Physical {
    VkPhysicalDevice handle;
    Instance *owner;
    struct Physical *next;
} Physical;
typedef struct Device {
    VkDevice handle;
    PFN_vkGetDeviceProcAddr gdpa;
    struct Device *next;
} Device;
enum { ACQUIRE, ACQUIRE2, PRESENT, FRAME_APIS };
static const char *frame_names[FRAME_APIS] = {
    "vkAcquireNextImageKHR", "vkAcquireNextImage2KHR", "vkQueuePresentKHR"
};
typedef struct FrameCounters {
    uint64_t calls, non_success, out_of_date, suboptimal;
    VkResult last;
} FrameCounters;
typedef struct Swapchain {
    VkSwapchainKHR handle;
    VkDevice device;
    FrameCounters frames[FRAME_APIS];
    struct Swapchain *next;
} Swapchain;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t log_lock = PTHREAD_MUTEX_INITIALIZER;
static Instance *instances;
static Physical *physicals;
static Device *devices;
static Swapchain *swapchains;
static int trace_fd = -1;
static int log_initialized;
static int log_failed;
static unsigned long sequence;

static uint64_t monotonic_ns(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000 + (uint64_t)t.tv_nsec;
}

static void record(const char *api, uint64_t begin, const char *format, ...)
{
    int saved_errno = errno;
    pthread_mutex_lock(&log_lock);
    if (!log_initialized) {
        log_initialized = 1;
        const char *path = getenv("LDF_VULKAN_TRACE_LOG");
        if (path) trace_fd = open(path, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0600);
        if (trace_fd < 0) fprintf(stderr, "LDF Vulkan probe: cannot open private log\n");
    }
    if (trace_fd >= 0 && !log_failed) {
        char line[4096];
        int n = snprintf(line, sizeof(line),
            "{\"seq\":%lu,\"mono_ns\":%" PRIu64 ",\"begin_ns\":%" PRIu64
            ",\"pid\":%ld,\"tid\":%ld,\"api\":\"%s\",",
            ++sequence, monotonic_ns(), begin, (long)getpid(),
            (long)syscall(SYS_gettid), api);
        va_list args;
        va_start(args, format);
        int m = vsnprintf(line + n, sizeof(line) - (size_t)n, format, args);
        va_end(args);
        if (n < 0 || m < 0 || (size_t)(n + m + 2) >= sizeof(line)) {
            log_failed = 1;
        } else {
            n += m;
            line[n++] = '}'; line[n++] = '\n';
            if (write(trace_fd, line, (size_t)n) != n) log_failed = 1;
        }
        if (log_failed) fprintf(stderr, "LDF Vulkan probe: log failed; capture incomplete\n");
    }
    pthread_mutex_unlock(&log_lock);
    errno = saved_errno;
}

static __attribute__((noinline)) void call_path(const char *api, uint64_t begin,
                                               VkResult result, void *caller)
{
    int saved_errno = errno;
    const char *enabled = getenv("LDF_VULKAN_TRACE_PATHS");
    if (enabled && !strcmp(enabled, "1")) {
        void *frames[16];
        int count = backtrace(frames, 16), first = -1;
        for (int n = 0; n < count; n++)
            if (frames[n] == caller) { first = n; break; }
        char json[2304] = "";
        size_t used = 0;
        int emitted = 0;
        if (first >= 0) for (int n = first; n < count; n++) {
            Dl_info info;
            char module[64] = "";
            uintptr_t offset = 0;
            if (dladdr(frames[n], &info) && info.dli_fname && info.dli_fbase) {
                const char *name = strrchr(info.dli_fname, '/');
                name = name ? name + 1 : info.dli_fname;
                size_t k = 0;
                for (; name[k] && k + 1 < sizeof(module); k++) {
                    unsigned char c = (unsigned char)name[k];
                    module[k] = ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
                                 (c >= '0' && c <= '9') || c == '.' || c == '_' || c == '-') ? c : '?';
                }
                module[k] = 0;
                offset = (uintptr_t)frames[n] - (uintptr_t)info.dli_fbase;
            }
            int length = snprintf(json + used, sizeof(json) - used,
                "%s{\"module\":\"%s\",\"offset\":%" PRIuPTR "}",
                emitted ? "," : "", module, offset);
            if (length < 0 || (size_t)length >= sizeof(json) - used) break;
            used += (size_t)length;
            emitted++;
        }
        record("call_path", begin,
            "\"command\":\"%s\",\"result\":%d,\"caller_found\":%s,"
            "\"unwind_limit_reached\":%s,\"frames\":[%s]",
            api, result, first >= 0 ? "true" : "false", count == 16 ? "true" : "false", json);
    }
    errno = saved_errno;
}

static Instance instance_info(VkInstance handle)
{
    Instance copy = {0};
    pthread_mutex_lock(&lock);
    for (Instance *i = instances; i; i = i->next)
        if (i->handle == handle) { copy = *i; break; }
    pthread_mutex_unlock(&lock);
    return copy;
}
static Instance physical_info(VkPhysicalDevice handle)
{
    Instance copy = {0};
    pthread_mutex_lock(&lock);
    for (Physical *p = physicals; p; p = p->next)
        if (p->handle == handle) { copy = *p->owner; break; }
    pthread_mutex_unlock(&lock);
    return copy;
}
static Device device_info(VkDevice handle)
{
    Device copy = {0};
    pthread_mutex_lock(&lock);
    for (Device *d = devices; d; d = d->next)
        if (d->handle == handle) { copy = *d; break; }
    pthread_mutex_unlock(&lock);
    return copy;
}
static VkDevice swapchain_device(VkSwapchainKHR handle)
{
    VkDevice device = VK_NULL_HANDLE;
    pthread_mutex_lock(&lock);
    for (Swapchain *s = swapchains; s; s = s->next)
        if (s->handle == handle) { device = s->device; break; }
    pthread_mutex_unlock(&lock);
    return device;
}
static int frame_result(unsigned api, VkSwapchainKHR handle, uint64_t begin,
                         VkResult result, uint32_t present_count)
{
    FrameCounters copy = {0};
    int changed = 0;
    pthread_mutex_lock(&lock);
    for (Swapchain *s = swapchains; s; s = s->next) {
        if (s->handle != handle) continue;
        FrameCounters *c = &s->frames[api];
        changed = !c->calls || c->last != result;
        c->calls++;
        c->non_success += result != VK_SUCCESS;
        c->out_of_date += result == VK_ERROR_OUT_OF_DATE_KHR;
        c->suboptimal += result == VK_SUBOPTIMAL_KHR;
        c->last = result;
        copy = *c;
        break;
    }
    pthread_mutex_unlock(&lock);
    if (!copy.calls) record("frame_tracking_missing", begin, "\"coverage\":false");
    else if (changed) record(frame_names[api], begin,
        "\"swapchain\":\"0x%" PRIx64 "\",\"result\":%d,\"call\":%" PRIu64
        ",\"scope\":\"%s\",\"present_count\":%u",
        (uint64_t)handle, result, copy.calls,
        api == PRESENT ? "queue_aggregate" : "acquire", present_count);
    return changed;
}
static void swapchain_stats(VkSwapchainKHR handle, const char *reason)
{
    FrameCounters counters[FRAME_APIS];
    int found = 0;
    pthread_mutex_lock(&lock);
    for (Swapchain *s = swapchains; s; s = s->next) {
        if (s->handle != handle) continue;
        memcpy(counters, s->frames, sizeof(counters)); found = 1; break;
    }
    pthread_mutex_unlock(&lock);
    if (!found) return;
    for (unsigned api = 0; api < FRAME_APIS; api++) {
        FrameCounters c = counters[api];
        record("swapchain_stats", monotonic_ns(),
            "\"swapchain\":\"0x%" PRIx64 "\",\"command\":\"%s\",\"reason\":\"%s\","
            "\"calls\":%" PRIu64 ",\"non_success\":%" PRIu64 ",\"out_of_date\":%" PRIu64
            ",\"suboptimal\":%" PRIu64 ",\"last_result\":%d,\"observed\":%s,\"scope\":\"%s\"",
            (uint64_t)handle, frame_names[api], reason, c.calls, c.non_success,
            c.out_of_date, c.suboptimal, c.last, c.calls ? "true" : "false",
            api == PRESENT ? "queue_aggregate" : "acquire");
    }
}
static void associate(VkInstance instance, VkPhysicalDevice physical)
{
    pthread_mutex_lock(&lock);
    for (Physical *p = physicals; p; p = p->next)
        if (p->handle == physical) { pthread_mutex_unlock(&lock); return; }
    Instance *owner = instances;
    while (owner && owner->handle != instance) owner = owner->next;
    Physical *p = owner ? calloc(1, sizeof(*p)) : NULL;
    if (p) {
        p->handle = physical; p->owner = owner;
        p->next = physicals; physicals = p;
    }
    pthread_mutex_unlock(&lock);
    if (!p) record("association_failed", monotonic_ns(), "\"coverage\":false");
}

static PFN_vkVoidFunction VKAPI_CALL layer_gipa(VkInstance, const char *);
static PFN_vkVoidFunction VKAPI_CALL layer_gdpa(VkDevice, const char *);
static PFN_vkVoidFunction VKAPI_CALL layer_gpdpa(VkInstance, const char *);

static VkResult VKAPI_CALL create_instance(const VkInstanceCreateInfo *info,
    const VkAllocationCallbacks *allocator, VkInstance *output)
{
    VkLayerInstanceCreateInfo *chain = (VkLayerInstanceCreateInfo *)info->pNext;
    while (chain && (chain->sType != VK_STRUCTURE_TYPE_LOADER_INSTANCE_CREATE_INFO ||
                    chain->function != VK_LAYER_LINK_INFO))
        chain = (VkLayerInstanceCreateInfo *)chain->pNext;
    if (!chain || !chain->u.pLayerInfo) return VK_ERROR_INITIALIZATION_FAILED;
    Instance *i = calloc(1, sizeof(*i));
    if (!i) return VK_ERROR_OUT_OF_HOST_MEMORY;
    i->gipa = chain->u.pLayerInfo->pfnNextGetInstanceProcAddr;
    i->gpdpa = chain->u.pLayerInfo->pfnNextGetPhysicalDeviceProcAddr;
    PFN_vkCreateInstance call = (PFN_vkCreateInstance)i->gipa(VK_NULL_HANDLE, "vkCreateInstance");
    chain->u.pLayerInfo = chain->u.pLayerInfo->pNext;
    uint64_t begin = monotonic_ns();
    VkResult result = call(info, allocator, output);
    if (result == VK_SUCCESS) {
        i->handle = *output;
        pthread_mutex_lock(&lock); i->next = instances; instances = i; pthread_mutex_unlock(&lock);
    } else free(i);
    record("vkCreateInstance", begin, "\"frame_results\":\"changes_and_counts_v1\",\"call_paths\":\"bounded_unwind_v1\",\"result\":%d,\"ready\":%s", result,
           result == VK_SUCCESS ? "true" : "false");
    return result;
}

static void VKAPI_CALL destroy_instance(VkInstance handle, const VkAllocationCallbacks *allocator)
{
    Instance i = instance_info(handle);
    if (!i.gipa) return;
    PFN_vkDestroyInstance call = (PFN_vkDestroyInstance)i.gipa(handle, "vkDestroyInstance");
    call(handle, allocator);
    pthread_mutex_lock(&lock);
    Physical **p = &physicals;
    while (*p) {
        if ((*p)->owner->handle == handle) { Physical *old = *p; *p = old->next; free(old); }
        else p = &(*p)->next;
    }
    Instance **link = &instances;
    while (*link && (*link)->handle != handle) link = &(*link)->next;
    if (*link) { Instance *old = *link; *link = old->next; free(old); }
    pthread_mutex_unlock(&lock);
    record("vkDestroyInstance", monotonic_ns(), "\"completed\":true");
}

static VkResult VKAPI_CALL enumerate_physical(VkInstance handle, uint32_t *count,
                                              VkPhysicalDevice *output)
{
    Instance i = instance_info(handle);
    PFN_vkEnumeratePhysicalDevices call = (PFN_vkEnumeratePhysicalDevices)i.gipa(handle, "vkEnumeratePhysicalDevices");
    VkResult result = call(handle, count, output);
    if (output && (result == VK_SUCCESS || result == VK_INCOMPLETE))
        for (uint32_t n = 0; n < *count; n++) associate(handle, output[n]);
    return result;
}
static VkResult groups(VkInstance handle, uint32_t *count,
                        VkPhysicalDeviceGroupProperties *output, const char *name)
{
    Instance i = instance_info(handle);
    PFN_vkEnumeratePhysicalDeviceGroups call = (PFN_vkEnumeratePhysicalDeviceGroups)i.gipa(handle, name);
    VkResult result = call(handle, count, output);
    if (output && (result == VK_SUCCESS || result == VK_INCOMPLETE))
        for (uint32_t n = 0; n < *count; n++)
            for (uint32_t p = 0; p < output[n].physicalDeviceCount; p++)
                associate(handle, output[n].physicalDevices[p]);
    return result;
}
static VkResult VKAPI_CALL enumerate_groups(VkInstance i, uint32_t *n, VkPhysicalDeviceGroupProperties *p)
{ return groups(i, n, p, "vkEnumeratePhysicalDeviceGroups"); }
static VkResult VKAPI_CALL enumerate_groups_khr(VkInstance i, uint32_t *n, VkPhysicalDeviceGroupProperties *p)
{ return groups(i, n, p, "vkEnumeratePhysicalDeviceGroupsKHR"); }

static VkResult VKAPI_CALL create_device(VkPhysicalDevice physical, const VkDeviceCreateInfo *info,
    const VkAllocationCallbacks *allocator, VkDevice *output)
{
    Instance i = physical_info(physical);
    VkLayerDeviceCreateInfo *chain = (VkLayerDeviceCreateInfo *)info->pNext;
    while (chain && (chain->sType != VK_STRUCTURE_TYPE_LOADER_DEVICE_CREATE_INFO ||
                    chain->function != VK_LAYER_LINK_INFO))
        chain = (VkLayerDeviceCreateInfo *)chain->pNext;
    if (!i.handle || !chain || !chain->u.pLayerInfo) return VK_ERROR_INITIALIZATION_FAILED;
    Device *d = calloc(1, sizeof(*d));
    if (!d) return VK_ERROR_OUT_OF_HOST_MEMORY;
    PFN_vkGetInstanceProcAddr gipa = chain->u.pLayerInfo->pfnNextGetInstanceProcAddr;
    d->gdpa = chain->u.pLayerInfo->pfnNextGetDeviceProcAddr;
    PFN_vkCreateDevice call = (PFN_vkCreateDevice)gipa(i.handle, "vkCreateDevice");
    chain->u.pLayerInfo = chain->u.pLayerInfo->pNext;
    uint64_t begin = monotonic_ns();
    VkResult result = call(physical, info, allocator, output);
    if (result == VK_SUCCESS) {
        d->handle = *output;
        pthread_mutex_lock(&lock); d->next = devices; devices = d; pthread_mutex_unlock(&lock);
    } else free(d);
    record("vkCreateDevice", begin, "\"result\":%d", result);
    const char *gate = getenv("LDF_VULKAN_INTERNAL_GATE");
    static int gate_used;
    if (result == VK_SUCCESS && gate && !strcmp(gate, "1") &&
        !__atomic_exchange_n(&gate_used, 1, __ATOMIC_SEQ_CST)) {
        record("internal_gate", begin, "\"ready\":true");
        raise(SIGSTOP);
    }
    return result;
}
static void VKAPI_CALL destroy_device(VkDevice handle, const VkAllocationCallbacks *allocator)
{
    Device d = device_info(handle);
    if (!d.gdpa) return;
    PFN_vkDestroyDevice call = (PFN_vkDestroyDevice)d.gdpa(handle, "vkDestroyDevice");
    call(handle, allocator);
    pthread_mutex_lock(&lock);
    Device **link = &devices;
    while (*link && (*link)->handle != handle) link = &(*link)->next;
    if (*link) { Device *old = *link; *link = old->next; free(old); }
    pthread_mutex_unlock(&lock);
    record("vkDestroyDevice", monotonic_ns(), "\"completed\":true");
}

static void record_caps(const char *api, uint64_t begin, VkPhysicalDevice physical,
                        VkSurfaceKHR surface, VkResult result, const VkSurfaceCapabilitiesKHR *caps)
{
    if (result == VK_SUCCESS) {
        record(api, begin, "\"physical\":\"%p\",\"surface\":\"0x%" PRIx64
            "\",\"result\":%d,\"current\":[%u,%u],\"min\":[%u,%u],\"max\":[%u,%u]",
            (void *)physical, (uint64_t)surface, result, caps->currentExtent.width,
            caps->currentExtent.height, caps->minImageExtent.width, caps->minImageExtent.height,
            caps->maxImageExtent.width, caps->maxImageExtent.height);
    } else record(api, begin, "\"result\":%d", result);
}
static VkResult VKAPI_CALL surface_caps(VkPhysicalDevice physical, VkSurfaceKHR surface,
                                        VkSurfaceCapabilitiesKHR *output)
{
    Instance i = physical_info(physical);
    PFN_vkGetPhysicalDeviceSurfaceCapabilitiesKHR call =
        (PFN_vkGetPhysicalDeviceSurfaceCapabilitiesKHR)i.gipa(i.handle, "vkGetPhysicalDeviceSurfaceCapabilitiesKHR");
    uint64_t begin = monotonic_ns();
    VkResult result = call(physical, surface, output);
    record_caps("vkGetPhysicalDeviceSurfaceCapabilitiesKHR", begin, physical, surface, result, output);
    call_path("vkGetPhysicalDeviceSurfaceCapabilitiesKHR", begin, result,
              __builtin_extract_return_addr(__builtin_return_address(0)));
    return result;
}
static VkResult VKAPI_CALL surface_caps2(VkPhysicalDevice physical,
    const VkPhysicalDeviceSurfaceInfo2KHR *info, VkSurfaceCapabilities2KHR *output)
{
    Instance i = physical_info(physical);
    PFN_vkGetPhysicalDeviceSurfaceCapabilities2KHR call =
        (PFN_vkGetPhysicalDeviceSurfaceCapabilities2KHR)i.gipa(i.handle, "vkGetPhysicalDeviceSurfaceCapabilities2KHR");
    uint64_t begin = monotonic_ns();
    VkResult result = call(physical, info, output);
    record_caps("vkGetPhysicalDeviceSurfaceCapabilities2KHR", begin, physical, info->surface,
                result, &output->surfaceCapabilities);
    call_path("vkGetPhysicalDeviceSurfaceCapabilities2KHR", begin, result,
              __builtin_extract_return_addr(__builtin_return_address(0)));
    return result;
}
static VkResult VKAPI_CALL create_swapchain(VkDevice device, const VkSwapchainCreateInfoKHR *info,
    const VkAllocationCallbacks *allocator, VkSwapchainKHR *output)
{
    Device d = device_info(device);
    PFN_vkCreateSwapchainKHR call = (PFN_vkCreateSwapchainKHR)d.gdpa(device, "vkCreateSwapchainKHR");
    Swapchain *s = calloc(1, sizeof(*s));
    if (!s) {
        record("tracking_allocation_failed", monotonic_ns(), "\"coverage\":false");
        return VK_ERROR_OUT_OF_HOST_MEMORY;
    }
    uint64_t begin = monotonic_ns();
    VkResult result = call(device, info, allocator, output);
    if (result == VK_SUCCESS) {
        s->handle = *output; s->device = device;
        pthread_mutex_lock(&lock); s->next = swapchains; swapchains = s; pthread_mutex_unlock(&lock);
    } else free(s);
    record("vkCreateSwapchainKHR", begin,
           "\"device\":\"%p\",\"surface\":\"0x%" PRIx64 "\",\"extent\":[%u,%u],"
           "\"result\":%d,\"swapchain\":\"0x%" PRIx64 "\",\"old_swapchain\":\"0x%" PRIx64 "\"",
           (void *)device, (uint64_t)info->surface, info->imageExtent.width,
           info->imageExtent.height, result, result == VK_SUCCESS ? (uint64_t)*output : 0,
           (uint64_t)info->oldSwapchain);
    if (result == VK_SUCCESS && info->oldSwapchain)
        swapchain_stats(info->oldSwapchain, "replacement_created");
    call_path("vkCreateSwapchainKHR", begin, result,
              __builtin_extract_return_addr(__builtin_return_address(0)));
    return result;
}

static void VKAPI_CALL destroy_swapchain(VkDevice device, VkSwapchainKHR handle,
                                         const VkAllocationCallbacks *allocator)
{
    Device d = device_info(device);
    PFN_vkDestroySwapchainKHR call = (PFN_vkDestroySwapchainKHR)d.gdpa(device, "vkDestroySwapchainKHR");
    uint64_t begin = monotonic_ns();
    call(device, handle, allocator);
    swapchain_stats(handle, "destroyed");
    pthread_mutex_lock(&lock);
    Swapchain **link = &swapchains;
    while (*link && (*link)->handle != handle) link = &(*link)->next;
    if (*link) { Swapchain *old = *link; *link = old->next; free(old); }
    pthread_mutex_unlock(&lock);
    record("vkDestroySwapchainKHR", begin, "\"swapchain\":\"0x%" PRIx64 "\"", (uint64_t)handle);
}
static VkResult VKAPI_CALL acquire_image(VkDevice device, VkSwapchainKHR swapchain,
    uint64_t timeout, VkSemaphore semaphore, VkFence fence, uint32_t *index)
{
    Device d = device_info(device);
    PFN_vkAcquireNextImageKHR call = (PFN_vkAcquireNextImageKHR)d.gdpa(device, "vkAcquireNextImageKHR");
    uint64_t begin = monotonic_ns();
    VkResult result = call(device, swapchain, timeout, semaphore, fence, index);
    if (frame_result(ACQUIRE, swapchain, begin, result, 0))
        call_path("vkAcquireNextImageKHR", begin, result,
                  __builtin_extract_return_addr(__builtin_return_address(0)));
    return result;
}
static VkResult VKAPI_CALL acquire_image2(VkDevice device, const VkAcquireNextImageInfoKHR *info,
                                         uint32_t *index)
{
    Device d = device_info(device);
    PFN_vkAcquireNextImage2KHR call = (PFN_vkAcquireNextImage2KHR)d.gdpa(device, "vkAcquireNextImage2KHR");
    uint64_t begin = monotonic_ns();
    VkResult result = call(device, info, index);
    if (frame_result(ACQUIRE2, info->swapchain, begin, result, 0))
        call_path("vkAcquireNextImage2KHR", begin, result,
                  __builtin_extract_return_addr(__builtin_return_address(0)));
    return result;
}
static VkResult VKAPI_CALL queue_present(VkQueue queue, const VkPresentInfoKHR *info)
{
    /* Valid present calls have at least one swapchain, all from the queue's device. */
    VkDevice device = info->swapchainCount ? swapchain_device(info->pSwapchains[0]) : VK_NULL_HANDLE;
    Device d = device_info(device);
    if (!d.gdpa) {
        record("present_dispatch_missing", monotonic_ns(), "\"coverage\":false");
        return VK_ERROR_INITIALIZATION_FAILED;
    }
    PFN_vkQueuePresentKHR call = (PFN_vkQueuePresentKHR)d.gdpa(device, "vkQueuePresentKHR");
    uint64_t begin = monotonic_ns();
    VkResult result = call(queue, info);
    /* Record the aggregate return only; pResults and image indices are untouched. */
    int changed = 0;
    for (uint32_t n = 0; n < info->swapchainCount; n++)
        changed |= frame_result(PRESENT, info->pSwapchains[n], begin, result, info->swapchainCount);
    if (changed) call_path("vkQueuePresentKHR", begin, result,
                          __builtin_extract_return_addr(__builtin_return_address(0)));
    return result;
}

static PFN_vkVoidFunction intercept(const char *name, PFN_vkVoidFunction downstream)
{
    if (!downstream) return NULL;
#define HOOK(n, f) if (!strcmp(name, n)) return (PFN_vkVoidFunction)f
    HOOK("vkDestroyInstance", destroy_instance);
    HOOK("vkEnumeratePhysicalDevices", enumerate_physical);
    HOOK("vkEnumeratePhysicalDeviceGroups", enumerate_groups);
    HOOK("vkEnumeratePhysicalDeviceGroupsKHR", enumerate_groups_khr);
    HOOK("vkCreateDevice", create_device);
    HOOK("vkDestroyDevice", destroy_device);
    HOOK("vkGetPhysicalDeviceSurfaceCapabilitiesKHR", surface_caps);
    HOOK("vkGetPhysicalDeviceSurfaceCapabilities2KHR", surface_caps2);
    HOOK("vkCreateSwapchainKHR", create_swapchain);
    HOOK("vkDestroySwapchainKHR", destroy_swapchain);
    HOOK("vkAcquireNextImageKHR", acquire_image);
    HOOK("vkAcquireNextImage2KHR", acquire_image2);
    HOOK("vkQueuePresentKHR", queue_present);
#undef HOOK
    return downstream;
}
static PFN_vkVoidFunction VKAPI_CALL layer_gipa(VkInstance instance, const char *name)
{
    if (!strcmp(name, "vkGetInstanceProcAddr")) return (PFN_vkVoidFunction)layer_gipa;
    if (!strcmp(name, "vkGetDeviceProcAddr")) return (PFN_vkVoidFunction)layer_gdpa;
    if (!strcmp(name, "vk_layerGetPhysicalDeviceProcAddr")) return (PFN_vkVoidFunction)layer_gpdpa;
    if (!strcmp(name, "vkCreateInstance")) return (PFN_vkVoidFunction)create_instance;
    Instance i = instance_info(instance);
    return i.gipa ? intercept(name, i.gipa(instance, name)) : NULL;
}
static PFN_vkVoidFunction VKAPI_CALL layer_gdpa(VkDevice device, const char *name)
{
    if (!strcmp(name, "vkGetDeviceProcAddr")) return (PFN_vkVoidFunction)layer_gdpa;
    Device d = device_info(device);
    if (!d.gdpa) return NULL;
    PFN_vkVoidFunction next = d.gdpa(device, name);
    if (!next) return NULL;
    if (!strcmp(name, "vkDestroyDevice")) return (PFN_vkVoidFunction)destroy_device;
    if (!strcmp(name, "vkCreateSwapchainKHR")) return (PFN_vkVoidFunction)create_swapchain;
    if (!strcmp(name, "vkDestroySwapchainKHR")) return (PFN_vkVoidFunction)destroy_swapchain;
    if (!strcmp(name, "vkAcquireNextImageKHR")) return (PFN_vkVoidFunction)acquire_image;
    if (!strcmp(name, "vkAcquireNextImage2KHR")) return (PFN_vkVoidFunction)acquire_image2;
    if (!strcmp(name, "vkQueuePresentKHR")) return (PFN_vkVoidFunction)queue_present;
    return next;
}
static PFN_vkVoidFunction VKAPI_CALL layer_gpdpa(VkInstance instance, const char *name)
{
    Instance i = instance_info(instance);
    if (!i.gpdpa) return NULL;
    PFN_vkVoidFunction next = i.gpdpa(instance, name);
    if (!next) return NULL;
    if (!strcmp(name, "vkGetPhysicalDeviceSurfaceCapabilitiesKHR")) return (PFN_vkVoidFunction)surface_caps;
    if (!strcmp(name, "vkGetPhysicalDeviceSurfaceCapabilities2KHR")) return (PFN_vkVoidFunction)surface_caps2;
    return next;
}

__attribute__((visibility("default"))) VKAPI_ATTR VkResult VKAPI_CALL
vkNegotiateLoaderLayerInterfaceVersion(VkNegotiateLayerInterface *version)
{
    if (!version || version->sType != LAYER_NEGOTIATE_INTERFACE_STRUCT ||
        version->loaderLayerInterfaceVersion < 2) return VK_ERROR_INITIALIZATION_FAILED;
    version->loaderLayerInterfaceVersion = 2;
    version->pfnGetInstanceProcAddr = layer_gipa;
    version->pfnGetDeviceProcAddr = layer_gdpa;
    version->pfnGetPhysicalDeviceProcAddr = layer_gpdpa;
    return VK_SUCCESS;
}
