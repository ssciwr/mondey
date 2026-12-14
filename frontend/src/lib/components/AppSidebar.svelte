<script lang="ts">
import {
	AdjustmentsVerticalOutline,
	ArrowRightToBracketOutline,
	AtomOutline,
	CogSolid,
	GridPlusSolid,
	ProfileCardSolid,
	SunOutline,
} from "flowbite-svelte-icons";
import { i18n } from "#lib/i18n.svelte.ts";

import { goto } from "$app/navigation";
import { Sidebar, SidebarGroup, SidebarItem, Tooltip } from "flowbite-svelte";
import DarkModeChooser from "#lib/components/DarkModeChooser.svelte";
import LocaleSidebarDropdown from "#lib/components/LocaleSidebarDropdown.svelte";
import { alertStore } from "#lib/stores/alertStore.svelte.ts";
import { user } from "#lib/stores/userStore.svelte.ts";
import { translationIds } from "#lib/translations.ts";
import { childrenPath, userDataPath } from "#lib/userData.ts";
</script>

<Sidebar disableBreakpoints position="static">
        <SidebarGroup class="space-y-2 mt-10">
            {#if user.isTestAccount}
                <SidebarItem label={i18n.tr.login.demoAccount || translationIds.login.demoAccount} spanClass="ms-3 font-bold"/>
            {:else}
                <SidebarItem label={user.data?.email} spanClass="ms-3 font-bold truncate"/>
                <Tooltip placement="top">{user.data?.email}</Tooltip>
            {/if}
            <SidebarItem label = {i18n.tr.userData.label} href={userDataPath}>
                {#snippet icon()}
                    <ProfileCardSolid size="lg" />
                {/snippet}
            </SidebarItem>

            <SidebarItem label = {i18n.tr.childData.overviewLabel} href={childrenPath}>
                {#snippet icon()}
                    <GridPlusSolid size="lg" />
                {/snippet}
            </SidebarItem>

            {#if user.data?.is_superuser}
                <SidebarItem label = {i18n.tr.admin.label} href="/admin">
                    {#snippet icon()}
                        <CogSolid size="lg" />
                    {/snippet}
                </SidebarItem>
            {/if}

            {#if user.data?.is_researcher}
                <SidebarItem label = {i18n.tr.researcher.label} href="/research">
                    {#snippet icon()}
                        <AtomOutline size="lg" />
                    {/snippet}
                </SidebarItem>
            {/if}

        </SidebarGroup>
        <SidebarGroup border borderClass="space-y-2 pt-4 mt-4 border-t border-gray-200 dark:border-gray-700">
            <SidebarItem label = {i18n.tr.userData.settingsLabel} href="/settings">
                {#snippet icon()}
                    <AdjustmentsVerticalOutline size="lg" />
                {/snippet}
            </SidebarItem>
            <SidebarItem>
                {#snippet icon()}
                    <SunOutline />
                {/snippet}
                {#snippet subtext()}
                    <DarkModeChooser />
                {/snippet}
            </SidebarItem>


            <SidebarItem label = {i18n.tr.login.profileButtonLabelLogout} aClass="cursor-pointer" onclick = {async () => {
                    const response = await user.logout();
                    if (response.error) {
                       alertStore.showAlert(
                        i18n.tr.login.alertMessageTitle,
                        "",
                        true,
                        true
                    );
                    } else {
                        user.data = null;
                        goto(`/`);
                    }
                }}>
                {#snippet icon()}
                    <ArrowRightToBracketOutline size="lg" />
                {/snippet}
            </SidebarItem>
            <LocaleSidebarDropdown />
        </SidebarGroup>
</Sidebar>
