/* ==========================================================================
   全站搜索（纯静态 · 页面内展开式）
   - 索引来自 js/search-index.js 中的 window.SITE_SEARCH_INDEX
   - 不使用浮层/弹窗，直接插入页头下方，任何浏览器都能正常显示
   ========================================================================== */
(function () {
  'use strict';

  var INDEX = window.SITE_SEARCH_INDEX || [];
  var panel = null;
  var input = null;
  var list = null;
  var active = -1;
  var current = [];
  var lastFocus = null;

  var ICON =
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" ' +
    'stroke-linecap="round" aria-hidden="true">' +
    '<circle cx="11" cy="11" r="7"></circle><path d="m20 20-3.5-3.5"></path></svg>';

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function build() {
    panel = document.createElement('section');
    panel.className = 'search-panel';
    panel.id = 'site-search-panel';
    panel.hidden = true;
    panel.setAttribute('aria-label', '站内搜索');
    panel.innerHTML =
      '<div class="wrap">' +
      '  <div class="search-bar">' +
      ICON +
      '    <input id="site-search-input" type="search" autocomplete="off" spellcheck="false" ' +
      '           placeholder="搜索机场、价格、协议、教程…" aria-label="搜索关键词">' +
      '    <button type="button" data-close>ESC 关闭</button>' +
      '  </div>' +
      '  <div class="search-results" id="site-search-results"></div>' +
      '</div>';

    var header = document.querySelector('.site-header');
    if (header && header.parentNode) header.parentNode.insertBefore(panel, header.nextSibling);
    else document.body.insertBefore(panel, document.body.firstChild);

    input = panel.querySelector('#site-search-input');
    list = panel.querySelector('#site-search-results');

    input.addEventListener('input', function () {
      render(input.value);
    });

    panel.addEventListener('click', function (e) {
      if (e.target.hasAttribute && e.target.hasAttribute('data-close')) close();
    });

    input.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        move(1);
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        move(-1);
      } else if (e.key === 'Enter') {
        if (active >= 0 && current[active]) {
          window.location.href = current[active].u;
        } else if (current.length) {
          window.location.href = current[0].u;
        }
      }
    });

    document.addEventListener('keydown', function (e) {
      var typing = /^(INPUT|TEXTAREA|SELECT)$/.test((e.target && e.target.tagName) || '');
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        if (isOpen()) close();
        else open();
      } else if (e.key === 'Escape' && isOpen()) {
        close();
      } else if (e.key === '/' && !isOpen() && !typing) {
        e.preventDefault();
        open();
      }
    });

    document.querySelectorAll('[data-search-open]').forEach(function (el) {
      el.addEventListener('click', function (e) {
        e.preventDefault();
        if (isOpen()) {
          input.focus();
          input.select();
        } else {
          open();
        }
      });
    });
  }

  function isOpen() {
    return !!(panel && !panel.hidden);
  }

  function open() {
    if (!panel) return;
    lastFocus = document.activeElement;
    panel.hidden = false;
    input.value = '';
    active = -1;
    render('');
    var top = panel.getBoundingClientRect().top + window.scrollY - 74;
    if (top > 0) window.scrollTo({ top: top, behavior: 'smooth' });
    setTimeout(function () {
      input.focus();
    }, 30);
  }

  function close() {
    if (!panel) return;
    panel.hidden = true;
    if (lastFocus && typeof lastFocus.focus === 'function') lastFocus.focus();
  }

  function move(step) {
    if (!current.length) return;
    active = (active + step + current.length) % current.length;
    Array.prototype.forEach.call(list.querySelectorAll('.sr-item'), function (el, i) {
      el.classList.toggle('is-active', i === active);
    });
    var el = list.querySelector('.sr-item.is-active');
    if (el) el.scrollIntoView({ block: 'nearest' });
  }

  function score(item, words) {
    var total = 0;
    var title = (item.t || '').toLowerCase();
    var kw = (item.k || '').toLowerCase();
    var desc = (item.d || '').toLowerCase();
    for (var i = 0; i < words.length; i++) {
      var w = words[i];
      var hit = 0;
      if (title.indexOf(w) >= 0) hit += 12;
      if (kw.indexOf(w) >= 0) hit += 6;
      if (desc.indexOf(w) >= 0) hit += 3;
      if (!hit) return 0;
      total += hit;
    }
    return total;
  }

  function highlight(text, words) {
    var out = escapeHtml(text);
    words.forEach(function (w) {
      if (!w) return;
      var re = new RegExp('(' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'gi');
      out = out.replace(re, '<mark>$1</mark>');
    });
    return out;
  }

  function render(raw) {
    var q = (raw || '').trim().toLowerCase();
    var words = q ? q.split(/\s+/) : [];
    current = q
      ? INDEX.map(function (it) {
          return { item: it, s: score(it, words) };
        })
          .filter(function (x) {
            return x.s > 0;
          })
          .sort(function (a, b) {
            return b.s - a.s;
          })
          .slice(0, 12)
          .map(function (x) {
            return x.item;
          })
      : INDEX.slice(0, 6);

    active = -1;

    if (!current.length) {
      list.innerHTML = '<div class="search-hint">没有匹配结果，试试「专线」「一元机场」「飞鸟云」。</div>';
      return;
    }

    list.innerHTML =
      (q ? '' : '<div class="search-hint" style="padding:6px 14px 8px">推荐浏览</div>') +
      current
        .map(function (it) {
          return (
            '<a class="sr-item" href="' +
            escapeHtml(it.u) +
            '"><b>' +
            (q ? highlight(it.t, words) : escapeHtml(it.t)) +
            '</b><small>' +
            (q ? highlight(it.d || '', words) : escapeHtml(it.d || '')) +
            '</small></a>'
          );
        })
        .join('');
  }

  function init() {
    if (!INDEX.length) return;
    build();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
