export function canOpenPage(pathname: string, isSignedIn: boolean): boolean {
  return isSignedIn || pathname === "/" || pathname === "/terms";
}
