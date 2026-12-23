/** ৳ amounts, sqft, Bengali digits, dates — filled in I0 */
export function formatMoney(amount: number, _lang: "en" | "bn" = "en"): string {
  return `৳${amount.toLocaleString("en-BD")}`;
}

export function formatSqft(n: number): string {
  return `${n} sqft`;
}

export function formatDate(iso: string): string {
  return iso.slice(0, 10);
}

/** Compact rent for map pins, e.g. ৳25k. */
export function formatMoneyShort(amount: number): string {
  return amount >= 1000 ? `৳${Number((amount / 1000).toFixed(1))}k` : `৳${amount}`;
}
