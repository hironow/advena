export function listedStatuses(): string[] {
  return ["created", "skipped"];
}

export function isNoItemsDay(status: string): boolean {
  return status === "skipped";
}
