import { isAxiosError } from "axios";

/**
 * Short, log-safe description of an error.
 *
 * Never log a raw AxiosError: its `config.url` holds the full request URL, and the BPS and
 * ExchangeRate-API URLs carry the API key. Logs end up in public CI output once the repo is public.
 */
export function describeError(error: unknown): string {
  if (isAxiosError(error)) {
    const status = error.response?.status;
    return status ? `HTTP ${status}` : (error.code ?? "network error");
  }
  return error instanceof Error ? error.message : String(error);
}
