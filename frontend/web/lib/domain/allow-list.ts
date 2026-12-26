interface SignInAccount {
  provider: string;
  email?: string;
  emailVerified?: boolean;
}

/** domains と emails は、環境変数にあるカンマ区切りの一覧 */
export function isAllowedAccount(account: SignInAccount, domains = "", emails = ""): boolean {
  return (
    account.provider === "google.com" &&
    account.emailVerified === true &&
    account.email !== undefined &&
    isAllowedEmail(account.email, domains, emails)
  );
}

export function isAllowedEmail(email: string, domains = "", emails = ""): boolean {
  const address = email.toLowerCase();
  const at = address.lastIndexOf("@");
  const domain = address.slice(at + 1);
  if (at < 1 || domain === "") return false;

  return (
    listEntries(domains).some((entry) => entry === domain || entry === `@${domain}`) ||
    listEntries(emails).includes(address)
  );
}

function listEntries(list: string): string[] {
  return list.split(",").map((entry) => entry.trim().toLowerCase());
}
