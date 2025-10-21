import React, { useEffect, useMemo, useState } from 'react';
import { fetchExchangeRates, getDefaultRates } from './rates';

type CurrencyCode = 'USD' | 'EUR' | 'GBP' | 'JPY' | 'AUD' | 'CAD' | 'CHF' | 'CNY' | 'INR';

const SUPPORTED: CurrencyCode[] = ['USD', 'EUR', 'GBP', 'JPY', 'AUD', 'CAD', 'CHF', 'CNY', 'INR'];

function formatNumber(value: number): string {
  if (Number.isNaN(value) || !Number.isFinite(value)) return '';
  return new Intl.NumberFormat(undefined, { maximumFractionDigits: 4 }).format(value);
}

function parseNumber(input: string): number | null {
  if (input.trim() === '') return null;
  const normalized = input.replace(/,/g, '');
  const value = Number(normalized);
  return Number.isFinite(value) ? value : null;
}

export function App(): JSX.Element {
  const [baseCurrency, setBaseCurrency] = useState<CurrencyCode>('USD');
  const [rates, setRates] = useState<Record<string, number>>(getDefaultRates('USD'));
  const [lastUpdated, setLastUpdated] = useState<string>('');
  const [amounts, setAmounts] = useState<Record<CurrencyCode, string>>({
    USD: '1',
    EUR: '',
    GBP: '',
    JPY: '',
    AUD: '',
    CAD: '',
    CHF: '',
    CNY: '',
    INR: '',
  });

  // Load live rates
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const { base, rates: liveRates, timestamp } = await fetchExchangeRates(baseCurrency);
        if (!cancelled) {
          setRates(liveRates);
          setLastUpdated(new Date(timestamp * 1000).toLocaleString());
        }
      } catch {
        // Keep default rates on failure
        setRates(getDefaultRates(baseCurrency));
        setLastUpdated('offline defaults');
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [baseCurrency]);

  const baseAmount = useMemo(() => {
    const parsed = parseNumber(amounts[baseCurrency]);
    return parsed ?? 0;
  }, [amounts, baseCurrency]);

  const converted: Record<CurrencyCode, number> = useMemo(() => {
    const result = {} as Record<CurrencyCode, number>;
    for (const code of SUPPORTED) {
      if (code === baseCurrency) {
        result[code] = baseAmount;
      } else {
        const rate = rates[code];
        result[code] = baseAmount * (rate ?? 0);
      }
    }
    return result;
  }, [baseAmount, baseCurrency, rates]);

  function handleAmountChange(code: CurrencyCode, input: string): void {
    setAmounts((prev) => ({ ...prev, [code]: input }));
    // When user types in a non-base field, compute base from that input
    if (code !== baseCurrency) {
      const parsed = parseNumber(input);
      if (parsed !== null && rates[code]) {
        const impliedBase = parsed / rates[code];
        setAmounts((prev) => ({ ...prev, [baseCurrency]: String(impliedBase) }));
      }
    }
  }

  function handleSetBase(code: CurrencyCode): void {
    // Rebase amounts so the numeric value for newly selected base remains consistent
    const currentValue = parseNumber(amounts[code]) ?? converted[code] ?? 0;
    const newAmounts: Record<CurrencyCode, string> = { ...amounts };
    newAmounts[code] = String(currentValue);
    setAmounts(newAmounts);
    setBaseCurrency(code);
  }

  return (
    <div className="container">
      <header>
        <h1>Currency Exchange Calculator</h1>
        <div className="meta">
          <span>Base: </span>
          <select value={baseCurrency} onChange={(e) => handleSetBase(e.target.value as CurrencyCode)}>
            {SUPPORTED.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
          <span className="updated">{lastUpdated ? `Updated: ${lastUpdated}` : ''}</span>
        </div>
      </header>

      <div className="grid">
        {SUPPORTED.map((code) => (
          <div className={`card ${code === baseCurrency ? 'active' : ''}`} key={code}>
            <div className="row">
              <label htmlFor={`amt-${code}`} className="code">{code}</label>
              <input
                id={`amt-${code}`}
                inputMode="decimal"
                placeholder="0"
                value={amounts[code] ?? ''}
                onChange={(e) => handleAmountChange(code, e.target.value)}
                onFocus={() => handleSetBase(code)}
              />
            </div>
            <div className="converted">
              {formatNumber(converted[code])}
            </div>
          </div>
        ))}
      </div>

      <footer>
        <small>Rates are indicative and may be delayed.</small>
      </footer>
    </div>
  );
}
