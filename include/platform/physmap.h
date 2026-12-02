/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#ifndef __PLATFORM_PHYSMAP_H__
#define __PLATFORM_PHYSMAP_H__

#include <stddef.h>
#include <stdint.h>

void *physmap(const char *descr, uintptr_t phys_addr, size_t len);
void *rphysmap(const char *descr, uintptr_t phys_addr, size_t len);
void *physmap_ro(const char *descr, uintptr_t phys_addr, size_t len);
void *physmap_ro_unaligned(const char *descr, uintptr_t phys_addr, size_t len);
void physunmap(void *virt_addr, size_t len);
void physunmap_unaligned(void *virt_addr, size_t len);

#endif /* __PLATFORM_PHYSMAP_H__ */
