<script lang="ts">
let { progress, label }: { progress: number; label: string } = $props();

// Only show 100% once all milestones have been answered.
const percent = $derived(
	progress >= 1 ? 100 : Math.min(99, Math.round(progress * 100)),
);
</script>

<div class="flex items-center gap-3 tabular-nums" role="progressbar"
    aria-label={label} aria-valuenow={percent}>
    <div class="h-3 grow rounded-full bg-current/25">
        <div class="h-full rounded-full bg-current" style:width={percent + "%"}></div>
    </div>
    <span>{percent}%</span>
</div>
