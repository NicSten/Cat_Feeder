import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';
const root = new URL('../', import.meta.url);
const read = path => readFileSync(new URL(path, root), 'utf8');
const unexport = source => source.replace(/^import .*;\n/gm, '').replace(/^export /gm, '');
const script = `(() => {\n${unexport(read('server/errors.js'))}\n${unexport(read('server/configuration.js'))}\n${unexport(read('server/features.js'))}\n${read('tools/demo-adapter.js')}\nglobalThis.catFeederDemo = createDemo();\n(async () => {\n${read('web/app.js')}\n})();\n})();`;
const safeScript = script.replace(/<\/script/gi, '<\\/script');
const style = read('web/style.css');
const digest = source => `'sha256-${createHash('sha256').update(source).digest('base64')}'`;
const policy = `default-src 'none'; script-src ${digest(safeScript)}; style-src ${digest(style)}; img-src data:; connect-src 'none'; base-uri 'none'; form-action 'none'`;
let html = read('web/index.html')
  .replace('<title>Cat Feeder · Home</title>', '<title>Cat Feeder · Interactive Demo</title>')
  .replace(/<link rel="icon"[^>]*>/, `<link rel="icon" href="data:image/svg+xml,${encodeURIComponent(read('web/icon.svg'))}">`)
  .replace(/<link rel="manifest"[^>]*>/, '')
  .replace('<link rel="stylesheet" href="/style.css"><script type="module" src="/app.js"></script>', `<meta http-equiv="Content-Security-Policy" content="${policy}"><style>${style}</style>`)
  .replace('href="/" aria-label="Cat Feeder home"', 'href="#" aria-label="Cat Feeder home"')
  .replace('<main>', `<main><div class="simulation"><strong>INTERACTIVE DEMO</strong> · Fictional feeder. No food, cloud messages, or phone notifications. Changes reset when you reload.<label for="demo-condition">Try a scenario</label><select id="demo-condition"><option value="online">Online</option><option value="offline">Offline</option><option value="fault">Rotor fault</option></select></div>`)
  .replace('</body>', () => `<script>${safeScript}</script></body>`);
mkdirSync(new URL('demo/', root), { recursive: true });
if (process.argv.includes('--check')) {
  if (read('demo/index.html') !== html) throw new Error('Demo is stale. Run npm run build:demo and commit the result.');
} else writeFileSync(new URL('demo/index.html', root), html);
console.log(`Self-contained demo built: ${fileURLToPath(new URL('demo/index.html', root))}`);
