const backup = 'https://selected-ethic.hanso-lee.workers.dev';
const domain = 'selectedethic.com';
let cachedUntil = 0;
let retryAfter = 0;

function unavailable(reason) {
  retryAfter = Date.now() + 10000;
  cachedUntil = 0;
  console.warn('Domain check:', reason);
  return false;
}

async function registered(env) {
  if (Date.now() < retryAfter) return false;
  const account = env.REGISTRAR_ACCOUNT_ID?.trim();
  const token = env.REGISTRAR_TOKEN?.trim();
  if (!token) return unavailable('missing token');
  if (!/^[a-f0-9]{32}$/i.test(account || '')) return unavailable('invalid account configuration');
  if (Date.now() < cachedUntil) return true;

  const url = 'https://api.cloudflare.com/client/v4/accounts/' + account +
    '/registrar/registrations/' + domain;
  // Reject 3xx via response.ok without forwarding credentials on older runtimes.
  const response = await fetch(url, {
    headers: { Authorization: 'Bearer ' + token },
    redirect: 'manual', signal: AbortSignal.timeout(3000)
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const code = body?.errors?.[0]?.code;
    return unavailable('Registrar HTTP ' + response.status + (Number.isInteger(code) ? ' code ' + code : ''));
  }
  const {success, result} = await response.json();
  if (success !== true) return unavailable('API unsuccessful');
  if (result?.domain_name !== domain) return unavailable('registration name mismatch');
  if (result.status !== 'active') return unavailable('registration not active');
  // Recheck within one minute, never past expiry. Leave time for navigation.
  if (typeof result.expires_at !== 'string') return unavailable('missing expiry');
  const until = Math.min(Date.now() + 60000, Date.parse(result.expires_at) - 10000);
  if (!(until > Date.now())) return unavailable('expired or missing expiry');
  cachedUntil = until;
  return true;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname !== '/api/domain-status') return env.ASSETS.fetch(request);
    if (url.origin !== backup || request.method !== 'GET') {
      return new Response(null, {status: 404});
    }
    let active = false;
    try {
      active = await registered(env);
    } catch (error) {
      unavailable(error?.name === 'TimeoutError' ? 'timeout' : 'fetch or response error');
      // Never redirect when the registrar cannot confirm ownership.
    }
    return Response.json({active}, {headers: {'Cache-Control': 'no-store'}});
  }
};
