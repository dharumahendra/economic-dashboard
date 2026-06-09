import { formatInTimeZone } from "date-fns-tz";
import { format } from "date-fns";

const WIB_TIMEZONE = "Asia/Jakarta";

export function toWIB(date: Date | string): Date {
  const utcDate = typeof date === "string" ? new Date(date) : date;
  return new Date(utcDate.toLocaleString("en-US", { timeZone: WIB_TIMEZONE }));
}

export function formatWIB(
  date: Date | string,
  formatstr: string = "yyyy-MM-dd HH:mm:ss",
): string {
  const utcDate = typeof date === "string" ? new Date(date) : date;
  return formatInTimeZone(utcDate, WIB_TIMEZONE, formatstr);
}

export function nowWIB(): Date {
  return toWIB(new Date());
}
export function formatDateWIB(date: Date | string): string {
  return formatWIB(date, "dd MM yyyy, HH:mm WIB");
}
