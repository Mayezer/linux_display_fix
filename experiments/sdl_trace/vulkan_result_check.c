/* Controlled downstream outcomes; no GPU calls, injection, or game process. */
#include "vulkan_layer.c"
#include <assert.h>

static VkDevice expected_device;
static VkQueue expected_queue;
static const void *expected_info;
static const VkAllocationCallbacks *expected_allocator;
static void *expected_output;
static VkSwapchainKHR expected_swapchain;
static VkResult outcome;
static unsigned forwarded;
static uintptr_t next_swapchain = 0x1000;

static VkResult VKAPI_CALL fake_create(VkDevice d, const VkSwapchainCreateInfoKHR *info,
    const VkAllocationCallbacks *a, VkSwapchainKHR *output)
{
    assert(d == expected_device && info == expected_info);
    assert(a == expected_allocator && output == expected_output);
    forwarded++;
    if (outcome == VK_SUCCESS) *output = (VkSwapchainKHR)(next_swapchain += 0x10);
    return outcome;
}
static void VKAPI_CALL fake_destroy(VkDevice d, VkSwapchainKHR s, const VkAllocationCallbacks *a)
{
    assert(d == expected_device && s == expected_swapchain && a == expected_allocator);
    forwarded++;
}
static VkResult VKAPI_CALL fake_acquire(VkDevice d, VkSwapchainKHR s, uint64_t timeout,
    VkSemaphore semaphore, VkFence fence, uint32_t *index)
{
    assert(d == expected_device && s == expected_swapchain && timeout == 123456);
    assert(semaphore == (VkSemaphore)(uintptr_t)0x500 && fence == (VkFence)(uintptr_t)0x600);
    assert(index == expected_output);
    forwarded++;
    if (outcome == VK_SUCCESS || outcome == VK_SUBOPTIMAL_KHR) *index = 3;
    return outcome;
}
static VkResult VKAPI_CALL fake_acquire2(VkDevice d, const VkAcquireNextImageInfoKHR *info, uint32_t *index)
{
    assert(d == expected_device && info == expected_info && index == expected_output);
    forwarded++;
    if (outcome == VK_SUCCESS || outcome == VK_SUBOPTIMAL_KHR) *index = 4;
    return outcome;
}
static VkResult VKAPI_CALL fake_present(VkQueue q, const VkPresentInfoKHR *info)
{
    assert(q == expected_queue && info == expected_info);
    forwarded++;
    if (info->pResults) {
        for (uint32_t n = 0; n < info->swapchainCount; n++) info->pResults[n] = outcome;
        if (info->swapchainCount > 1) info->pResults[0] = VK_SUCCESS;
    }
    return outcome;
}
static PFN_vkVoidFunction VKAPI_CALL fake_gdpa(VkDevice d, const char *name)
{
    assert(d == expected_device);
#define FAKE(n, f) if (!strcmp(name, n)) return (PFN_vkVoidFunction)f
    FAKE("vkCreateSwapchainKHR", fake_create);
    FAKE("vkDestroySwapchainKHR", fake_destroy);
    FAKE("vkAcquireNextImageKHR", fake_acquire);
    FAKE("vkAcquireNextImage2KHR", fake_acquire2);
    FAKE("vkQueuePresentKHR", fake_present);
#undef FAKE
    return NULL;
}

int main(void)
{
    const VkDevice a = (VkDevice)(uintptr_t)0x100, b = (VkDevice)(uintptr_t)0x200;
    Device da = {.handle = a, .gdpa = fake_gdpa}, db = {.handle = b, .gdpa = fake_gdpa};
    da.next = &db; devices = &da;
    VkAllocationCallbacks allocator = {0}; expected_allocator = &allocator;
    VkSwapchainCreateInfoKHR create = {.sType = VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR,
                                       .imageExtent = {3440, 1403}};
    expected_device = a;
    assert(!layer_gdpa(a, "vkLdfUnavailableExtension"));
    PFN_vkCreateSwapchainKHR create_fn = (PFN_vkCreateSwapchainKHR)layer_gdpa(a, "vkCreateSwapchainKHR");
    PFN_vkAcquireNextImageKHR acquire_fn = (PFN_vkAcquireNextImageKHR)layer_gdpa(a, "vkAcquireNextImageKHR");
    PFN_vkAcquireNextImage2KHR acquire2_fn = (PFN_vkAcquireNextImage2KHR)layer_gdpa(a, "vkAcquireNextImage2KHR");
    PFN_vkQueuePresentKHR present_fn = (PFN_vkQueuePresentKHR)layer_gdpa(a, "vkQueuePresentKHR");
    PFN_vkDestroySwapchainKHR destroy_fn = (PFN_vkDestroySwapchainKHR)layer_gdpa(a, "vkDestroySwapchainKHR");
    VkSwapchainKHR handles[4] = {0};
    for (unsigned n = 0; n < 3; n++) {
        expected_device = n == 2 ? b : a;
        expected_info = &create; expected_output = &handles[n]; outcome = VK_SUCCESS;
        unsigned before = forwarded;
        assert(create_fn(expected_device, &create, &allocator, &handles[n]) == outcome);
        assert(forwarded == before + 1 && swapchain_device(handles[n]) == expected_device);
    }
    expected_device = a; expected_swapchain = handles[0];
    VkResult sequence1[] = {VK_SUCCESS, VK_SUCCESS, VK_SUBOPTIMAL_KHR, VK_SUBOPTIMAL_KHR,
                           VK_SUCCESS, VK_ERROR_OUT_OF_DATE_KHR, VK_ERROR_OUT_OF_DATE_KHR, VK_TIMEOUT};
    for (unsigned n = 0; n < sizeof(sequence1) / sizeof(*sequence1); n++) {
        outcome = sequence1[n]; uint32_t index = 0xabcdef; expected_output = &index;
        unsigned before = forwarded;
        assert(acquire_fn(a, handles[0], 123456, (VkSemaphore)(uintptr_t)0x500,
                          (VkFence)(uintptr_t)0x600, &index) == outcome);
        assert(forwarded == before + 1);
        assert(index == ((outcome == VK_SUCCESS || outcome == VK_SUBOPTIMAL_KHR) ? 3u : 0xabcdef));
    }
    VkAcquireNextImageInfoKHR acquire = {.sType = VK_STRUCTURE_TYPE_ACQUIRE_NEXT_IMAGE_INFO_KHR,
                                        .swapchain = handles[0], .timeout = 123456, .deviceMask = 1};
    VkAcquireNextImageInfoKHR saved_acquire = acquire;
    VkResult sequence2[] = {VK_NOT_READY, VK_NOT_READY, VK_SUCCESS, VK_SUBOPTIMAL_KHR, VK_ERROR_OUT_OF_DATE_KHR};
    for (unsigned n = 0; n < sizeof(sequence2) / sizeof(*sequence2); n++) {
        outcome = sequence2[n]; uint32_t index = 0xabcdef; expected_output = &index; expected_info = &acquire;
        unsigned before = forwarded;
        assert(acquire2_fn(a, &acquire, &index) == outcome && forwarded == before + 1);
        assert(!memcmp(&acquire, &saved_acquire, sizeof(acquire)));
        assert(index == ((outcome == VK_SUCCESS || outcome == VK_SUBOPTIMAL_KHR) ? 4u : 0xabcdef));
    }
    uint32_t indices[2] = {3, 4}; VkResult results[2]; uint64_t ids[2] = {17, 19};
    VkPresentIdKHR id_info = {.sType = VK_STRUCTURE_TYPE_PRESENT_ID_KHR, .swapchainCount = 2, .pPresentIds = ids};
    VkPresentInfoKHR present = {.sType = VK_STRUCTURE_TYPE_PRESENT_INFO_KHR, .pNext = &id_info,
        .swapchainCount = 2, .pSwapchains = handles, .pImageIndices = indices, .pResults = results};
    VkPresentInfoKHR saved_present = present;
    VkResult sequence3[] = {VK_SUCCESS, VK_SUCCESS, VK_SUBOPTIMAL_KHR, VK_SUBOPTIMAL_KHR,
                           VK_ERROR_OUT_OF_DATE_KHR, VK_ERROR_OUT_OF_DATE_KHR, VK_SUCCESS};
    expected_info = &present; expected_queue = (VkQueue)(uintptr_t)0x300;
    for (unsigned n = 0; n < sizeof(sequence3) / sizeof(*sequence3); n++) {
        outcome = sequence3[n]; results[0] = results[1] = VK_ERROR_UNKNOWN;
        unsigned before = forwarded;
        assert(present_fn(expected_queue, &present) == outcome && forwarded == before + 1);
        assert(results[0] == VK_SUCCESS && results[1] == outcome);
        assert(!memcmp(&present, &saved_present, sizeof(present)));
        assert(indices[0] == 3 && indices[1] == 4 && ids[0] == 17 && ids[1] == 19);
    }
    expected_device = b; expected_queue = (VkQueue)(uintptr_t)0x400;
    present.pNext = NULL; present.swapchainCount = 1; present.pSwapchains = &handles[2]; present.pResults = NULL;
    outcome = VK_SUCCESS;
    unsigned before = forwarded;
    assert(present_fn(expected_queue, &present) == outcome && forwarded == before + 1);
    expected_device = a; expected_info = &create; expected_output = &handles[3];
    handles[3] = (VkSwapchainKHR)(uintptr_t)0xabcdef; outcome = VK_ERROR_OUT_OF_DEVICE_MEMORY;
    before = forwarded;
    assert(create_fn(a, &create, &allocator, &handles[3]) == outcome && forwarded == before + 1);
    assert(handles[3] == (VkSwapchainKHR)(uintptr_t)0xabcdef && !swapchain_device(handles[3]));
    create.oldSwapchain = handles[0]; outcome = VK_SUCCESS;
    assert(create_fn(a, &create, &allocator, &handles[3]) == VK_SUCCESS);
    for (unsigned n = 0; n < 4; n++) {
        expected_device = n == 2 ? b : a; expected_swapchain = handles[n]; before = forwarded;
        destroy_fn(expected_device, handles[n], &allocator);
        assert(forwarded == before + 1 && !swapchain_device(handles[n]));
    }
    assert(!swapchains);
    puts("controlled forwarding and unchanged outputs: pass");
    return 0;
}
