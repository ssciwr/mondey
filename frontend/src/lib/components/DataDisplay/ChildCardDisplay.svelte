<svelte:options runes={true}/>
<script lang="ts">
import { goto } from "$app/navigation";
import CardDisplay from "#lib/components/DataDisplay/CardDisplay.svelte";
import Progress from "#lib/components/DataDisplay/Progress.svelte";
import TimeRemaining from "#lib/components/DataDisplay/TimeRemaining.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { childPath } from "#lib/navigation.ts";
import { type ChildSummaryWithImage, formatBirthMonth } from "#lib/util.ts";

let { child }: { child: ChildSummaryWithImage } = $props();

function onclick() {
	goto(childPath(child.id));
}
</script>

<CardDisplay title={child.name} text={formatBirthMonth(child.birth_year, child.birth_month, i18n.locale)} color={child.color} image={child.image} {onclick}>
    {#if child.active_answer_session}
        {#if child.session_remaining_seconds > 0}
            <Progress progress={child.session_progress} label={child.name ?? ""} />
            <TimeRemaining secondsRemaining={child.session_remaining_seconds}/>
        {/if}
    {/if}
</CardDisplay>
