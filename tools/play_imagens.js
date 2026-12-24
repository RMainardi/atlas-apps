// Imagens da página do Saúde.ia na Google Play: ícone, destaque e telas do celular.
// As telas são do próprio app (site/web/saude.html), com dados fictícios criados aqui. O trajeto é uma curva
// inventada, sem endereço nem mapa. Regras: https://support.google.com/googleplay/android-developer/answer/9866151
// Uso: python3 tools/build_web.py --repo DONO/REPO && node tools/play_imagens.js [pasta]
// Também refaz as telas da página do projeto (web/pagina/*.webp), que são estas mesmas pela metade do tamanho.
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const RAIZ = path.join(__dirname, '..'), SITE = path.join(RAIZ, 'site');
const SAIDA = process.argv[2] || path.join(RAIZ, 'play-store');
const TIPOS = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
const LARG = 392, ALT = 640, ESCALA = 3;

// [arquivo, legenda, como chegar na tela]
const TELAS = [
  ['1-gravando', 'Distância, ritmo e<br>tempo bem grandes', gravando],
  ['2-inicio', 'O treino do dia<br>e a sua semana', inicio],
  ['3-atividade', 'Trajeto, subidas<br>e ritmo por km', p => p.evaluate(() => A64.detail(state.act64.acts.at(-1).id))],
  ['4-planos', 'Planos de treino,<br>de 3 km à maratona', p => p.evaluate(() => { A64.resetNav(); WO69.hub(); })],
  ['5-intervalado', 'A voz avisa<br>cada etapa do treino', intervalado],
  ['6-provas', 'Provas de rua no RS<br>e grandes maratonas', provas],
  ['7-evolucao', 'Veja a evolução<br>semana a semana', p => aba(p, 'voce', 'evol')],
  ['8-forca', 'Força para<br>quem corre', p => aba(p, 'treinos', 'forca')],
];

// nome da tela na loja → nome na página do projeto
const PAGINA = { '1-gravando': 'gravando', '2-inicio': 'inicio', '3-atividade': 'atividade', '5-intervalado': 'treino', '6-provas': 'provas', '7-evolucao': 'evolucao' };

const aba = (p, tab, parte) => p.evaluate(([t, g]) => {
  NAV90.go(t);
  if (g) document.querySelector(`[data-s101="${t}.${g}"]`)?.click();
}, [tab, parte]);

const pontos = `(km, ritmo, fim) => { // volta fechada inventada, com parciais que variam um pouco
  const n = Math.round(km * ritmo / 5), pts = []; let ang = 0;
  const raio = km / 6.75, t0 = fim - n * 5000;
  for (let i = 0; i <= n; i++) {
    const a = i / n * Math.PI * 2 + 0.03 * Math.sin(i / n * Math.PI * 8), r = raio * (1 + .2 * Math.sin(2 * a) + .1 * Math.cos(3 * a));
    pts.push([10 + r * Math.sin(a) / 111, -30 + r * 1.2 * Math.cos(a) / 109, t0 + i * 5000, 100 + 18 * Math.sin(a * 2), 5]);
  }
  return pts;
}`;

async function dados(p) {
  await p.evaluate(src => {
    const curva = eval(src), nomes = { 2: 'Longão de domingo' };
    mutate(s => { s.prof84 = { mods: [{ sp: 'run', obj: 'cond', lvl: 'ama' }] }; });
    for (const [dias, km, ritmo] of [[51, 5, 372], [49, 9, 380], [46, 5, 368], [42, 10, 378], [39, 5, 366], [37, 6, 352], [35, 11, 376], [32, 5, 362], [28, 12, 374],
      [25, 6, 358], [23, 5, 340], [21, 12, 370], [18, 6, 356], [16, 6, 338], [14, 13, 368], [9, 6, 350], [7, 14, 365], [5, 6, 336], [2, 9, 360], [1, 6, 344]]) {
      const d = new Date(); d.setDate(d.getDate() - dias); d.setHours(7, 40, 0, 0);
      const a = A64.buildAct(curva(km, ritmo, d.getTime()), { sport: 'run', src: 'gps' });
      a.rpe = 5; A64.saveAct(a);
    }
    mutate(s => { s.wo69 = { custom: [{ ...WO69.buildCustom({ name: 'Tiros de terça', sport: 'run', wu: 10, rep: 8, by: 'time', v: 60, rest: 120, cd: 10, pace: '5:00', zone: '' }), id: 'loja' }], plan: null }; });
    render();
  }, pontos);
}

async function correr(p, km, ritmo) {
  await p.evaluate(([src, km, ritmo]) => {
    const pts = eval(src)(km, ritmo, Date.now()); A64.state().t0 = pts[0][2];
    for (const x of pts) A64.feed(x);
  }, [pontos, km, ritmo]);
  await p.waitForTimeout(900);
  if (!await p.locator('#a64dlg').isVisible()) await p.click('#nav90 .rec90');
}
// plano começando hoje, para a tela abrir com o treino do dia
async function inicio(p) {
  await p.evaluate(() => { const d = new Date().getDay(); mutate(s => { s.wo69.plan = { id: '10k', start: today(), dow: [d, (d + 2) % 7, (d + 4) % 7].sort(), manual: {}, skip: {} }; }); render(); });
  await aba(p, 'inicio', 'hoje');
}
// abre no primeiro mês em que a primeira prova da lista tem valor publicado
async function provas(p) {
  await aba(p, 'provas'); await p.waitForSelector('.rc81');
  const n = await p.locator('.rym81').count();
  for (let i = 0; i < n; i++) {
    if (await p.evaluate(() => /R\$/.test(document.querySelector('.rc81 .rcp81')?.textContent || ''))) break;
    const mes = p.locator('.rym81').nth(i);
    if (await mes.isEnabled()) await mes.click();
  }
}
async function gravando(p) { await p.evaluate(() => A64.startRec('run', '')); await correr(p, 5.4, 352); }
async function intervalado(p) { await p.evaluate(() => WO69.startWo(state.wo69.custom[0], '', {})); await correr(p, 2.6, 330); }

const FUNDO = 'radial-gradient(circle at 78% 0,#2456d6 0,#16307a 24%,#0b1526 58%)';
const pagina = (css, corpo, fontes) => `<!DOCTYPE html><meta charset="utf-8"><style>${fontes}*{box-sizing:border-box;margin:0}body{overflow:hidden;color:#fff;font-family:Inter,sans-serif}${css}</style>${corpo}`;

(async () => {
  fs.mkdirSync(SAIDA, { recursive: true });
  const srv = http.createServer((q, r) => fs.readFile(path.join(SITE, decodeURIComponent(q.url.split('?')[0])), (e, b) => {
    r.writeHead(e ? 404 : 200, { 'content-type': TIPOS[path.extname(q.url.split('?')[0])] || 'application/octet-stream' }); r.end(b);
  }));
  await new Promise(k => srv.listen(0, '127.0.0.1', k));
  const b = await chromium.launch(), url = `http://127.0.0.1:${srv.address().port}/web/saude.html`;
  const montar = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  let fontes = '';
  for (const [nome, legenda, abrir] of TELAS) { // cada tela começa do zero, para uma não mudar a outra
    const c = await b.newContext({ viewport: { width: LARG, height: ALT }, deviceScaleFactor: ESCALA, isMobile: true, hasTouch: true, locale: 'pt-BR', timezoneId: 'America/Sao_Paulo', colorScheme: 'light' });
    await c.addInitScript(() => { try { sessionStorage.setItem('ab95', '1'); sessionStorage.setItem('tour170', '1'); } catch {} });
    const p = await c.newPage(); p.setDefaultTimeout(15000);
    p.on('pageerror', e => { console.error(nome, e.message); process.exitCode = 1; });
    await p.goto(url); await p.waitForSelector('#atlas-overlay h1');
    for (const x of await p.locator('#atlas-overlay input[type=checkbox]').all()) await x.check();
    await p.getByRole('button', { name: 'Concordo e quero continuar' }).click(); await p.waitForTimeout(1500);
    const ini = p.locator('#atlas-overlay button', { hasText: 'Começar' });
    if (await ini.count() && await ini.isVisible()) await ini.click();
    fontes = fontes || await p.evaluate(() => [...document.styleSheets].flatMap(s => { try { return [...s.cssRules]; } catch { return []; } }).filter(r => r instanceof CSSFontFaceRule).map(r => r.cssText).join(''));
    await dados(p); await p.waitForTimeout(7000); // espera sumirem os avisos rápidos
    await abrir(p); await p.waitForTimeout(1800);
    const img = (await p.screenshot()).toString('base64'); await c.close();
    await montar.setContent(pagina(`body{width:1080px;height:1920px;background:${FUNDO}}h1{height:330px;display:flex;align-items:center;justify-content:center;text-align:center;font-size:70px;line-height:1.14;font-weight:700;letter-spacing:-.02em}
      img{display:block;width:972px;margin:0 auto;border-radius:44px;border:5px solid #33415c}`, `<h1><span>${legenda}</span></h1><img src="data:image/png;base64,${img}">`, fontes));
    await montar.evaluate(() => document.fonts.ready); await montar.screenshot({ path: path.join(SAIDA, nome + '.png') });
    if (PAGINA[nome]) {
      const png = fs.readFileSync(path.join(SAIDA, nome + '.png')).toString('base64');
      const webp = await montar.evaluate(async b64 => {
        const i = new Image(); i.src = 'data:image/png;base64,' + b64; await i.decode();
        const c = document.createElement('canvas'); c.width = 540; c.height = 960;
        const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(i, 0, 0, 540, 960);
        return c.toDataURL('image/webp', .84).split(',')[1];
      }, png);
      fs.writeFileSync(path.join(RAIZ, 'web', 'pagina', PAGINA[nome] + '.webp'), Buffer.from(webp, 'base64'));
    }
    console.log(nome);
  }
  // Destaque: sem aparelho desenhado, texto no centro e fundo azul que não some no tema escuro da loja.
  await montar.setViewportSize({ width: 1024, height: 500 });
  await montar.setContent(pagina(`body{width:1024px;height:500px;background:radial-gradient(circle at 74% 18%,#2f63ea 0,#1f49b8 38%,#15307c 100%);display:grid;place-items:center;text-align:center}svg{position:absolute;inset:0}h1{font-size:118px;line-height:1;letter-spacing:-.035em}p{font-size:37px;font-weight:600;margin-top:24px;color:#e4ebff}`,
    `<svg viewBox="0 0 1024 500" fill="none" stroke-width="3" stroke="#8fb0ff" stroke-opacity=".45"><path d="M512 456H262A206 206 0 0 1 262 44H762A206 206 0 0 1 762 456Z"/><path d="M512 432H262A182 182 0 0 1 262 68H762A182 182 0 0 1 762 432Z"/><path d="M512 444H262A194 194 0 0 1 262 56H700" stroke="#7cf3e3" stroke-opacity="1" stroke-width="14" stroke-linecap="round"/><circle cx="700" cy="56" r="17" fill="#fff" stroke="none"/></svg><div style="position:relative"><h1>Saúde.ia</h1><p>Corrida, treinos e provas, no seu ritmo</p></div>`, fontes));
  await montar.evaluate(() => document.fonts.ready); await montar.screenshot({ path: path.join(SAIDA, 'destaque-1024x500.png') });
  // Ícone: o mesmo desenho de tools/gen_icon_saude.py, sem cantos (a loja arredonda) e em PNG de 32 bits.
  await montar.setViewportSize({ width: 512, height: 512 });
  await montar.setContent('<canvas width="512" height="512"></canvas>');
  const icone = await montar.evaluate(async () => {
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 192 192"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#284a81"/><stop offset="1" stop-color="#0c172c"/></linearGradient></defs><rect width="192" height="192" fill="url(#g)"/><g fill="none" transform="rotate(-24 96 96)"><path d="M96 132H110A36 36 0 0 0 110 60H82A36 36 0 0 0 82 132Z" stroke="#1a2c50" stroke-width="30"/><path d="M96 147H110A51 51 0 0 0 110 45H82A51 51 0 0 0 82 147Z M96 117H110A21 21 0 0 0 110 75H82A21 21 0 0 0 82 117Z" stroke="#7fa3e0" stroke-width="2.4"/><path d="M96 132H110A36 36 0 0 0 110 60H82A36 36 0 0 0 55 72" stroke="#7cf3e3" stroke-width="13" stroke-linecap="round"/><circle cx="55" cy="72" r="11" fill="#fff"/></g></svg>`;
    const i = new Image(); i.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg); await i.decode();
    const c = document.querySelector('canvas'); c.getContext('2d').drawImage(i, 0, 0); return c.toDataURL('image/png').split(',')[1];
  });
  fs.writeFileSync(path.join(SAIDA, 'icone-512.png'), Buffer.from(icone, 'base64'));
  await b.close(); srv.close();
})().catch(e => { console.error(e); process.exit(1); });
