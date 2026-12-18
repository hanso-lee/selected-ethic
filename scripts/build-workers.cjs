// Used by Cloudflare Builds: generate static files, no server-side Worker.
const { spawnSync } = require('node:child_process');
const path = require('node:path');
process.chdir(path.resolve(__dirname, '..'));
const python = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
const env = { ...process.env, SITE_URL: process.env.SITE_URL || 'https://selectedethic.com' };
function run(args) {
  const result = spawnSync(python, args, { env, stdio: 'inherit' });
  if (result.error) throw result.error;
  if (result.status !== 0) process.exit(result.status || 1);
}
run(['-m', 'pip', 'install', '--disable-pip-version-check', '--target', '.build-deps', '--upgrade', '-r', 'requirements.txt']);
run(['scripts/build.py']);
