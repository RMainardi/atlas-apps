// Auditoria de acessibilidade executada na página (sem bibliotecas externas). Retorna a lista de problemas.
(() => {
  const out = [];
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && !e.closest('[hidden],[aria-hidden="true"]'); };
  const name = e => {
    const al = e.getAttribute('aria-label'); if (al && al.trim()) return al.trim();
    const lb = e.getAttribute('aria-labelledby'); if (lb) { const t = lb.split(/\s+/).map(i => document.getElementById(i)?.textContent || '').join(' ').trim(); if (t) return t; }
    if (e.id) { const l = document.querySelector(`label[for="${CSS.escape(e.id)}"]`); if (l && l.textContent.trim()) return l.textContent.trim(); }
    const wrap = e.closest('label'); if (wrap && wrap.textContent.trim()) return wrap.textContent.trim();
    if (['BUTTON', 'A', 'SUMMARY'].includes(e.tagName)) { const t = (e.innerText || e.textContent || '').trim(); if (t) return t; const img = e.querySelector('img[alt],svg[aria-label]'); if (img) return img.getAttribute('alt') || img.getAttribute('aria-label'); }
    const ti = e.getAttribute('title'); if (ti) return ti;
    const ph = e.getAttribute('placeholder'); if (ph && e.tagName !== 'SELECT') return '(placeholder) ' + ph;
    return '';
  };
  const desc = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\s+/).slice(0, 2).join('.') : '');
  if (!document.documentElement.lang) out.push(['lang', 'html sem lang']);
  if (!document.querySelector('main')) out.push(['landmark', 'sem <main>']);
  for (const e of document.querySelectorAll('input:not([type=hidden]),select,textarea')) {
    if (!vis(e)) continue; const n = name(e);
    if (!n) out.push(['label', desc(e)]); else if (n.startsWith('(placeholder)')) out.push(['label-placeholder', desc(e) + ' só tem placeholder']);
  }
  for (const e of document.querySelectorAll('button,a[href],summary,[role=button]')) {
    if (!vis(e)) continue; if (!name(e)) out.push(['nome-botao', desc(e)]);
    const r = e.getBoundingClientRect();
    if (e.tagName !== 'A' && !e.closest('.atlas-chipline,p,li,small') && (r.height < 24 || r.width < 24)) out.push(['alvo-pequeno', desc(e) + ` ${Math.round(r.width)}x${Math.round(r.height)}`]);
  }
  for (const e of document.querySelectorAll('img')) if (vis(e) && !e.hasAttribute('alt')) out.push(['alt', desc(e)]);
  for (const e of document.querySelectorAll('svg')) if (vis(e) && !e.getAttribute('aria-label') && !e.getAttribute('aria-hidden') && e.getAttribute('role') === 'img') out.push(['svg', desc(e)]);
  // contraste de texto
  const rgb = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const v = m[1].split(/[ ,/]+/).filter(Boolean).map(Number); return { r: v[0], g: v[1], b: v[2], a: v[3] === undefined ? 1 : v[3] }; };
  const lum = ({ r, g, b }) => { const f = x => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
  const bgOf = e => { let layers = []; for (let n = e; n && n.nodeType === 1; n = n.parentElement) { const s = getComputedStyle(n); if (s.backgroundImage && s.backgroundImage !== 'none' && !s.backgroundImage.startsWith('linear-gradient(rgba(0, 0, 0, 0)')) return null; const c = rgb(s.backgroundColor); if (c && c.a > 0) { layers.push(c); if (c.a >= 1) break; } } let base = { r: 255, g: 255, b: 255 }; if (layers.length && layers[layers.length - 1].a >= 1) { base = layers.pop(); } else if (matchMedia('(prefers-color-scheme: dark)').matches) base = { r: 18, g: 18, b: 18 }; for (const c of layers.reverse()) base = { r: c.r * c.a + base.r * (1 - c.a), g: c.g * c.a + base.g * (1 - c.a), b: c.b * c.a + base.b * (1 - c.a) }; return base; };
  const seen = new Set();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const t = walker.currentNode; if (!t.textContent.trim() || !/[\p{L}\p{N}]/u.test(t.textContent)) continue; const e = t.parentElement; if (!e || seen.has(e) || !vis(e)) continue; seen.add(e);
    if (e.closest('#atlas-print,svg,option,[disabled],.atlas-sr')) continue;
    const s = getComputedStyle(e); const fg = rgb(s.color); const bg = bgOf(e); if (!fg || !bg) continue;
    const op = parseFloat(s.opacity) * (e.closest('[style*="opacity"]') ? 1 : 1); let anc = 1; for (let n = e; n; n = n.parentElement) anc *= parseFloat(getComputedStyle(n).opacity || 1);
    if (anc < .99) continue; // itens esmaecidos de propósito (pausados, aposentados)
    const f = { r: fg.r * fg.a + bg.r * (1 - fg.a), g: fg.g * fg.a + bg.g * (1 - fg.a), b: fg.b * fg.a + bg.b * (1 - fg.a) };
    const L1 = lum(f), L2 = lum(bg), ratio = (Math.max(L1, L2) + .05) / (Math.min(L1, L2) + .05);
    const size = parseFloat(s.fontSize), bold = parseInt(s.fontWeight) >= 700, large = size >= 24 || (bold && size >= 18.66);
    const need = large ? 3 : 4.5;
    if (ratio < need) out.push(['contraste', `${desc(e)} "${t.textContent.trim().slice(0, 30)}" ${ratio.toFixed(2)} < ${need}`]);
  }
  return out;
})()
