<script lang="ts">
import ChildProfile from "#lib/components/ChildProfile.svelte";

let { data } = $props();
</script>

<ChildProfile child={data.child} />
