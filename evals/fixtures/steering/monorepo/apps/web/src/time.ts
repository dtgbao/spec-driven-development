// The API sends UTC. Show each time in the clinic time zone, never in the zone of the browser.
export const CLINIC_ZONE = "Europe/Berlin";

export function clinicTime(iso: string): string {
  return new Intl.DateTimeFormat("de-DE", { timeZone: CLINIC_ZONE, dateStyle: "short", timeStyle: "short" }).format(new Date(iso));
}
