export type RatesResponse = {
  base: string;
  rates: Record<string, number>;
  timestamp: number; // seconds since epoch
};

// Free endpoints that don't require an API key can be flaky.
// We'll try a couple and fall back to static rates.
async function fetchFromFrankfurter(base: string): Promise<RatesResponse> {
  const res = await fetch(`https://api.frankfurter.app/latest?from=${encodeURIComponent(base)}`);
  if (!res.ok) throw new Error('frankfurter failed');
  const json = await res.json();
  // frankfurter returns { amount, base, date, rates }
  return {
    base: json.base,
    rates: json.rates,
    timestamp: Math.floor(Date.now() / 1000),
  };
}

async function fetchFromExchangerateHost(base: string): Promise<RatesResponse> {
  const res = await fetch(`https://api.exchangerate.host/latest?base=${encodeURIComponent(base)}`);
  if (!res.ok) throw new Error('exchangerate.host failed');
  const json = await res.json();
  return {
    base: json.base,
    rates: json.rates,
    timestamp: json.timestamp ?? Math.floor(Date.now() / 1000),
  };
}

export async function fetchExchangeRates(base: string): Promise<RatesResponse> {
  try {
    return await fetchFromFrankfurter(base);
  } catch (_) {
    try {
      return await fetchFromExchangerateHost(base);
    } catch (__){
      return { base, rates: getDefaultRates(base), timestamp: Math.floor(Date.now() / 1000) };
    }
  }
}

// Default rates relative to USD at some point in time; not exact
const DEFAULT_USD_RATES: Record<string, number> = {
  USD: 1,
  EUR: 0.92,
  GBP: 0.78,
  JPY: 156,
  AUD: 1.53,
  CAD: 1.37,
  CHF: 0.90,
  CNY: 7.28,
  INR: 83.2,
};

export function getDefaultRates(base: string): Record<string, number> {
  if (base === 'USD') return { ...DEFAULT_USD_RATES };
  // Convert the table to the requested base
  const basePerUSD = 1 / (DEFAULT_USD_RATES[base] ?? 1);
  const result: Record<string, number> = {};
  for (const [code, perUSD] of Object.entries(DEFAULT_USD_RATES)) {
    result[code] = perUSD * basePerUSD;
  }
  return result;
}
