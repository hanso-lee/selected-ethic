const backup = 'https://selected-ethic.hansolee2022.workers.dev';
const domain = 'selectedethic.com';
let cachedUntil = 0;

async function registered(env) {
  const {REGISTRAR_ACCOUNT_ID: account, REGISTRAR_TOKEN: token} = env;
  if (!token || !/^[a-f0-9]{32}$/i.test(account || '')) return false;
  if (Date.now() < cachedUntil) return true;

  const url = 'https://api.cloudflare.com/client/v4/accounts/' + account +
    '/registrar/registrations/' + domain;
  const response = await fetch(url, {
    headers: { Authorization: 'Bearer ' + token },
    redirect: 'error', signal: AbortSignal.timeout(2500), cache: 'no-store'
  });
  if (!response.ok) return false;
  const {success, result} = await response.json();
  if (success !== true || result?.domain_name !== domain || result.status !== 'active') return false;
  // Recheck within one minute, never past expiry. Leave time for navigation.
  const until = Math.min(Date.now() + 60000, Date.parse(result.expires_at) - 10000);
  if (!(until > Date.now())) return false;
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
    } catch {
      // Never redirect when the registrar cannot confirm ownership.
    }
    return Response.json({active}, {headers: {'Cache-Control': 'no-store'}});
  }
};
