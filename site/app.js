void preferOfficialDomain();
const root = document.documentElement;
function trackPromptCopy(text) {
  if (!text.includes('https://github.com/hanso-lee/selected-ethic/blob/main/uidc/SKILL.md')) return;
  const language = /[가-힣]/.test(text) ? 'ko' : 'en';
  try {
    if (typeof window.gtag === 'function') {
      window.gtag('event', `copy_prompt_${language}`, { prompt_language: language });
    }
  } catch { /* Analytics must never interrupt copying. */ }
}
async function copyCode(text) {
  try {
    await navigator.clipboard.writeText(text);
    return;
  } catch {
    const field = document.createElement('textarea');
    field.value = text;
    field.style.cssText = 'position:fixed;top:0;left:-9999px;opacity:0';
    field.setAttribute('readonly', '');
    const previousFocus = document.activeElement;
    document.body.append(field);
    field.select();
    try {
      if (!document.execCommand('copy')) throw new Error('Copy failed');
    } finally {
      field.remove();
      previousFocus?.focus({ preventScroll: true });
    }
  }
}
document.querySelectorAll('.markdown pre > code').forEach(code => {
  const pre = code.parentElement;
  const wrapper = document.createElement('div');
  wrapper.className = 'code-block';
  pre.before(wrapper);
  const toolbar = document.createElement('div');
  toolbar.className = 'code-toolbar';
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'copy-code';
  button.textContent = 'Copy';
  button.setAttribute('aria-label', 'Copy code');
  const status = document.createElement('span');
  status.className = 'copy-status';
  status.setAttribute('role', 'status');
  toolbar.append(status, button);
  wrapper.append(pre, toolbar);
  let reset;
  button.addEventListener('click', async () => {
    clearTimeout(reset);
    button.disabled = true;
    try {
      await copyCode(code.textContent);
      trackPromptCopy(code.textContent);
      button.textContent = 'Copied!';
      status.textContent = 'Copied to clipboard.';
    } catch {
      button.textContent = 'Retry';
      status.textContent = 'Copy failed. Select the code and copy it manually.';
    } finally {
      button.disabled = false;
      reset = setTimeout(() => { button.textContent = 'Copy'; status.textContent = ''; }, 2500);
    }
  });
});
const smaller = document.querySelector('.font-decrease');
const larger = document.querySelector('.font-increase');
let readerStep = 0;
try { const value = Number(localStorage.getItem('readerStep')); if (Number.isInteger(value)) readerStep = Math.max(-2, Math.min(4, value)); } catch {}
function applyReaderSize() {
  root.style.setProperty('--reader-scale', 1 + readerStep * 0.1);
  smaller.disabled = readerStep === -2;
  larger.disabled = readerStep === 4;
}
function resizeReader(delta) {
  readerStep = Math.max(-2, Math.min(4, readerStep + delta));
  applyReaderSize();
  try { localStorage.setItem('readerStep', String(readerStep)); } catch {}
}
smaller.addEventListener('click', () => resizeReader(-1));
larger.addEventListener('click', () => resizeReader(1));
applyReaderSize();
function scrollPage(bottom) {
  window.scrollTo({ top: bottom ? document.documentElement.scrollHeight : 0,
    behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
}
document.querySelector('.scroll-top').addEventListener('click', () => scrollPage(false));
document.querySelector('.scroll-bottom').addEventListener('click', () => scrollPage(true));
const toggle = document.querySelector('.theme-toggle');
const media = matchMedia('(prefers-color-scheme: dark)');
let preference = null;
try { preference = localStorage.getItem('theme'); } catch {}
if (preference !== 'dark' && preference !== 'light') preference = null;
function applyTheme(theme) {
  root.dataset.theme = theme;
  const favicon = document.querySelector('#favicon');
  if (favicon) favicon.href = favicon.dataset[theme];
  toggle.setAttribute('aria-label', theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme');
  toggle.title = toggle.getAttribute('aria-label');
}
applyTheme(preference || (media.matches ? 'dark' : 'light'));
toggle.addEventListener('click', () => {
  preference = root.dataset.theme === 'dark' ? 'light' : 'dark';
  try { localStorage.setItem('theme', preference); } catch {}
  applyTheme(preference);
});
media.addEventListener('change', event => { if (!preference) applyTheme(event.matches ? 'dark' : 'light'); });
const menu = document.querySelector('.menu-toggle');
const sidebar = document.querySelector('.sidebar');
const backdrop = document.querySelector('.backdrop');
const mobile = matchMedia('(max-width: 700px)');
function setDrawer(open, restoreFocus = true) {
  document.body.classList.toggle('drawer-open', mobile.matches && open);
  document.body.classList.toggle('sidebar-collapsed', !mobile.matches && !open);
  menu.setAttribute('aria-expanded', String(open));
  menu.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
  sidebar.inert = !open;
  document.querySelectorAll('main, .header-actions, .brand, .skip').forEach(element => {
    element.inert = mobile.matches && open;
  });
  if (open && mobile.matches) (sidebar.querySelector('[aria-current="page"]') || sidebar.querySelector('a'))?.focus();
  else if (restoreFocus) menu.focus();
}
window.addEventListener('pageshow', event => {
  if (event.persisted && mobile.matches && document.body.classList.contains('drawer-open')) setDrawer(false);
});
menu.addEventListener('click', () => setDrawer(menu.getAttribute('aria-expanded') !== 'true'));
backdrop.addEventListener('click', () => setDrawer(false));
document.addEventListener('keydown', event => {
  if (!document.body.classList.contains('drawer-open')) return;
  if (event.key === 'Escape') { setDrawer(false); return; }
  if (event.key !== 'Tab') return;
  const items = [menu, ...sidebar.querySelectorAll('a')];
  const first = items[0], last = items[items.length - 1];
  if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
  else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
});
mobile.addEventListener('change', () => setDrawer(!mobile.matches, false));
setDrawer(!mobile.matches, false);
const brand = document.querySelector('.brand');
function fitBrand() {
  brand.style.removeProperty('font-size');
  brand.classList.remove('hide-ko');
  if (!mobile.matches) return;
  const available = brand.clientWidth;
  const range = document.createRange();
  range.selectNodeContents(brand);
  if (range.getBoundingClientRect().width > available) brand.classList.add('hide-ko');
  const width = range.getBoundingClientRect().width;
  if (width > available && available > 0) {
    const base = parseFloat(getComputedStyle(brand).fontSize);
    brand.style.fontSize = `${Math.floor(base * available / width * 10) / 10}px`;
  }
}
new ResizeObserver(fitBrand).observe(document.querySelector('.header-start'));
mobile.addEventListener('change', fitBrand);
document.fonts.ready.then(fitBrand);
fitBrand();
async function preferOfficialDomain() {
  if (location.origin !== 'https://selected-ethic.hanso-lee.workers.dev') return;
  const key = 'domainRetryAfter';
  try {
    if (Number(sessionStorage.getItem(key)) > Date.now()) return;
  } catch {}
  const official = 'https://selectedethic.com' + location.pathname;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 4500);
  const options = {signal: controller.signal, cache: 'no-store', redirect: 'error',
    credentials: 'omit', referrerPolicy: 'no-referrer'};
  try {
    const status = await fetch('/api/domain-status', options);
    if (status.ok && (await status.json()).active === true) {
      const page = await fetch(official, {...options, method: 'HEAD'});
      if (page.status === 200 && page.headers.get('X-Selected-Ethic') === 'ready') {
        location.replace(official + location.search + location.hash);
        return;
      }
    }
  } catch {
    // The static document is already usable even if the API is unavailable.
  } finally {
    clearTimeout(timer);
  }
  try { sessionStorage.setItem(key, String(Date.now() + 300000)); } catch {}
}
