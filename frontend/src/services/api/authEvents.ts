
let unauthorizedHandler: (() => void) | null = null;

export function setUnauthorizedHandler(
  handler: (() => void) | null
): void {
  unauthorizedHandler = handler;
}

export function handleUnauthorizedSession(): void {
  unauthorizedHandler?.();
}