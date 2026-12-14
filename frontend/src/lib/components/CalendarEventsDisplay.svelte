<svelte:options runes={true} />

<script lang="ts">
import { Card } from "flowbite-svelte";
import { LinkOutline } from "flowbite-svelte-icons";
import { DateTime } from "luxon";
import { getEvents } from "#lib/client/sdk.gen.ts";
import type { CalendarEventRead } from "#lib/client/types.gen.ts";
import AlertMessage from "#lib/components/AlertMessage.svelte";
import { i18n } from "#lib/i18n.svelte.ts";

async function loadCalendarEvents(): Promise<
	Record<number, CalendarEventRead[]>
> {
	const { data, error: apiError } = await getEvents();
	if (apiError || data === undefined) {
		throw new Error(
			`Failed to load calendar events: ${apiError || "Unknown error"}`,
		);
	}

	const sortedEvents = data.sort((a, b) => {
		const dateA = DateTime.fromISO(a.event_date);
		const dateB = DateTime.fromISO(b.event_date);
		return dateA.toMillis() - dateB.toMillis();
	});

	const eventsByYear: Record<number, CalendarEventRead[]> = {};
	sortedEvents.forEach((event) => {
		const year = DateTime.fromISO(event.event_date).year;
		if (!eventsByYear[year]) {
			eventsByYear[year] = [];
		}
		eventsByYear[year].push(event);
	});

	return eventsByYear;
}

function formatDay(isoDateString: string): string {
	return DateTime.fromISO(isoDateString).toFormat("d");
}

function formatMonth(isoDateString: string): string {
	return DateTime.fromISO(isoDateString).setLocale("de").toFormat("MMM");
}

const calendarEventsPromise = loadCalendarEvents();
</script>

<div class="space-y-6">
	<div class="border-b-4 border-primary-600 pb-4 mb-12 text-center">
		<h2 class="text-2xl font-bold text-gray-900 dark:text-white">{i18n.tr.frontpage.upcomingEvents}</h2>
		<p class="max-w-[700px] mx-auto py-4 text-lg font-normal text-gray-700 dark:text-gray-400">{i18n.tr.frontpage.eventsDescription}</p>
	</div>

	{#await calendarEventsPromise}
		<div class="flex justify-center items-center py-12">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
		</div>
	{:then eventsByYear}
		{#if Object.keys(eventsByYear).length === 0}
			<Card class="text-center py-8">
				<p class="text-gray-500 dark:text-gray-300">{i18n.tr.frontpage.noEventsFound}</p>
			</Card>
		{:else}
			{#each Object.entries(eventsByYear).sort(([a], [b]) => Number(a) - Number(b)) as [year, yearEvents]}
				<div class="space-y-4">
					<h3 class="text-3xl font-bold text-gray-800 dark:text-gray-100 pb-4">{year}</h3>

					{#each yearEvents as calendarEvent (calendarEvent.id)}
						<div class="flex gap-4 sm:gap-6 p-4 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg hover:shadow-xs transition-shadow">
							<div class="flex flex-col items-center justify-start min-w-[50px] sm:min-w-[60px]">
								<div class="text-2xl sm:text-3xl font-bold text-gray-900 dark:text-white">
									{formatDay(calendarEvent.event_date)}
								</div>
								<div class="text-xs sm:text-sm text-gray-600 dark:text-gray-300 uppercase">
									{formatMonth(calendarEvent.event_date)}
								</div>
							</div>

							<div class="w-px bg-gray-300 dark:bg-gray-600 self-stretch"></div>

							<div class="flex-1 min-w-0">
								<div class="flex items-start justify-between gap-4">
									<div class="flex-1">
										{#if calendarEvent.title}
											<h3 class="text-xl font-semibold text-gray-900 dark:text-white leading-tight mb-1">
												{calendarEvent.title}
											</h3>
										{/if}

										{#if calendarEvent.description}
											<p class="text-gray-600 dark:text-gray-300 leading-relaxed">
												{calendarEvent.description}
											</p>
										{/if}
									</div>

									{#if calendarEvent.external_link}
										<a
											href={calendarEvent.external_link}
											target="_blank"
											rel="noopener noreferrer"
											class="text-gray-500 hover:text-primary-600 dark:text-gray-300 dark:hover:text-primary-200 transition-colors shrink-0"
											aria-label={i18n.tr.frontpage.openLink}
										>
											<LinkOutline size="sm" />
										</a>
									{/if}
								</div>

								{#if calendarEvent.external_link}
									<div class="mt-3">
										<a
											href={calendarEvent.external_link}
											target="_blank"
											rel="noopener noreferrer"
											class="inline-flex items-center gap-2 text-primary-700 hover:text-primary-800 dark:text-primary-300 dark:hover:text-primary-200 transition-colors text-sm font-medium"
										>
											<LinkOutline size="xs" />
											{i18n.tr.frontpage.openLink}
										</a>
									</div>
								{/if}
							</div>
						</div>
					{/each}
				</div>
			{/each}
		{/if}
	{:catch error}
		<AlertMessage message={`${i18n.tr.frontpage.eventsLoadError}: ${error.message}`} isError={true} />
	{/await}
</div>
