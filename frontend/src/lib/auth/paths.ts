/** The current page, as a path to come back to after login or the data form. */
export function currentPath(): string {
	return `${window.location.pathname}${window.location.search}`;
}

export function loginPath(intendedPath: string): string {
	return `/login?${new URLSearchParams({ intendedpath: intendedPath })}`;
}
