// Gera web/pagina/convite.jpg, a imagem que aparece quando o link da página é enviado no WhatsApp.
// Uso: node tools/convite_imagem.js  (precisa do Playwright)
const { chromium } = require('playwright'), path = require('path'), fs = require('fs');
const dir = path.join(__dirname, '..', 'web', 'pagina');
const img = n => 'data:image/webp;base64,' + fs.readFileSync(path.join(dir, n + '.webp')).toString('base64');
const fonte = fs.readFileSync(path.join(__dirname, '..', 'web', 'index.html'), 'utf8').match(/@font-face\{font-family:"Saira MR"[^}]*\}/)[0];
const html = `<meta charset="utf-8"><style>${fonte}
body{margin:0;width:1200px;height:630px;overflow:hidden;position:relative;color:#fff;font-family:Inter,system-ui,sans-serif;background:radial-gradient(circle at 80% 0,#5b1fd6,#3d0f8f 45%,#1b0645)}
h1{font:700 118px/1 "Saira MR";margin:0}div{position:absolute;left:64px;top:150px;width:470px}p{font-size:42px;line-height:1.25;margin:20px 0 28px}
b{display:inline-block;background:#d7ff3f;color:#1b0645;font-size:30px;padding:14px 26px;border-radius:40px}
img{position:absolute;width:300px;border-radius:26px;top:66px;right:330px;box-shadow:0 20px 50px #0007}img+img{right:44px;top:120px}</style>
<div><h1>RUN by MR</h1><p>Corrida, treinos e provas, no seu ritmo</p><b>Grátis e sem cadastro</b></div>
<img src="${img('gravando')}"><img src="${img('provas')}">`;
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1200, height: 630 } });
  await p.setContent(html);
  await p.evaluate(() => document.fonts.ready);
  await p.screenshot({ path: path.join(dir, 'convite.jpg'), type: 'jpeg', quality: 84 });
  await b.close();
})();
