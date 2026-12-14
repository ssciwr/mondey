export const userDataPath = "/userLand/dataInput";
export const childrenPath = "/userLand/children";

/** The intended path if it stays on this site, otherwise the children page. */
export function safeIntendedPath(
	path: string | null,
	currentUrl: Pick<URL, "href" | "origin">,
): string {
	if (path && path !== "/") {
		try {
			const destination = new URL(path, currentUrl.href);
			if (
				destination.origin === currentUrl.origin &&
				!destination.pathname.startsWith("//")
			) {
				return `${destination.pathname}${destination.search}${destination.hash}`;
			}
		} catch {
			// Not a valid URL: use the default below.
		}
	}
	return childrenPath;
}

export function userDataCompletionPath(intendedPath: string): string {
	return `${userDataPath}?${new URLSearchParams({ intendedpath: intendedPath })}`;
}
