import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatSalary(
  minSalary: number | null,
  maxSalary: number | null,
  currency: string,
  period: string
): string {
  if (period === "unknown" || (minSalary == null && maxSalary == null)) {
    return "Compensation undisclosed";
  }
  const prefix = currency === "INR" ? "₹" : `${currency} `;
  const fmt = (n: number) => n.toLocaleString("en-IN");
  const periodLabel = period === "monthly" ? "/mo" : period === "yearly" ? "/yr" : `/${period}`;
  if (minSalary != null && maxSalary != null && minSalary !== maxSalary) {
    return `${prefix}${fmt(minSalary)} – ${prefix}${fmt(maxSalary)}${periodLabel}`;
  }
  const val = minSalary ?? maxSalary ?? 0;
  return `${prefix}${fmt(val)}${periodLabel}`;
}
