# Minimal Vulkan extent-observation layer protocol

Date: 2026-12-09. Scope: official protocol research for the next authorized
startup capture; this note neither implements the layer nor launches the game.

## Recommended shape

Use an explicit, non-wrapping layer, with instance records, physical-device
associations, and a separate record for **every** logical device. Intercept the
two surface-capabilities entrypoints and swapchain creation; forward each call
once, preserving arguments, outputs and its `VkResult`. These are design
recommendations for this diagnostic, not a claim that the layer has been tested.

## Loader ABI and bootstrap

The authoritative declarations are in
[Khronos `vk_layer.h`](https://github.com/KhronosGroup/Vulkan-Headers/blob/main/include/vulkan/vk_layer.h).
Use the official headers rather than reconstructing structure layouts.
`CURRENT_LOADER_LAYER_INTERFACE_VERSION` is 2. Exact negotiation signature:

```c
VKAPI_ATTR VkResult VKAPI_CALL
vkNegotiateLoaderLayerInterfaceVersion(VkNegotiateLayerInterface *pVersionStruct);
```

The negotiation structure's field order is `sType`, `pNext`,
`loaderLayerInterfaceVersion`, `pfnGetInstanceProcAddr`, `pfnGetDeviceProcAddr`,
`pfnGetPhysicalDeviceProcAddr`. Instance links carry next GIPA and next GPDPA;
device links carry next GIPA and next GDPA. Both link types start with `pNext`.
These are distinct types; do not substitute one for the other.

For an ABI-2-only diagnostic, validate the negotiation structure, reject a
proposed version below 2, otherwise return version 2 and the three local GPA
callbacks. Export negotiation with default visibility; local callbacks may have
private names. Negotiation never calls downstream. The loader obtains GPA
callbacks directly from the returned structure.
[Negotiation rules](https://github.com/KhronosGroup/Vulkan-Loader/blob/main/docs/LoaderLayerInterface.md#layer-version-negotiation),
[current loader implementation](https://github.com/KhronosGroup/Vulkan-Loader/blob/main/loader/loader.c).

Walk each creation `pNext` chain, selecting the corresponding
`VK_STRUCTURE_TYPE_LOADER_INSTANCE_CREATE_INFO` or
`VK_STRUCTURE_TYPE_LOADER_DEVICE_CREATE_INFO` **and** `function == VK_LAYER_LINK_INFO`.
Save that link's GPA pointers, advance `u.pLayerInfo` to its `pNext`, then call
downstream. Instance creation resolves next GIPA with `NULL,"vkCreateInstance"`;
device creation resolves it with the owning **VkInstance**, `"vkCreateDevice"`.
Only successful creation publishes a record. The loader's test layer explicitly
labels the NULL-instance device-creation query as buggy, and stores each
device's GDPA independently.
[Khronos test implementation, creation and destruction](https://github.com/KhronosGroup/Vulkan-Loader/blob/main/tests/framework/layer/test_layer.cpp).

## Handle association and lifecycle

Recommended map: `VkInstance -> {nextGIPA,nextGPDPA,instance functions}`;
`VkPhysicalDevice -> owning instance`; `VkDevice -> {owner,nextGDPA,device functions}`.
Map actual handles seen at this layer's position in the chain. Do not cast a
physical-device handle to an instance, equate their pointer values, or share a
single mutable device-function table.

Populate physical associations from successful or `VK_INCOMPLETE` calls to
[`vkEnumeratePhysicalDevices`](https://docs.vulkan.org/refpages/latest/refpages/source/vkEnumeratePhysicalDevices.html)
when the output array exists: the returned count specifies the handles written.
Also intercept both
[`vkEnumeratePhysicalDeviceGroups` and its KHR alias](https://docs.vulkan.org/refpages/latest/refpages/source/vkEnumeratePhysicalDeviceGroups.html),
recording every returned group's `physicalDevices` entries. This proposed
scheme avoids dereferencing opaque handles or depending on C aliasing tricks.

For the expected one-instance/multiple-device capture, this also makes extra
instance creation safe rather than silently rebinding the singleton. Protect
map operations, copy needed function pointers while locked, and release the
lock before downstream calls. Retain records until their downstream destroy
returns; remove the destroyed instance's physical associations. Allocate device
records before downstream creation, or destroy a successfully created object
before returning an allocation error. Never overwrite a valid downstream
result merely because logging failed. These are implementation recommendations.

## GPA forwarding and optional GPDPA

For a valid instance, forward any non-intercepted name to that instance's next
GIPA. Return local measurement wrappers only when downstream supplies the
corresponding command. Respect extension availability and NULL-instance global
queries; explicitly expose the bootstrap callbacks required by the loader.
[`vkGetInstanceProcAddr` contract](https://docs.vulkan.org/refpages/latest/refpages/source/vkGetInstanceProcAddr.html).

For a device, forward non-intercepted names to **that device's** next GDPA.
Only device-dispatch commands belong here; physical-device surface queries do
not. A disabled extension command must remain NULL; test the downstream result
before substituting a local swapchain wrapper. Device-specific pointers may
only be used with that device or its children.
[`vkGetDeviceProcAddr` contract](https://docs.vulkan.org/refpages/latest/refpages/source/vkGetDeviceProcAddr.html).

GPDPA has type `PFN_GetPhysicalDeviceProcAddr`: return type
`PFN_vkVoidFunction`, arguments `(VkInstance, const char*)`, Vulkan calling
convention. It returns local physical-device extension intercepts, NULL for
known non-physical commands, and next **GPDPA** for unknown names. If no next
GPDPA exists, unknown names return NULL; never broadly fall back to next GIPA.
Such a fallback could misclassify a logical-device command as a physical one.
Supply this callback in negotiation and through GIPA under
`"vk_layerGetPhysicalDeviceProcAddr"`.
[Physical-device extension protocol](https://github.com/KhronosGroup/Vulkan-Loader/blob/main/docs/LoaderLayerInterface.md#layer-unknown-physical-device-extensions).

## Measurement signatures and meaning

Use these exact signatures with the official header's calling-convention macros:

```c
VkResult VKAPI_CALL vkGetPhysicalDeviceSurfaceCapabilitiesKHR(
    VkPhysicalDevice physicalDevice, VkSurfaceKHR surface,
    VkSurfaceCapabilitiesKHR *pSurfaceCapabilities);
```

Log the result and, on success, `currentExtent`, `minImageExtent`, and
`maxImageExtent` after the actual downstream call.
[Official command](https://docs.vulkan.org/refpages/latest/refpages/source/vkGetPhysicalDeviceSurfaceCapabilitiesKHR.html).
The pair `UINT32_MAX,UINT32_MAX` is a sentinel, not a measured window size.
[Extent meaning](https://docs.vulkan.org/refpages/latest/refpages/source/VkSurfaceCapabilitiesKHR.html).

```c
VkResult VKAPI_CALL vkGetPhysicalDeviceSurfaceCapabilities2KHR(
    VkPhysicalDevice physicalDevice,
    const VkPhysicalDeviceSurfaceInfo2KHR *pSurfaceInfo,
    VkSurfaceCapabilities2KHR *pSurfaceCapabilities);
```

Preserve both `pNext` chains; log the nested `surfaceCapabilities` extent fields
on success. Do not implement this by substituting the older query.
[Official extended command](https://docs.vulkan.org/refpages/latest/refpages/source/vkGetPhysicalDeviceSurfaceCapabilities2KHR.html).

```c
VkResult VKAPI_CALL vkCreateSwapchainKHR(
    VkDevice device, const VkSwapchainCreateInfoKHR *pCreateInfo,
    const VkAllocationCallbacks *pAllocator, VkSwapchainKHR *pSwapchain);
```

Log the requested `imageExtent` and downstream result. A successful result
associates the presentable images with that extent; failure does not establish
an effective allocation. Keep surface/device identity and monotonic timing to
correlate with SDL, without inserting additional Vulkan queries.
[Official swapchain command](https://docs.vulkan.org/refpages/latest/refpages/source/vkCreateSwapchainKHR.html).

## Explicit manifest and launch environment

A minimal manifest can use `file_format_version: "1.1.0"` and one `layer`
object containing `name: "VK_LAYER_LDF_extent_probe"`, `type: "GLOBAL"`,
`library_path` (absolute `.so` path), `api_version`, `implementation_version`,
and `description`. No `functions` remapping is needed for the standard exported
negotiation name. No new instance/device extensions are advertised.
[Manifest format](https://github.com/KhronosGroup/Vulkan-Loader/blob/main/docs/LoaderLayerInterface.md#layer-manifest-file-format).

`VK_ADD_LAYER_PATH` prepends manifest search directories while preserving
system discovery. `VK_LAYER_PATH` replaces explicit-layer search paths and,
when present, makes `VK_ADD_LAYER_PATH` ineffective. Neither variable enables
the layer; preserve existing environment entries when constructing the launch.
[Loader environment reference](https://github.com/KhronosGroup/Vulkan-Loader/blob/main/docs/LoaderInterfaceArchitecture.md#table-of-debug-environment-variables),
[Linux discovery precedence](https://github.com/KhronosGroup/Vulkan-Loader/blob/main/docs/LoaderLayerInterface.md#linux-layer-discovery).

Recommended launch construction: if `VK_LAYER_PATH` is already present,
prepend the private manifest directory to it; otherwise prepend the directory
to `VK_ADD_LAYER_PATH`. Prepend the new layer name to `VK_INSTANCE_LAYERS`
without dropping existing names. Linux uses `:`; the first explicit layer name
is nearest the application. Implicit layers have their own ordering.
[Application layer activation and ordering](https://github.com/KhronosGroup/Vulkan-Loader/blob/main/docs/LoaderApplicationInterface.md#forcing-layers-to-be-enabled-on-windows-linux-and-macos).

## Interpretation boundary

These observations distinguish a surface query returning a transient 1403
height from a swapchain request choosing that height. They do not alone trace
Source 2's internal descriptor clamp, image viewport, or later update branch.
The user-confirmed black-band/misaligned-click association remains applicable;
it establishes no numerical click displacement or cause.
