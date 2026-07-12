import { apiFetch } from "./apiClient";

export async function getBTCPrice() {
  try {
    const response = await apiFetch("/api/market/btc-price");

    if (!response.ok) {
      // Avoid noisy console errors on transient upstream failures (e.g., Binance outage).
      // Keep returning 0 so the UI can continue operating.
      return 0;
    }

    const data = await response.json();
    return parseFloat(data.price);
  } catch {
    // Swallow network/proxy failures silently to prevent console spam.
    return 0;
  }
}


export function subscribeBTCPrice(onPrice, { pollMs = 3000 } = {}) {
  let closed = false;

  const emit = (price) => {
    const parsed = Number(price);
    if (!closed && Number.isFinite(parsed) && parsed > 0) {
      onPrice(parsed);
    }
  };

  const pollPrice = async () => {
    if (closed) {
      return;
    }

    const price = await getBTCPrice();
    emit(price);
  };

  pollPrice();
  const intervalId = window.setInterval(pollPrice, pollMs);

  return () => {
    closed = true;
    window.clearInterval(intervalId);
  };
}
