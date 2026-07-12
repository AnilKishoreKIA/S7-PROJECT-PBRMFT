const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

function getDevApiBaseUrls() {
  const proxyTarget = import.meta.env.VITE_API_PROXY_TARGET?.trim().replace(/\/$/, "");
  const urls = [""];

  if (proxyTarget) {
    urls.push(proxyTarget);
  }

  return [...new Set(urls)];
}

export function getApiBaseUrls() {
  const configuredBaseUrl = API_BASE_URL.trim().replace(/\/$/, "");

  if (configuredBaseUrl) {
    return [configuredBaseUrl];
  }

  if (import.meta.env.DEV) {
    return getDevApiBaseUrls();
  }

  return [""];
}

export async function apiFetch(path, options = {}) {
  const baseUrls = getApiBaseUrls();
  let lastResponse = null;

  for (const baseUrl of baseUrls) {
    try {
      const response = await fetch(`${baseUrl}${path}`, options);
      lastResponse = response;

      if (response.ok || response.status < 500) {
        return response;
      }

      if (import.meta.env.DEV && !API_BASE_URL) {
        const body = await response.clone().text().catch(() => "");
        const isProxyFailure =
          response.status === 502
          || body.includes("http proxy error")
          || body.includes("ECONNREFUSED");

        if (isProxyFailure && baseUrl === "" && baseUrls.length > 1) {
          continue;
        }
      }

      return response;
    } catch {
      // Network error: try the next local backend URL before reporting a connection error.
    }
  }

  if (lastResponse) {
    if (import.meta.env.DEV && lastResponse.status >= 500 && !API_BASE_URL) {
      const body = await lastResponse.clone().text().catch(() => "");

      if (body.includes("http proxy error") || body.includes("ECONNREFUSED")) {
        throw new Error("Unable to connect to the server. Start both apps with: npm run dev");
      }
    }

    return lastResponse;
  }

  throw new Error("Unable to connect to the server. Start both apps with: npm run dev");
}
