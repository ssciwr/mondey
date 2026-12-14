<svelte:options runes={true}/>
<script lang="ts">
import { Button, Spinner } from "flowbite-svelte";
import { PlusOutline } from "flowbite-svelte-icons";
import { getChildImage, getChildren } from "#lib/client/sdk.gen.ts";
import ChildSharingInbox from "#lib/components/ChildSharingInbox.svelte";
import ChildCardDisplay from "#lib/components/DataDisplay/ChildCardDisplay.svelte";
import GalleryDisplay from "#lib/components/DataDisplay/GalleryDisplay.svelte";
import { displayChildImages } from "#lib/features.ts";
import { i18n } from "#lib/i18n.svelte.ts";
import { newChildPath } from "#lib/navigation.ts";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";
import type { ChildSummaryWithImage } from "#lib/util.ts";

let searchTerm = $state("");

async function setup(): Promise<ChildSummaryWithImage[]> {
	const { data, error } = await getChildren();
	if (error || !data) {
		console.log("Error when retrieving child data");
		alertStore.showAlert(
			i18n.tr.childData.alertMessageTitle,
			i18n.tr.childData.alertMessageRetrieving,
			true,
			true,
		);
		return [];
	}
	const children: ChildSummaryWithImage[] = data;
	if (displayChildImages) {
		for (const child of children) {
			const { data, error } = await getChildImage({
				path: { child_id: child.id },
			});
			if (!error && data) {
				child.image = URL.createObjectURL(data as Blob);
			}
		}
	}
	return children;
}

let promise = $state(setup());
</script>

<ChildSharingInbox onChildrenChanged={() => { promise = setup(); }} />

{#await promise}
    <Spinner/>
    <p>{i18n.tr.userData.loadingMessage}</p>
{:then children}
    <div class="mb-2 flex flex-wrap items-center justify-between gap-3">
        <h1 class="text-2xl font-bold text-gray-800 md:text-3xl dark:text-white">
            {i18n.tr.childData.overviewLabel}
        </h1>
        <Button href={newChildPath} class="gap-1.5 px-3">
            <PlusOutline size="sm" />
            {i18n.tr.childData.newChildHeading}
        </Button>
    </div>
    <p class="text-base text-gray-700 dark:text-gray-300">
        {i18n.tr.childData.overviewSummary}
    </p>
    <GalleryDisplay bind:searchTerm>
        {#each children as child}
            {#if child.name && child.name.toLowerCase().includes(searchTerm.toLowerCase())}
                <ChildCardDisplay {child}/>
            {/if}
        {/each}
    </GalleryDisplay>
{:catch error}
    {alertStore.showAlert(i18n.tr.childData.alertMessageTitle, error.message, true, true)}
{/await}
