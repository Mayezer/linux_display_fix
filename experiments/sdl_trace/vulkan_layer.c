/* Temporary explicit Vulkan layer: observe WSI extents, forward calls unchanged. */
#define _GNU_SOURCE
#include <vulkan/vk_layer.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

/* Match the older glibc in Steam Linux Runtime sniper. */
__asm__(".symver pthread_mutex_lock,pthread_mutex_lock@GLIBC_2.2.5");
__asm__(".symver pthread_mutex_unlock,pthread_mutex_unlock@GLIBC_2.2.5");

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
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t log_lock = PTHREAD_MUTEX_INITIALIZER;
static Instance *instances;
static Physical *physicals;
static Device *devices;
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
        char line[1024];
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
    record("vkCreateInstance", begin, "\"result\":%d,\"ready\":%s", result,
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
    return result;
}
static VkResult VKAPI_CALL create_swapchain(VkDevice device, const VkSwapchainCreateInfoKHR *info,
    const VkAllocationCallbacks *allocator, VkSwapchainKHR *output)
{
    Device d = device_info(device);
    PFN_vkCreateSwapchainKHR call = (PFN_vkCreateSwapchainKHR)d.gdpa(device, "vkCreateSwapchainKHR");
    uint64_t begin = monotonic_ns();
    VkResult result = call(device, info, allocator, output);
    record("vkCreateSwapchainKHR", begin,
           "\"device\":\"%p\",\"surface\":\"0x%" PRIx64 "\",\"extent\":[%u,%u],"
           "\"result\":%d,\"swapchain\":\"0x%" PRIx64 "\",\"old_swapchain\":\"0x%" PRIx64 "\"",
           (void *)device, (uint64_t)info->surface, info->imageExtent.width,
           info->imageExtent.height, result, result == VK_SUCCESS ? (uint64_t)*output : 0,
           (uint64_t)info->oldSwapchain);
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
