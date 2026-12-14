<svelte:options runes={true}/>

<script lang="ts">
import { goto } from "$app/navigation";
import { page } from "$app/state";
import { TabItem, Tabs } from "flowbite-svelte";
import {
	BadgeCheckOutline,
	CalendarMonthSolid,
	ClipboardListOutline,
	DatabaseOutline,
	FileOutline,
	LanguageOutline,
	PersonChalkboardOutline,
	ScaleBalancedOutline,
	UsersOutline,
} from "flowbite-svelte-icons";
import { onMount } from "svelte";
import { MediaQuery } from "svelte/reactivity";
import AdminDocuments from "#lib/components/Admin/AdminDocuments.svelte";
import AnswerSessionData from "#lib/components/Admin/AnswerSessionData.svelte";
import CalendarEvents from "#lib/components/Admin/CalendarEvents.svelte";
import DeactivateFeedback from "#lib/components/Admin/DeactivateFeedback.svelte";
import Languages from "#lib/components/Admin/Languages.svelte";
import MilestoneExpectedAges from "#lib/components/Admin/MilestoneExpectedAges.svelte";
import MilestoneGroups from "#lib/components/Admin/MilestoneGroups.svelte";
import Questions from "#lib/components/Admin/Questions.svelte";
import Translations from "#lib/components/Admin/Translations.svelte";
import Users from "#lib/components/Admin/Users.svelte";
import { i18n } from "#lib/i18n.svelte.ts";
import { milestoneGroups } from "#lib/stores/adminStore.svelte.ts";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";
import { user } from "#lib/stores/userStore.svelte.ts";

const compact = new MediaQuery("(width < 64rem)");
const tabs = [
	{ key: "milestones", label: "milestones", icon: BadgeCheckOutline },
	{ key: "expected-ages", label: "expectedAge", icon: ScaleBalancedOutline },
	{ key: "documents", label: "adminDocuments", icon: FileOutline },
	{ key: "users", label: "users", icon: UsersOutline },
	{ key: "events", label: "calendarEvents", icon: CalendarMonthSolid },
	{ key: "user-questions", label: "userQuestions", icon: ClipboardListOutline },
	{
		key: "child-questions",
		label: "childQuestions",
		icon: ClipboardListOutline,
	},
	{ key: "data", label: "data", icon: DatabaseOutline },
	{ key: "translations", label: "translations", icon: LanguageOutline },
	{ key: "languages", label: "languages", icon: LanguageOutline },
	{
		key: "feedback",
		label: "feedbackConfiguration",
		icon: PersonChalkboardOutline,
	},
] as const;
const activeTab = $derived(
	tabs.find(({ key }) => key === page.url.searchParams.get("tab")) ?? tabs[0],
);

// Each tab has its own URL, without the other tabs' filters.
function selectTab(tab: string) {
	if (tab === activeTab.key) return;
	const { pathname } = page.url;
	const path = tab === "milestones" ? pathname : `${pathname}?tab=${tab}`;
	void goto(path, { reset: false });
}

onMount(async () => {
	try {
		await user.load();
		await milestoneGroups.refresh();
	} catch (error) {
		alertStore.showAlert(
			error instanceof Error ? error.message : String(error),
			"",
			true,
			true,
		);
	}
});
</script>

{#if compact.current}
    <select
        class="mb-4 w-full rounded-lg border-gray-300 bg-white text-gray-900 dark:border-gray-600 dark:bg-gray-800 dark:text-white"
        aria-label={i18n.tr.admin.label}
        value={activeTab.key}
        onchange={(event) => selectTab(event.currentTarget.value)}
    >
        {#each tabs as { key, label }}
            <option value={key}>{i18n.tr.admin[label]}</option>
        {/each}
    </select>
{/if}
<Tabs tabStyle="underline" class="max-lg:hidden" classes={{ divider: "max-lg:hidden", content: "max-sm:p-2" }}>
    {#each tabs as { key, label, icon: Icon } (key)}
        <TabItem open={key === activeTab.key} onclick={() => selectTab(key)}>
            {#snippet titleSlot()}
                <span class="flex items-center gap-2">
                    <Icon size="md" />
                    {i18n.tr.admin[label]}
                </span>
            {/snippet}
            {#if key === "milestones"}
                <MilestoneGroups/>
            {:else if key === "expected-ages"}
                <MilestoneExpectedAges/>
            {:else if key === "documents"}
                <AdminDocuments/>
            {:else if key === "users"}
                <Users/>
            {:else if key === "events"}
                <CalendarEvents/>
            {:else if key === "user-questions"}
                <Questions kind={"user"}/>
            {:else if key === "child-questions"}
                <Questions kind={"child"}/>
            {:else if key === "data"}
                <AnswerSessionData />
            {:else if key === "translations"}
                <Translations/>
            {:else if key === "languages"}
                <Languages/>
            {:else if key === "feedback"}
                <DeactivateFeedback/>
            {/if}
        </TabItem>
    {/each}
</Tabs>
