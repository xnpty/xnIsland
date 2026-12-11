#include <mach-o/dyld.h>
#include <stdatomic.h>
#include <stdint.h>
#include <string.h>

/* TupleView discovers its children through the View protocol at runtime.
 * Give the four retired children EmptyView's rendering witnesses. Their
 * real metadata and value witnesses still own and destroy their storage.
 */
extern const char view_protocol[] __asm("_$s7SwiftUI4ViewMp");
extern const char empty_view_witness[] __asm("_$s7SwiftUI9EmptyViewVAA0D0AAWP");
extern const void *swift_conformsToProtocol(const void *, const void *);
extern const void *swift_conformsToProtocol2(const void *, const void *);

static _Atomic(uintptr_t) app_base;

void XNConfigureViewCleanup(const void *base) {
    atomic_store_explicit(&app_base, (uintptr_t)base, memory_order_release);
}

static int hidden_child(const void *type) {
    uintptr_t base = atomic_load_explicit(&app_base, memory_order_acquire);
    if (!base || !type) return 0;
#if defined(__arm64__)
    static const uintptr_t license_types[] = {0x86f6a8, 0x86f6b0, 0x86f6b8};
    const uintptr_t update_tuple_cache = 0x86f568;
#elif defined(__x86_64__)
    static const uintptr_t license_types[] = {0x8e1598, 0x8e15a0, 0x8e15a8};
    const uintptr_t update_tuple_cache = 0x8e1458;
#else
#error Unsupported architecture
#endif
    for (unsigned i = 0; i < sizeof(license_types) / sizeof(license_types[0]); ++i) {
        if (*(const void **)(base + license_types[i]) == type) return 1;
    }
    const uintptr_t *tuple = *(const uintptr_t **)(base + update_tuple_cache);
    /* Tuple metadata: kind, element count, labels, then (type, offset). */
    return tuple && tuple[0] == 0x301 && tuple[1] == 5 && (const void *)tuple[11] == type;
}

const void *XNViewWitness(const void *type, const void *protocol) {
    return protocol == (const void *)view_protocol && hidden_child(type)
        ? empty_view_witness : NULL;
}

static const void *xn_conforms(const void *type, const void *protocol) {
    const void *replacement = XNViewWitness(type, protocol);
    return replacement ? replacement : swift_conformsToProtocol(type, protocol);
}

static const void *xn_conforms2(const void *type, const void *protocol) {
    const void *replacement = XNViewWitness(type, protocol);
    return replacement ? replacement : swift_conformsToProtocol2(type, protocol);
}

__attribute__((used, section("__DATA,__interpose")))
static const struct { const void *replacement; const void *original; } bindings[] = {
    {xn_conforms, swift_conformsToProtocol},
    {xn_conforms2, swift_conformsToProtocol2},
};

static void added_image(const struct mach_header *header, intptr_t slide) {
    (void)slide;
    for (uint32_t i = 0; i < _dyld_image_count(); ++i) {
        if (_dyld_get_image_header(i) != header) continue;
        const char *name = _dyld_get_image_name(i);
        const char *suffix = "/Contents/MacOS/xnIsland";
        size_t length = name ? strlen(name) : 0;
        size_t suffix_length = strlen(suffix);
        if (length >= suffix_length && !strcmp(name + length - suffix_length, suffix))
            XNConfigureViewCleanup(header);
        break;
    }
}

__attribute__((constructor)) static void install_view_cleanup(void) {
    _dyld_register_func_for_add_image(added_image);
}
