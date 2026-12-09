/* Owned, unmapped X11 window: exercise real WSI without launching a game. */
#define VK_USE_PLATFORM_XLIB_KHR
#include <vulkan/vulkan.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

#define OK(expr) do { VkResult r_ = (expr); if (r_ != VK_SUCCESS) { \
    fprintf(stderr, "line %d: VkResult %d\n", __LINE__, r_); exit(1); } } while (0)
#define GPA(i, type, name) type name = (type)vkGetInstanceProcAddr(i, #name); assert(name)
#define DPA(d, type, name) type name = (type)vkGetDeviceProcAddr(d, #name); assert(name)

typedef struct Fixture {
    VkInstance instance;
    VkPhysicalDevice physical;
    VkSurfaceKHR surface;
    VkDevice device;
    VkSwapchainKHR swapchain;
    Window window;
    uint32_t queue;
    VkSurfaceFormatKHR format;
    unsigned height;
} Fixture;

static void surface(Display *display, Fixture *f, unsigned height)
{
    if (f->swapchain) {
        vkDestroySwapchainKHR(f->device, f->swapchain, NULL);
        f->swapchain = VK_NULL_HANDLE;
    }
    if (f->surface) vkDestroySurfaceKHR(f->instance, f->surface, NULL);
    if (f->window) XDestroyWindow(display, f->window);
    f->window = XCreateSimpleWindow(display, DefaultRootWindow(display), 0, 0, 640, height, 0, 0, 0);
    XSync(display, False);
    VkXlibSurfaceCreateInfoKHR info = {.sType = VK_STRUCTURE_TYPE_XLIB_SURFACE_CREATE_INFO_KHR,
                                      .dpy = display, .window = f->window};
    GPA(f->instance, PFN_vkCreateXlibSurfaceKHR, vkCreateXlibSurfaceKHR);
    OK(vkCreateXlibSurfaceKHR(f->instance, &info, NULL, &f->surface));
    f->height = height;
}

static void setup(Display *display, Fixture *f, unsigned height)
{
    const char *extensions[] = {"VK_KHR_surface", "VK_KHR_xlib_surface", "VK_KHR_get_surface_capabilities2"};
    VkApplicationInfo app = {.sType = VK_STRUCTURE_TYPE_APPLICATION_INFO, .apiVersion = VK_API_VERSION_1_1};
    VkInstanceCreateInfo info = {.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,
        .pApplicationInfo = &app, .enabledExtensionCount = 3, .ppEnabledExtensionNames = extensions};
    OK(vkCreateInstance(&info, NULL, &f->instance));
    assert(!vkGetInstanceProcAddr(f->instance, "vkLdfNonexistentCommand"));
    uint32_t n = 0;
    OK(vkEnumeratePhysicalDevices(f->instance, &n, NULL)); assert(n);
    VkPhysicalDevice *physical = calloc(n, sizeof(*physical)); assert(physical);
    OK(vkEnumeratePhysicalDevices(f->instance, &n, physical));
    f->physical = physical[0]; free(physical);
    OK(vkEnumeratePhysicalDeviceGroups(f->instance, &n, NULL)); assert(n);
    VkPhysicalDeviceGroupProperties *groups = calloc(n, sizeof(*groups)); assert(groups);
    for (uint32_t k = 0; k < n; k++) groups[k].sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_GROUP_PROPERTIES;
    OK(vkEnumeratePhysicalDeviceGroups(f->instance, &n, groups)); free(groups);
    surface(display, f, height);
    vkGetPhysicalDeviceQueueFamilyProperties(f->physical, &n, NULL);
    VkQueueFamilyProperties *queues = calloc(n, sizeof(*queues)); assert(queues);
    vkGetPhysicalDeviceQueueFamilyProperties(f->physical, &n, queues);
    f->queue = UINT32_MAX;
    for (uint32_t q = 0; q < n; q++) {
        VkBool32 supported = VK_FALSE;
        OK(vkGetPhysicalDeviceSurfaceSupportKHR(f->physical, q, f->surface, &supported));
        if (supported && (queues[q].queueFlags & VK_QUEUE_GRAPHICS_BIT)) { f->queue = q; break; }
    }
    free(queues); assert(f->queue != UINT32_MAX);
    OK(vkGetPhysicalDeviceSurfaceFormatsKHR(f->physical, f->surface, &n, NULL)); assert(n);
    VkSurfaceFormatKHR *formats = calloc(n, sizeof(*formats)); assert(formats);
    OK(vkGetPhysicalDeviceSurfaceFormatsKHR(f->physical, f->surface, &n, formats));
    f->format = formats[0]; free(formats);
    const float priority = 1;
    VkDeviceQueueCreateInfo queue = {.sType = VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,
        .queueFamilyIndex = f->queue, .queueCount = 1, .pQueuePriorities = &priority};
    const char *device_extensions[] = {"VK_KHR_swapchain"};
    VkDeviceCreateInfo device = {.sType = VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,
        .queueCreateInfoCount = 1, .pQueueCreateInfos = &queue,
        .enabledExtensionCount = 1, .ppEnabledExtensionNames = device_extensions};
    OK(vkCreateDevice(f->physical, &device, NULL, &f->device));
    assert(!vkGetDeviceProcAddr(f->device, "vkLdfNonexistentCommand"));
    assert(!vkGetDeviceProcAddr(f->device, "vkGetPhysicalDeviceSurfaceCapabilitiesKHR"));
}

static void measure(Display *display, Fixture *f, unsigned fixture, unsigned height)
{
    /* New surfaces avoid the driver's cached extent of an unmapped resized window. */
    if (height != f->height) surface(display, f, height);
    VkSurfaceCapabilitiesKHR caps;
    GPA(f->instance, PFN_vkGetPhysicalDeviceSurfaceCapabilitiesKHR, vkGetPhysicalDeviceSurfaceCapabilitiesKHR);
    OK(vkGetPhysicalDeviceSurfaceCapabilitiesKHR(f->physical, f->surface, &caps));
    VkPhysicalDeviceSurfaceInfo2KHR query = {.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SURFACE_INFO_2_KHR,
                                            .surface = f->surface};
    VkSurfaceCapabilities2KHR caps2 = {.sType = VK_STRUCTURE_TYPE_SURFACE_CAPABILITIES_2_KHR};
    GPA(f->instance, PFN_vkGetPhysicalDeviceSurfaceCapabilities2KHR, vkGetPhysicalDeviceSurfaceCapabilities2KHR);
    OK(vkGetPhysicalDeviceSurfaceCapabilities2KHR(f->physical, &query, &caps2));
    if (caps.currentExtent.width != 640 || caps.currentExtent.height != height) {
        fprintf(stderr, "owned window requested 640x%u, surface returned %ux%u\n",
                height, caps.currentExtent.width, caps.currentExtent.height);
        exit(1);
    }
    assert(caps2.surfaceCapabilities.currentExtent.width == caps.currentExtent.width);
    assert(caps2.surfaceCapabilities.currentExtent.height == caps.currentExtent.height);
    uint32_t count = caps.minImageCount + 1;
    if (caps.maxImageCount && count > caps.maxImageCount) count = caps.maxImageCount;
    VkCompositeAlphaFlagsKHR alpha = caps.supportedCompositeAlpha;
    alpha &= -alpha;
    VkSwapchainCreateInfoKHR info = {.sType = VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR,
        .surface = f->surface, .minImageCount = count, .imageFormat = f->format.format,
        .imageColorSpace = f->format.colorSpace, .imageExtent = caps.currentExtent,
        .imageArrayLayers = 1, .imageUsage = VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT,
        .imageSharingMode = VK_SHARING_MODE_EXCLUSIVE, .preTransform = caps.currentTransform,
        .compositeAlpha = alpha, .presentMode = VK_PRESENT_MODE_FIFO_KHR,
        .clipped = VK_TRUE, .oldSwapchain = f->swapchain};
    VkSwapchainKHR output;
    DPA(f->device, PFN_vkCreateSwapchainKHR, vkCreateSwapchainKHR);
    OK(vkCreateSwapchainKHR(f->device, &info, NULL, &output));
    if (f->swapchain) vkDestroySwapchainKHR(f->device, f->swapchain, NULL);
    f->swapchain = output;
    printf("{\"fixture\":%u,\"current\":[%u,%u],\"swapchain_created\":true}\n",
           fixture, caps.currentExtent.width, caps.currentExtent.height);
}

int main(void)
{
    Display *display = XOpenDisplay(NULL); assert(display);
    Fixture f[2] = {0};
    setup(display, &f[0], 360); setup(display, &f[1], 397);
    measure(display, &f[0], 0, 360); measure(display, &f[1], 1, 397);
    measure(display, &f[0], 0, 397); measure(display, &f[1], 1, 360);
    for (unsigned n = 0; n < 2; n++) {
        vkDestroySwapchainKHR(f[n].device, f[n].swapchain, NULL);
        vkDestroyDevice(f[n].device, NULL);
        vkDestroySurfaceKHR(f[n].instance, f[n].surface, NULL);
        vkDestroyInstance(f[n].instance, NULL);
        XDestroyWindow(display, f[n].window);
    }
    XCloseDisplay(display);
    return 0;
}
