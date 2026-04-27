// 统一导航栏组件 — 所有页面共享
(function () {
  const isSubDir = location.pathname.includes('/agent/');
  const prefix = isSubDir ? '../' : '';

  const path = location.pathname;
  function isActive(page) {
    if (page === 'index.html') return path.endsWith('/index.html') || path.endsWith('/') && !isSubDir;
    if (page === 'agent/index.html') return path.includes('/agent/');
    if (page === 'topics.html') return path.includes('/topics');
    return path.endsWith('/' + page);
  }

  // ── i18n nav labels ──
  const NAV_LABELS = {
    en: { title: '▶ ZHENG RONG SPATIAL', map: 'MAP', gen3d: '3D', intel: 'INTEL', topics: 'WARGAME', recon: 'RECON' },
    zh: { title: '▶ 峥嵘空间智能决策系统', map: '地图', gen3d: '3D', intel: '研判', topics: '推演', recon: '侦察' },
  };

  const NAV_ITEMS = [
    { href: 'index.html', key: 'map' },
    { href: 'generate.html', key: 'gen3d' },
    { href: 'agent/index.html', key: 'intel' },
    { href: 'topics.html', key: 'topics' },
    { href: 'analyze.html', key: 'recon' },
  ];

  const bar = document.getElementById('top-bar');
  if (!bar) return;

  // Get shared language
  const lang = localStorage.getItem('spatial_lang') || 'zh';
  const L = NAV_LABELS[lang] || NAV_LABELS.zh;

  const logoLink = document.createElement('a');
  logoLink.href = prefix + 'index.html';
  logoLink.id = 'top-title';
  logoLink.textContent = L.title;
  logoLink.style.cssText = 'text-decoration:none;color:inherit;cursor:pointer;';

  const navGroup = document.createElement('div');
  navGroup.id = 'nav-group';
  navGroup.style.cssText = 'display:flex;align-items:center;gap:10px;';

  const baseStyle = 'background:transparent;border:1px solid #2a2a40;color:#52526a;font-family:inherit;font-size:10px;padding:3px 12px;cursor:pointer;letter-spacing:2px;text-decoration:none;transition:border-color 0.15s,color 0.15s;white-space:nowrap;';
  const activeStyle = 'background:transparent;border:1px solid #ff2233;color:#ff2233;font-family:inherit;font-size:10px;padding:3px 12px;cursor:pointer;letter-spacing:2px;text-decoration:none;white-space:nowrap;';

  NAV_ITEMS.forEach(item => {
    const a = document.createElement('a');
    a.className = 'nav-link' + (isActive(item.href) ? ' active' : '');
    a.href = prefix + item.href;
    a.textContent = L[item.key];
    a.dataset.navKey = item.key;
    a.style.cssText = isActive(item.href) ? activeStyle : baseStyle;
    a.addEventListener('mouseenter', () => { if (!isActive(item.href)) { a.style.borderColor = '#8a8aaa'; a.style.color = '#c0c0d8'; } });
    a.addEventListener('mouseleave', () => { if (!isActive(item.href)) { a.style.borderColor = '#2a2a40'; a.style.color = '#52526a'; } });
    navGroup.appendChild(a);
  });

  // 保留页面自定义按钮
  const extras = Array.from(bar.querySelectorAll('[data-nav-extra]'));

  bar.innerHTML = '';
  bar.appendChild(logoLink);
  bar.appendChild(navGroup);

  extras.forEach(el => {
    el.removeAttribute('data-nav-extra');
    const sep = document.createElement('span');
    sep.style.cssText = 'width:1px;height:16px;background:var(--border-hi);margin:0 4px;';
    navGroup.insertBefore(sep, navGroup.firstChild);
    navGroup.insertBefore(el, navGroup.firstChild);
  });

  // Global function to update nav language
  window._updateNavLang = function(newLang) {
    const NL = NAV_LABELS[newLang] || NAV_LABELS.zh;
    const title = document.getElementById('top-title');
    if (title) title.textContent = NL.title;
    document.querySelectorAll('[data-nav-key]').forEach(a => {
      if (NL[a.dataset.navKey]) a.textContent = NL[a.dataset.navKey];
    });
  };
})();
