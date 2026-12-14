import { redirect } from "@sveltejs/kit";
import type { PageLoad } from "./$types";

// The signed-in pages used to live under /userLand: send old links, such as
// those in invitation emails already sent, to the same page without it.
export const prerender = false;
export const ssr = false;

export const load: PageLoad = ({ params, url }) => {
	redirect(308, `/${params.path}${url.search}`);
};
