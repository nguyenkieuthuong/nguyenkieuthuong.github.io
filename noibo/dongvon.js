/* Phiếu dòng vốn – App nội bộ Kiều Thương.
   Đọc ảnh phiếu tính giá CĐT ngay trên máy (Tesseract.js), tính số chủ đã đóng theo ngày đến hạn,
   tiền giao nhận = giá bán − còn phải đóng CĐT, thuế phí sang tên, rồi dựng phiếu để tải ảnh gửi khách. */
(() => {
  const $ = i => document.getElementById(i);
  const vn = n => Math.round(n).toLocaleString('vi-VN');
  const ty = n => { const t = n / 1e9; return Math.abs(t) >= 1 ? t.toLocaleString('vi-VN', { maximumFractionDigits: 3 }) + ' tỷ' : Math.round(n / 1e6).toLocaleString('vi-VN') + ' tr'; };
  const num = i => +($(i).value.replace(/[^\d]/g, '')) || 0;
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const un = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase();
  const bigs = s => (s.match(/\d{1,3}(?:[.,]\d{3})+/g) || []).map(x => +x.replace(/\D/g, ''));
  const loadJS = src => new Promise((ok, no) => { if (document.querySelector(`script[src="${src}"]`)) return ok(); const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = no; document.head.appendChild(s); });

  let U = null, P = { total: 0, pbt: 0, dots: [] };

  document.body.insertAdjacentHTML('beforeend', `<style>
#dv label{display:grid;gap:4px;font-size:14px;color:var(--mute)}#dv input,#dv select{font-size:16px;padding:10px 12px;border-radius:12px;border:1.5px solid var(--line);background:transparent;min-height:44px;color:var(--ink)}
#dv .g2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:10px}#dvs{margin:0;font-size:14px;color:var(--mute)}#dvimg{max-width:100%;border-radius:12px;border:1px solid var(--line)}
.pc{background:#f3f5f4;color:#16181a;border-radius:18px;overflow:hidden;font:15px/1.35 "Be Vietnam Pro",system-ui,sans-serif}
.pc .h{background:linear-gradient(135deg,#166b3a,#1f8a4c);color:#fff;padding:18px 16px}.pc .h b{display:block;font-size:22px;font-weight:800;line-height:1.15}
.pc .tag{display:inline-block;margin-top:10px;background:#f6c343;color:#3a2a00;font-weight:800;border-radius:999px;padding:5px 12px;font-size:13px}
.pc .bx{background:#fff;margin:10px;border-radius:14px;padding:6px 14px}.pc .bx h4{margin:8px 0 4px;font-size:17px}
.pc .r{display:flex;justify-content:space-between;gap:10px;padding:8px 0;border-bottom:1px solid #eceeed}.pc .r:last-child{border:0}.pc .r b{white-space:nowrap}.pc .r small{color:#7a8085}
.pc .r.t{background:#e3f3e8;color:#14532d;border-left:5px solid #1f8a4c;font-size:17px;font-weight:700;border-radius:10px;padding:10px 14px;margin:6px 0}.pc .r.t b{font-size:19px;color:#0f5132}.pc .w{color:#c2410c;font-size:13px;font-weight:700;padding:4px 0 8px}
.pc .f{background:#166b3a;color:#fff;padding:14px 16px;display:flex;justify-content:space-between;align-items:center;gap:8px}.pc .f b{font-size:18px}
</style>
<dialog class="dlg" id="dv"><button class="x" id="dvx" aria-label="Đóng">×</button><div class="in">
<h3>Phiếu dòng vốn</h3><p id="dvu" style="margin:0;color:var(--mute)"></p>
<label>Ảnh phiếu tính giá CĐT<input type="file" id="dvf" accept="image/*"></label>
<p id="dvs">Ảnh chỉ được đọc trên máy của bạn. Kiểm tra lại các số trước khi gửi khách.</p>
<img id="dvimg" hidden alt="Phiếu tính giá">
<div class="g2"><label>Giá bán – thu về (đồng)<input id="dvb" inputmode="numeric"></label>
<label>HĐ gốc gồm VAT + PBT (đồng)<input id="dvh" inputmode="numeric"></label></div>
<div class="g2"><label>Chủ đã đóng đến<select id="dvn"></select></label>
<label>Số chủ đã đóng (đồng)<input id="dvd" inputmode="numeric"></label></div>
<div class="g2"><label>Đặt cọc (đồng)<input id="dvc" inputmode="numeric" value="200.000.000"></label>
<label>Phí sale (%)<input id="dvsale" inputmode="decimal" value="1"></label></div>
<div class="g2"><label>Thuế TNCN (% số đã đóng)<input id="dvtax" inputmode="decimal" value="2"></label>
<label>Thủ tục chuyển nhượng (đồng)<input id="dvtt" inputmode="numeric" value="1.500.000"></label></div>
<div id="dvcard"></div>
<div class="act"><button class="pri" id="dvdl">Tải ảnh phiếu</button><button id="dvcp">Sao chép chữ</button></div>
</div></dialog>`);

  const fmt = i => { const n = num(i); $(i).value = n ? vn(n) : ''; };
  const today = () => { const t = new Date(); return new Date(t.getFullYear(), t.getMonth(), t.getDate()); };

  function parse(text) {
    const L = text.split('\n').map(s => s.trim()).filter(Boolean), r = { total: 0, pbt: 0, dots: [] };
    L.forEach((l, i) => {
      const u = un(l), n = bigs(l);
      if (/tong cong/.test(u) && n.length) r.total = Math.max(...n);
      else if (!r.total2 && /sau chiet khau.*(pbt|bao tri)/.test(u) && n.length) r.total2 = Math.max(...n);
      if (/^pbt\b|\bpbt\s+[\d.]/.test(u) && n.length) r.pbt = Math.max(...n);
      else if (/phi bao tri sau chiet khau/.test(u) && n.length && !r.pbt) r.pbt = Math.max(...n);
      const m = u.match(/\bdo?t\s*(\d{1,2})\b/);
      if (m) {
        const k = +m[1], blk = [l, L[i + 1] || '', L[i + 2] || ''].join(' ');
        const ub = un(blk.split(/Đ[ợo]t\s*\d/i).slice(0, 2).join(' '));
        let dt = null, d = ub.match(/(\d{1,2})\/(\d{1,2})\/(\d{4})/), mo = ub.match(/thang\s*(\d{1,2})\/(\d{4})/);
        if (d) dt = new Date(+d[3], d[2] - 1, +d[1]); else if (mo) dt = new Date(+mo[2], mo[1] - 1, 28);
        const pc = (ub.match(/(\d{1,3})\s*%/) || [])[1];
        let amt = bigs(l).filter(x => x >= 1e6).pop();
        if (amt == null) amt = bigs(L[i + 1] || '').filter(x => x >= 1e6).pop();
        if (amt == null && /\b0\s*$/.test(l)) amt = 0;
        if (k >= 1 && k <= 30 && !r.dots.some(x => x.k === k)) r.dots.push({ k, dt, pc: pc != null ? +pc : null, amt: amt ?? 0, txt: l });
      }
    });
    r.dots.sort((a, b) => a.k - b.k); r.total = r.total || r.total2 || 0;
    const base = r.total - r.pbt; // sửa số đọc sai theo % × (tổng − PBT)
    if (base > 0) r.dots.forEach(x => { if (x.pc != null) { const e = Math.round(x.pc * base / 100); if (!x.amt || Math.abs(x.amt - e) > e * 0.01 + 1000) x.amt = e; } });
    return r;
  }

  function fillN() {
    const t = today(); let due = 0;
    P.dots.forEach(x => { if (x.dt && x.dt <= t) due = x.k; });
    $('dvn').innerHTML = '<option value="-1">Tự nhập số đã đóng</option><option value="0">Chưa đóng đợt nào</option>' +
      P.dots.map(x => `<option value="${x.k}">Đợt ${x.k}${x.dt ? ' (' + x.dt.toLocaleDateString('vi-VN') + ')' : ''}</option>`).join('');
    $('dvn').value = P.dots.length ? String(due) : '-1'; setPaid();
  }
  function setPaid() {
    const n = +$('dvn').value; if (n < 0) return calc();
    const s = P.dots.filter(x => x.k <= n).reduce((a, x) => a + x.amt, 0); $('dvd').value = s ? vn(s) : '0'; calc();
  }

  function calc() {
    const b = num('dvb'), h = num('dvh'), d = num('dvd'), coc = num('dvc'), tt = num('dvtt');
    const sale = parseFloat($('dvsale').value.replace(',', '.')) || 0, tax = parseFloat($('dvtax').value.replace(',', '.')) || 0;
    const con = Math.max(h - d, 0), gn = b - con, lai = b - h, thue = d * tax / 100, ps = b * sale / 100, phi = thue + tt + ps;
    const n = +$('dvn').value, tot = P.total || h;
    const pcd = tot ? Math.round(d / (tot - (P.pbt || 0)) * 100) : 0;
    const rest = P.dots.filter(x => x.k > n && x.amt > 0);
    const grp = []; // gom các đợt còn lại: theo tiến độ / khi bàn giao / khi nhận sổ
    rest.forEach(x => { const u = un(x.txt); const key = /ban giao can|nhan ban giao/.test(u) ? 'bg' : /gcn|so hong|giay chung nhan/.test(u) ? 'so' : 'td'; let g = grp.find(y => y.key === key); if (!g) grp.push(g = { key, ks: [], amt: 0, pc: 0, dt: null }); g.ks.push(x.k); g.amt += x.amt; g.pc += x.pc || 0; g.dt = g.dt || x.dt; });
    const pbt = P.pbt && rest.length ? P.pbt : 0; const bg = grp.find(g => g.key === 'bg'); if (bg) bg.amt += pbt;
    const sumRest = grp.reduce((a, g) => a + g.amt, 0); const other = P.dots.length && n >= 0 ? con - sumRest : 0;
    const lbl = g => (g.ks.length > 1 ? `Đợt ${g.ks[0]}–${g.ks[g.ks.length - 1]}` : `Đợt ${g.ks[0]}`) + (g.pc ? ` (${g.pc}%)` : '') + (g.key === 'bg' ? (pbt ? ' + phí bảo trì – nhận nhà' : ' – nhận nhà') : g.key === 'so' ? ' – khi nhận sổ' : ' – theo tiến độ');
    const sub = g => g.dt ? (g.key === 'td' ? 'Hạn đợt đầu ' : 'Dự kiến ') + g.dt.toLocaleDateString('vi-VN', g.key === 'td' ? {} : { month: '2-digit', year: 'numeric' }) : '';
    const steps = [['Đặt cọc', coc], ['Công chứng – trả chủ còn lại', gn - coc], ['Thuế phí sang tên', phi]]
      .concat(grp.map(g => [lbl(g), g.amt, sub(g)])).concat(Math.abs(other) > 1e6 ? [[(bg ? 'Còn phải đóng CĐT khác' : 'Các đợt còn lại' + (P.pbt ? ' + phí bảo trì' : '') + ' – khi nhận nhà'), other]] : []).concat(!P.dots.length && con ? [['Còn phải đóng CĐT', con]] : []);
    const head = U ? `${esc(U.t)} – Tòa ${esc((U.tw || '').replace(/^(Sola|Lumière|Victoria|Imperia|Sakura|Miami|Canopy|Tonkin|Lumi|Masteri West Heights)\s+/, ''))}${U.a ? ' – ' + String(U.a).replace('.', ',') + 'm²' : ''}` : 'Căn hộ chuyển nhượng';
    const R = (k, v, s, cls) => `<div class="r${cls ? ' ' + cls : ''}"><span>${k}${s ? ` <small>· ${esc(s)}</small>` : ''}</span><b>${v}</b></div>`;
    $('dvcard').innerHTML = b && h ? `<div class="pc" id="dvpc"><div class="h"><b>${head.toUpperCase().replace('M²', 'm²')}</b>${U && U.d ? `<div>Ban công ${esc(U.d)}</div>` : ''}<span class="tag">PHIẾU DÒNG VỐN · HĐMB</span></div>
<div class="bx">${R('Giá mua (thu về)', ty(b))}${R('HĐ gốc (gồm VAT + PBT)', ty(h))}${(Math.abs(lai) < 1e6 ? R('Chủ bán bằng giá HĐ', '0') : R(lai < 0 ? 'Chủ cắt lỗ' : 'Chủ lãi', ty(Math.abs(lai))))}${R(`Chủ đã đóng${n > 0 ? ` đợt 1 → đợt ${n}` : ''}${pcd ? ` (${pcd}%)` : ''}`, ty(d))}</div>
<div class="bx"><h4>Thuế phí sang tên</h4>${R(`Thuế ${tax}% trên số chủ đã đóng (${ty(d)})`, vn(thue))}${R('Thủ tục chuyển nhượng HĐMB', vn(tt))}${sale ? R(`Phí sale ${sale}%`, vn(ps)) : ''}${R('Tổng thuế phí', vn(phi), '', 't')}<div class="w">⚠ Chưa bao gồm phí công chứng (~2,7 tr)</div></div>
<div class="bx"><h4>Thanh toán</h4>${steps.map(([k, v, s], i) => R(`${i + 1}. ${k}`, ty(v), s)).join('')}${R('Cần chuẩn bị khi ký', ty(gn + phi), '', 't')}${R('Tổng bỏ ra (giá + thuế phí)', ty(b + phi), '', 't')}</div>
<div class="f"><div><b>Kiều Thương</b><div>Zalo 0942.943.688 – gọi xem nhà ngay</div></div></div></div>` +
      (gn < 0 ? '<p style="color:var(--red)">Giá bán thấp hơn số còn phải đóng CĐT, kiểm tra lại số.</p>' : '') : '<p style="color:var(--mute)">Cần giá bán và HĐ gốc để dựng phiếu.</p>';
    return { b, h, d, con, gn, phi, steps, head };
  }

  window.openDV = o => {
    U = o || null; P = { total: 0, pbt: 0, dots: [] };
    $('dvu').textContent = o ? `${o.t} · ${o.tw}${o.c ? ' · ' + o.c : ''}` : 'Nhập giá bán và ảnh phiếu tính giá';
    ['dvh', 'dvd'].forEach(i => $(i).value = ''); $('dvf').value = ''; $('dvimg').hidden = true;
    $('dvb').value = o && o.p ? vn(o.p * 1e6) : ''; fillN(); $('dv').showModal();
    if (o && o.i && window.KT_KEY) loadSaved(o.i);
  };

  async function loadSaved(id) { // phiếu giá đã lưu sẵn (mã hóa) cho căn này
    try {
      const r = await fetch(`pg/${id}.enc`, { cache: 'no-store' }); if (!r.ok) return;
      const E = await r.json(), b = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
      const k = await crypto.subtle.importKey('raw', window.KT_KEY, 'AES-GCM', false, ['decrypt']);
      const blob = new Blob([await crypto.subtle.decrypt({ name: 'AES-GCM', iv: b(E.iv) }, k, b(E.c))], { type: 'image/jpeg' });
      $('dvs').textContent = 'Đã có phiếu giá lưu sẵn cho căn này, đang đọc…'; await readImg(blob);
    } catch (e) { }
  }

  async function readImg(f) {
    const st = $('dvs'); $('dvimg').src = URL.createObjectURL(f); $('dvimg').hidden = false;
    try {
      st.textContent = 'Đang tải bộ đọc chữ (lần đầu hơi lâu)…';
      await loadJS('https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js');
      const w = await Tesseract.createWorker('vie', 1, { logger: m => { if (m.status === 'recognizing text') st.textContent = 'Đang đọc phiếu giá… ' + Math.round(m.progress * 100) + '%'; } });
      const { data: { text } } = await w.recognize(f); await w.terminate();
      P = parse(text);
      if (P.total) $('dvh').value = vn(P.total);
      fillN();
      const s = P.dots.reduce((a, x) => a + x.amt, 0) + P.pbt;
      st.textContent = `Đọc được ${P.dots.length} đợt thanh toán${P.total ? ', tổng ' + vn(P.total) + ' đ' : ''}.` + (P.total && Math.abs(s - P.total) > 1e5 ? ' Có đợt đọc chưa rõ: phần còn lại được gộp vào lúc nhận nhà, kiểm tra lại.' : ' Kiểm tra lại trước khi gửi.');
    } catch (e) { st.textContent = 'Không đọc được ảnh (mạng yếu hoặc ảnh mờ). Bạn nhập tay các ô bên dưới nhé.'; }
  }

  $('dvf').onchange = e => { const f = e.target.files[0]; if (f) readImg(f); };
  ['dvb', 'dvh', 'dvd', 'dvc', 'dvtt'].forEach(i => { $(i).addEventListener('input', () => { if (i === 'dvd') $('dvn').value = '-1'; calc(); }); $(i).addEventListener('blur', () => fmt(i)); });
  ['dvsale', 'dvtax'].forEach(i => $(i).addEventListener('input', calc));
  $('dvn').onchange = setPaid; $('dvx').onclick = () => $('dv').close();
  $('dvcp').onclick = async () => { const r = calc(); const t = `${r.head}\nGiá mua (thu về): ${ty(r.b)}\nHĐ gốc: ${ty(r.h)}\nChủ đã đóng: ${ty(r.d)}\nThuế phí sang tên: ${vn(r.phi)} đ\n` + r.steps.map(([k, v], i) => `${i + 1}. ${k}: ${ty(v)}`).join('\n') + `\nCần chuẩn bị khi ký: ${ty(r.gn + r.phi)}\nTổng bỏ ra: ${ty(r.b + r.phi)}\nLH Kiều Thương – Zalo 0942.943.688`; try { await navigator.clipboard.writeText(t); $('dvcp').textContent = 'Đã sao chép ✓'; } catch (e) { $('dvcp').textContent = 'Không sao chép được'; } };
  $('dvdl').onclick = async () => {
    const el = $('dvpc'); if (!el) return; const bt = $('dvdl'); bt.textContent = 'Đang tạo ảnh…';
    try {
      await loadJS('https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js');
      const c = await html2canvas(el, { scale: 2, backgroundColor: null }); const blob = await new Promise(r => c.toBlob(r, 'image/png'));
      const file = new File([blob], 'phieu-dong-von.png', { type: 'image/png' });
      if (navigator.canShare && navigator.canShare({ files: [file] })) await navigator.share({ files: [file] });
      else { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'phieu-dong-von.png'; a.click(); }
      bt.textContent = 'Tải ảnh phiếu';
    } catch (e) { bt.textContent = 'Không tạo được ảnh – chụp màn hình phiếu nhé'; }
  };
})();
