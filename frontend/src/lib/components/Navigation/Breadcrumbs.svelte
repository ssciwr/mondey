<script lang="ts">
import { ArrowLeftOutline, ChevronRightOutline } from "flowbite-svelte-icons";

let { data }: { data: { label?: string; href?: string }[] } = $props();
</script>

<nav class="rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-sm dark:border-gray-700 dark:bg-gray-800">
    <ol class="flex items-center gap-2 lg:flex-wrap">
        {#each data as item, index}
            {@const current = index === data.length - 1}
            {@const parent = index === data.length - 2}
            <li class="flex min-w-0 items-center gap-2 {current ? 'font-semibold text-gray-900 dark:text-white' : 'text-primary-800 dark:text-primary-300'} {parent ? 'max-lg:max-w-[55%] max-lg:shrink-0' : current ? '' : 'max-lg:hidden'}">
                {#if index > 0}
                    <ChevronRightOutline size="xs" class="shrink-0 text-gray-500 {current ? '' : 'max-lg:hidden'}" />
                {/if}
                {#if item.href}
                    <a href={item.href} aria-current={current ? 'page' : undefined}
                       class="flex min-h-8 min-w-0 items-center gap-2 hover:underline" title={item.label}>
                        {#if parent}<ArrowLeftOutline size="sm" class="shrink-0 lg:hidden" />{/if}
                        <span class="truncate">{item.label}</span>
                    </a>
                {:else}
                    <span class="truncate" aria-current="page" title={item.label}>{item.label}</span>
                {/if}
            </li>
        {/each}
    </ol>
</nav>
