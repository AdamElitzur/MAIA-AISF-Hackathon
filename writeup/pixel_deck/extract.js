(async function () {
  await document.fonts.ready;
  await new Promise(r => setTimeout(r, 300));
  function rgb(s) {
    const m = (s || '').match(/rgba?\(([^)]+)\)/); if (!m) return null;
    const p = m[1].split(',').map(x => parseFloat(x));
    if (p.length === 4 && p[3] === 0) return null;
    return p.slice(0, 3);
  }
  const sec = document.querySelector('section');
  const out = { bg: rgb(getComputedStyle(sec).backgroundColor), items: [], svgs: [] };
  const INLINE = new Set(['SPAN', 'B', 'I', 'U', 'A', 'BR']);
  function runs(node, acc) {
    for (const n of node.childNodes) {
      if (n.nodeType === 3) {
        const cs = getComputedStyle(n.parentElement);
        acc.push({ s: n.textContent.replace(/\s+/g, ' '), color: rgb(cs.color), bold: parseInt(cs.fontWeight) >= 600,
          bg: n.parentElement.tagName === 'SPAN' ? rgb(cs.backgroundColor) : null });
      } else if (n.nodeType === 1) {
        if (n.tagName === 'BR') acc.push({ s: '\n', br: true });
        else runs(n, acc);
      }
    }
    return acc;
  }
  function walk(el) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || el.tagName === 'ASIDE') return;
    const r = el.getBoundingClientRect();
    if (el.tagName.toLowerCase() === 'svg') {
      out.items.push({ t: 'svg', i: out.svgs.length, x: r.left, y: r.top, w: r.width, h: r.height });
      out.svgs.push(el.outerHTML); return;
    }
    if (el !== sec) {
      let fill = rgb(cs.backgroundColor);
      if (!fill && cs.backgroundImage.includes('gradient')) fill = rgb(cs.backgroundImage);
      const bw = parseFloat(cs.borderTopWidth) || 0, bb = parseFloat(cs.borderBottomWidth) || 0;
      const bc = bw ? rgb(cs.borderTopColor) : null;
      if (cs.boxShadow && cs.boxShadow !== 'none' && (fill || bc)) {
        const m = cs.boxShadow.match(/(rgba?\([^)]+\))\s+(-?[\d.]+)px\s+(-?[\d.]+)px\s+([\d.]+)px\s+([\d.]+)px/);
        if (m) { const sp = parseFloat(m[5]);
          out.items.push({ t: 'rect', x: r.left + parseFloat(m[2]) - sp, y: r.top + parseFloat(m[3]) - sp, w: r.width + 2 * sp, h: r.height + 2 * sp, fill: rgb(m[1]), bw: 0 }); }
      }
      if (fill || bc) out.items.push({ t: 'rect', x: r.left, y: r.top, w: r.width, h: r.height, fill, bw, bc, openBottom: bw > 0 && bb === 0 });
    }
    const hasText = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (hasText) {
      const pl = parseFloat(cs.paddingLeft) + parseFloat(cs.borderLeftWidth), pr = parseFloat(cs.paddingRight) + parseFloat(cs.borderRightWidth);
      const pt = parseFloat(cs.paddingTop) + parseFloat(cs.borderTopWidth), pb = parseFloat(cs.paddingBottom) + parseFloat(cs.borderBottomWidth);
      const rs = runs(el, []);
      // trim
      while (rs.length && !rs[0].br && !rs[0].s.trim()) rs.shift();
      if (rs.length) rs[0].s = rs[0].s.replace(/^\s+/, '');
      if (rs.length) rs[rs.length - 1].s = rs[rs.length - 1].s.replace(/\s+$/, '');
      for (let i = 0; i < rs.length; i++) if (rs[i].br) { if (i + 1 < rs.length) rs[i + 1].s = rs[i + 1].s.replace(/^\s+/, ''); if (i > 0) rs[i - 1].s = rs[i - 1].s.replace(/\s+$/, ''); }
      out.items.push({ t: 'text', x: r.left + pl, y: r.top + pt, w: r.width - pl - pr, h: r.height - pt - pb,
        font: cs.fontFamily.split(',')[0].replace(/["']/g, '').trim(), size: parseFloat(cs.fontSize), weight: parseInt(cs.fontWeight),
        lh: parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.2, align: cs.textAlign, runs: rs.filter(x => x.s.length) });
      return;
    }
    for (const c of el.children) walk(c);
  }
  walk(sec);
  const pre = document.createElement('pre'); pre.id = 'OUT'; pre.textContent = JSON.stringify(out);
  document.body.appendChild(pre);
})();
