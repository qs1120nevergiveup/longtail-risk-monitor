// Long Tail Risk Monitor - Main App
(function() {
  'use strict';

  let rawData = null;
  let currentFilter = 'all';

  // 初始化
  document.addEventListener('DOMContentLoaded', function() {
    initFilters();
    loadData();
    loadWallet();
  });

  // 初始化筛选按钮
  function initFilters() {
    const buttons = document.querySelectorAll('.filter-btn');
    buttons.forEach(btn => {
      btn.addEventListener('click', function() {
        buttons.forEach(b => b.classList.remove('active'));
        this.classList.add('active');
        currentFilter = this.dataset.filter;
        renderTokens(rawData.tokens);
      });
    });
  }

  // 加载数据
  async function loadData() {
    try {
      const response = await fetch('data/latest.json');
      if (!response.ok) {
        throw new Error('HTTP ' + response.status);
      }
      rawData = await response.json();
      renderAll();
    } catch (err) {
      console.error('Failed to load data:', err);
      document.getElementById('load-error').classList.remove('hidden');
    }
  }

  // 加载钱包视图（只读，wallet.py 生成 data/wallet.json）
  async function loadWallet() {
    const body = document.getElementById('wallet-body');
    try {
      const response = await fetch('data/wallet.json');
      if (!response.ok) {
        throw new Error('HTTP ' + response.status);
      }
      renderWallet(await response.json());
    } catch (err) {
      console.error('Failed to load wallet:', err);
      body.innerHTML = '<p class="wallet-note">钱包数据暂未生成（wallet.py 生成 '
        + 'site/data/wallet.json 后展示）。</p>';
    }
  }

  // 渲染钱包视图：地址 + 总值 + 持仓表（空钱包显示“暂无持仓”）
  function renderWallet(w) {
    const body = document.getElementById('wallet-body');
    const total = (typeof w.total_usd === 'number')
      ? '$' + w.total_usd.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})
      : '--';
    let html = '<div class="wallet-address">地址：<span class="wallet-addr">'
      + escapeHtml(w.address || '--') + '</span></div>'
      + '<div class="wallet-total">总值：' + total + ' · '
      + (w.token_count || 0) + ' 只币</div>';
    if (w.note) {
      html += '<div class="wallet-note">' + escapeHtml(w.note) + '</div>';
    }
    if (w.status === 'empty') {
      html += '<div class="wallet-empty">空钱包 · 暂无持仓</div>';
    } else if (w.tokens && w.tokens.length > 0) {
      html += '<table class="wallet-table"><thead><tr>'
        + '<th>币</th><th>余额</th><th>价格</th><th>价值</th></tr></thead><tbody>';
      w.tokens.forEach(function(t) {
        html += '<tr><td>' + escapeHtml(t.symbol || '?') + '</td>'
          + '<td>' + Number(t.balance || 0).toLocaleString('en-US', {maximumFractionDigits: 4}) + '</td>'
          + '<td>$' + Number(t.price_usd || 0).toLocaleString('en-US', {maximumFractionDigits: 6}) + '</td>'
          + '<td>$' + Number(t.value_usd || 0).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2}) + '</td></tr>';
      });
      html += '</tbody></table>';
    }
    if (w.generated_cst) {
      html += '<div class="wallet-gen">生成时间：' + escapeHtml(w.generated_cst) + '</div>';
    }
    html += '<div class="wallet-note">只读展示，不连接钱包、不交易。Data by CoinGecko API (onchain).</div>';
    body.innerHTML = html;
  }

  // 渲染所有内容
  function renderAll() {
    renderGenTime();
    renderSampleBanner();
    renderStats();
    renderTokens(rawData.tokens || []);
  }

  // 渲染生成时间
  function renderGenTime() {
    const genTimeEl = document.getElementById('gen-time');
    if (rawData.generated_cst) {
      genTimeEl.textContent = rawData.generated_cst + ' CST';
    } else if (rawData.generated_utc) {
      genTimeEl.textContent = rawData.generated_utc + ' UTC';
    } else {
      genTimeEl.textContent = '--';
    }
  }

  // 渲染示例横幅
  function renderSampleBanner() {
    const banner = document.getElementById('sample-banner');
    const sampleText = document.getElementById('sample-text');
    
    if (rawData.sample_from) {
      const genCst = rawData.generated_cst || '未知时间';
      sampleText.textContent = '示例数据 · 生成于 ' + genCst + ' CST · 下次实跑后自动更新';
      banner.classList.remove('hidden');
    } else {
      banner.classList.add('hidden');
    }
  }

  // 渲染统计卡片
  function renderStats() {
    const universe = rawData.universe;
    const counts = rawData.counts;

    document.getElementById('stat-markets').querySelector('.stat-value').textContent = universe.markets_rows;
    document.getElementById('stat-pool').querySelector('.stat-value').textContent = universe.longtail_pool;
    document.getElementById('stat-verified').querySelector('.stat-value').textContent = universe.verified;

    const countStr = '不碰 ' + counts.no_touch + ' · 小仓观察 ' + counts.small_watch + ' · 关注 ' + counts.watch;
    document.getElementById('stat-counts').querySelector('.stat-value').textContent = countStr;
  }

  // 渲染代币列表
  function renderTokens(tokens) {
    const container = document.getElementById('token-list');
    container.innerHTML = '';

    const filtered = currentFilter === 'all' 
      ? tokens 
      : tokens.filter(t => t.verdict === currentFilter);

    if (filtered.length === 0) {
      container.innerHTML = '<div class="empty-state">暂无数据</div>';
      return;
    }

    filtered.forEach(token => {
      const card = createTokenCard(token);
      container.appendChild(card);
    });
  }

  // 创建代币卡片
  function createTokenCard(token) {
    const card = document.createElement('div');
    card.className = 'token-card';

    // 徽章类名映射
    const badgeClass = token.verdict === '不碰' ? 'no-touch' 
      : token.verdict === '小仓观察' ? 'small-watch' : 'watch';

    // 格式化价格
    const priceFormatted = formatPrice(token.price);

    // 格式化涨跌幅（按正负着色）
    const chg24Formatted = formatChange(token.chg24);
    const chg7Formatted = formatChange(token.chg7);
    const chg24Class = token.chg24 >= 0 ? 'positive' : 'negative';
    const chg7Class = token.chg7 >= 0 ? 'positive' : 'negative';

    // 格式化市值
    const mcapFormatted = formatMcap(token.mcap);

    // 格式化 24h 量
    const vol24Formatted = formatMcap(token.vol24);

    // 量能突破（24h 量 / 近 7 日均量，≥ 2.0x 触发）
    const spikeText = token.spike !== null ? token.spike + 'x' : '未知';

    // 量峰突破（24h 量 > 前 19 日单日量峰值）
    const peakText = token.vol_breakout === true ? '是'
      : token.vol_breakout === false ? '否' : '未知';

    // LLM 解释：只展示逐数核对通过的；失败时回退规则理由，不展示
    let llmHtml = '';
    if (token.explained_by === 'llm' && token.verified === true
        && token.llm_explanation) {
      llmHtml = `
      <div class="token-llm">
        <span class="ai-badge">AI 解释 · 逐数核对通过</span>
        <div class="llm-text">${escapeHtml(token.llm_explanation)}</div>
        <div class="llm-note">AI 只解释已核验的数字，不参与结论与止损决策。</div>
      </div>`;
    }

    // 三关口
    let gatesHtml = '';
    if (token.verdict === '不碰') {
      gatesHtml = '<div class="gates-title">三关口：</div><div style="color:#999;">不设买入价</div>';
    } else if (token.gates) {
      gatesHtml = `
        <div class="gates-title">三关口：</div>
        <div class="gates-values">
          <span class="gate-item">L1: ${formatPrice(token.gates.L1)}</span>
          <span class="gate-item">L2: ${formatPrice(token.gates.L2)}</span>
          <span class="gate-item">L3: ${formatPrice(token.gates.L3)}</span>
        </div>
      `;
    }

    card.innerHTML = `
      <div class="token-header">
        <div>
          <span class="token-rank">#${token.rank_in_brief}</span>
          <span class="token-symbol">${token.symbol}</span>
          <span class="token-name">${token.name}</span>
        </div>
        <span class="badge ${badgeClass}">${token.verdict}</span>
      </div>

      <div class="token-price-row">
        <span class="price-cell">$${priceFormatted}</span>
        <span class="chg-cell ${chg24Class}">${chg24Formatted}</span>
        <span class="chg-cell ${chg7Class}">${chg7Formatted}</span>
      </div>

      <div class="token-details">
        <div class="detail-item">
          <span class="detail-label">市值</span>
          <span>${mcapFormatted}</span>
        </div>
        <div class="detail-item">
          <span class="detail-label">排名</span>
          <span>${token.mcap_rank === 9999 ? '未知' : '#' + token.mcap_rank}</span>
        </div>
        <div class="detail-item">
          <span class="detail-label">24h 量</span>
          <span>${vol24Formatted}</span>
        </div>
        <div class="detail-item">
          <span class="detail-label">量/市值</span>
          <span>${token.vol_mcap.toFixed(3)}</span>
        </div>
        <div class="detail-item">
          <span class="detail-label">量能突破</span>
          <span>${spikeText}</span>
        </div>
        <div class="detail-item">
          <span class="detail-label">量峰突破</span>
          <span>${peakText}</span>
        </div>
      </div>

      ${gatesHtml}

      <div class="token-reason">
        <strong>规则理由：</strong>${token.reason}
      </div>

      ${llmHtml}
    `;

    return card;
  }

  // 转义 HTML：LLM 文本直接进 innerHTML 前必须转义
  function escapeHtml(s) {
    return String(s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  // 格式化价格：>=1 显示 4 位小数，<1 显示 6 位小数
  function formatPrice(price) {
    if (price >= 1) {
      return price.toFixed(4);
    } else {
      return price.toFixed(6);
    }
  }

  // 格式化涨跌幅：带 +/- 符号
  function formatChange(chg) {
    const sign = chg >= 0 ? '+' : '';
    return sign + chg.toFixed(2) + '%';
  }

  // 格式化市值：$xx.xxM
  function formatMcap(value) {
    const m = value / 1000000;
    if (m >= 100) {
      return '$' + m.toFixed(0) + 'M';
    } else if (m >= 10) {
      return '$' + m.toFixed(1) + 'M';
    } else {
      return '$' + m.toFixed(2) + 'M';
    }
  }
})();
