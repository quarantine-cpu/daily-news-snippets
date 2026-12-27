/**
 * Daily News Snippets - Client Application Logic
 */

// Application State
const state = {
  snippets: [],
  activeCategory: 'all',
  searchQuery: '',
  onlyBookmarked: false,
  onlyBreaking: false,
  viewMode: 'grid',
  currentModalSnippet: null,
  exportFormat: 'markdown',
  tts: {
    synth: window.speechSynthesis || null,
    utterance: null,
    isPlaying: false,
    isPaused: false,
    rate: 1.0,
    currentSnippetId: null
  }
};

let searchDebounceTimer = null;

// Category Badge Color Map
const CATEGORY_COLORS = {
  World: 'bg-blue-500/15 text-blue-400 border-blue-500/30',
  Technology: 'bg-purple-500/15 text-purple-400 border-purple-500/30',
  Business: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
  Science: 'bg-cyan-500/15 text-cyan-400 border-cyan-500/30',
  Health: 'bg-pink-500/15 text-pink-400 border-pink-500/30',
  Entertainment: 'bg-amber-500/15 text-amber-400 border-amber-500/30'
};

const CATEGORY_EMOJIS = {
  World: '🌍',
  Technology: '💻',
  Business: '📈',
  Science: '🔬',
  Health: '🩺',
  Entertainment: '🎬'
};

// Initialize Application
let deferredInstallPrompt = null;

document.addEventListener('DOMContentLoaded', () => {
  initTheme();
  applyUrlShortcuts();
  fetchSnippets();
  fetchStats();
  setupKeyboardShortcuts();
  registerServiceWorker();
  setupInstallPrompt();
});

// Handle PWA shortcut query params (?filter=breaking|bookmarked&category=...)
function applyUrlShortcuts() {
  const params = new URLSearchParams(window.location.search);
  const cat = params.get('category');
  const filter = params.get('filter');
  if (cat) {
    state.activeCategory = cat;
    document.querySelectorAll('.cat-pill').forEach(btn => {
      if (btn.getAttribute('data-cat') === cat) {
        btn.className = 'cat-pill active px-3.5 py-1.5 text-xs font-semibold rounded-full bg-blue-600 text-white shadow-sm transition-all';
      } else {
        btn.className = 'cat-pill px-3.5 py-1.5 text-xs font-medium rounded-full bg-slate-800 text-slate-300 hover:bg-slate-700 hover:text-white transition-all';
      }
    });
  }
  if (filter === 'breaking') {
    state.onlyBreaking = true;
    const btn = document.getElementById('btn-filter-breaking');
    if (btn) btn.className = 'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-red-500/20 text-red-300 border border-red-500/40 transition-colors';
  } else if (filter === 'bookmarked') {
    state.onlyBookmarked = true;
    const btn = document.getElementById('btn-filter-bookmarked');
    if (btn) btn.className = 'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-amber-500/20 text-amber-300 border border-amber-500/40 transition-colors';
  }
}

// Register Service Worker for offline caching & PWA/TWA installability
function registerServiceWorker() {
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch((err) => {
      console.warn('Service worker registration skipped:', err);
    });
  }
}

// Capture native Install App prompt (Android Chrome / Desktop Chromium)
function setupInstallPrompt() {
  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    deferredInstallPrompt = e;
    const btn = document.getElementById('install-app-btn');
    if (btn) btn.classList.remove('hidden');
  });
  window.addEventListener('appinstalled', () => {
    deferredInstallPrompt = null;
    const btn = document.getElementById('install-app-btn');
    if (btn) btn.classList.add('hidden');
    showToast('✅ Daily News Snippets installed!', 'success');
  });
  if (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) {
    const btn = document.getElementById('install-app-btn');
    if (btn) btn.classList.add('hidden');
  }
}

async function promptInstallApp() {
  if (deferredInstallPrompt) {
    deferredInstallPrompt.prompt();
    const { outcome } = await deferredInstallPrompt.userChoice;
    deferredInstallPrompt = null;
    if (outcome === 'accepted') {
      showToast('📲 Installing Daily News Snippets...', 'success');
    }
    return;
  }
  const modal = document.getElementById('modal-install');
  if (modal) modal.classList.remove('hidden');
}

function closeInstallModal() {
  const modal = document.getElementById('modal-install');
  if (modal) modal.classList.add('hidden');
}

// Theme Management
function initTheme() {
  const savedTheme = localStorage.getItem('dns_theme') || 'dark';
  if (savedTheme === 'light') {
    document.documentElement.classList.remove('dark');
  } else {
    document.documentElement.classList.add('dark');
  }
}

function toggleTheme() {
  const isDark = document.documentElement.classList.toggle('dark');
  localStorage.setItem('dns_theme', isDark ? 'dark' : 'light');
  showToast(isDark ? '🌙 Dark mode enabled' : '☀️ Light mode enabled', 'info');
}

// Fetch & Load Snippets from API
async function fetchSnippets() {
  try {
    const params = new URLSearchParams();
    if (state.activeCategory && state.activeCategory !== 'all') {
      params.append('category', state.activeCategory);
    }
    if (state.searchQuery.trim()) {
      params.append('q', state.searchQuery.trim());
    }
    if (state.onlyBookmarked) {
      params.append('bookmarked', 'true');
    }
    if (state.onlyBreaking) {
      params.append('breaking', 'true');
    }
    params.append('limit', '60');

    const res = await fetch(`/api/snippets?${params.toString()}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    
    state.snippets = data.snippets || [];
    renderSnippets();
    updateTicker();
    updateSummaryLabels();
  } catch (err) {
    console.error('Failed to fetch news snippets:', err);
    showToast('Could not load latest news snippets. Checking fallback...', 'error');
  }
}

// Fetch Stats for Badges
async function fetchStats() {
  try {
    const res = await fetch('/api/stats');
    if (!res.ok) return;
    const stats = await res.json();
    const savedBadge = document.getElementById('saved-badge-count');
    if (savedBadge) {
      savedBadge.textContent = stats.bookmarked_count || 0;
    }
  } catch (e) {
    console.warn('Failed to fetch stats:', e);
  }
}

// Render Snippets into Grid or List
function renderSnippets() {
  const container = document.getElementById('snippets-grid');
  const emptyState = document.getElementById('empty-state');
  const visibleCount = document.getElementById('visible-count');

  visibleCount.textContent = state.snippets.length;

  if (state.snippets.length === 0) {
    container.innerHTML = '';
    emptyState.classList.remove('hidden');
    return;
  }
  emptyState.classList.add('hidden');

  if (state.viewMode === 'list') {
    container.className = 'flex flex-col space-y-3';
    container.innerHTML = state.snippets.map(s => renderListSnippetHtml(s)).join('');
  } else {
    container.className = 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5';
    container.innerHTML = state.snippets.map(s => renderCardSnippetHtml(s)).join('');
  }
}

// Format Relative Time
function formatRelativeTime(dateStr) {
  try {
    const date = new Date(dateStr);
    const now = new Date();
    const diffSecs = Math.floor((now - date) / 1000);
    if (diffSecs < 60) return 'Just now';
    if (diffSecs < 3600) return `${Math.floor(diffSecs / 60)}m ago`;
    if (diffSecs < 86400) return `${Math.floor(diffSecs / 3600)}h ago`;
    return `${Math.floor(diffSecs / 86400)}d ago`;
  } catch (e) {
    return 'Today';
  }
}

// Card Snippet HTML Template
function renderCardSnippetHtml(s) {
  const catColor = CATEGORY_COLORS[s.category] || 'bg-slate-800 text-slate-300 border-slate-700';
  const catEmoji = CATEGORY_EMOJIS[s.category] || '📰';
  const isBookmarked = s.is_bookmarked === 1;
  const relTime = formatRelativeTime(s.published_at);
  const bullets = Array.isArray(s.bullet_points) ? s.bullet_points : [];
  const hasImage = s.image_url && s.image_url.startsWith('http');

  const bulletsHtml = bullets.slice(0, 3).map(b => `
    <li class="flex items-start gap-1.5 text-xs text-slate-300">
      <span class="leading-relaxed">${escapeHtml(b)}</span>
    </li>
  `).join('');

  return `
    <article class="news-card flex flex-col bg-slate-900 border border-slate-800/90 rounded-2xl overflow-hidden hover:border-slate-700 shadow-md">
      
      <!-- Top Media / Gradient Header -->
      ${hasImage ? `
        <div class="relative w-full h-44 bg-slate-800 overflow-hidden cursor-pointer" onclick="openDetailModal(${s.id})">
          <img src="${escapeHtml(s.image_url)}" alt="${escapeHtml(s.title)}" class="w-full h-full object-cover transition-transform duration-300 hover:scale-105" loading="lazy" onerror="this.parentElement.style.display='none'" />
          <div class="absolute inset-0 bg-gradient-to-t from-slate-900 via-transparent to-transparent"></div>
        </div>
      ` : ''}

      <div class="p-5 flex-1 flex flex-col justify-between space-y-4">
        
        <!-- Category & Publisher Row -->
        <div class="space-y-2">
          <div class="flex items-center justify-between gap-2">
            <div class="flex items-center gap-1.5">
              <span class="px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${catColor}">
                ${catEmoji} ${escapeHtml(s.category)}
              </span>
              ${s.is_breaking ? `
                <span class="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-red-500/15 text-red-400 border border-red-500/30 animate-pulse">
                  Breaking
                </span>
              ` : ''}
            </div>
            <div class="flex items-center gap-1.5 text-[11px] text-slate-400">
              <span>⏱️ ${s.reading_time_min} min read</span>
            </div>
          </div>

          <!-- Title -->
          <h3 onclick="openDetailModal(${s.id})" class="text-base font-bold text-slate-100 leading-snug cursor-pointer hover:text-blue-400 transition-colors line-clamp-2">
            ${escapeHtml(s.title)}
          </h3>

          <!-- Publisher & Date -->
          <div class="flex items-center gap-2 text-xs text-slate-400">
            <span class="font-medium text-slate-300">${escapeHtml(s.publisher)}</span>
            <span>•</span>
            <span>${relTime}</span>
          </div>

          <!-- Summary Snippet -->
          <p class="text-xs text-slate-300/90 leading-relaxed line-clamp-3">
            ${escapeHtml(s.summary)}
          </p>

          <!-- 3-Bullet Quick Takeaways -->
          ${bullets.length > 0 ? `
            <div class="pt-2 border-t border-slate-800/80">
              <div class="text-[11px] font-semibold text-slate-400 uppercase tracking-wider mb-1.5">Key Points:</div>
              <ul class="space-y-1.5">
                ${bulletsHtml}
              </ul>
            </div>
          ` : ''}
        </div>

        <!-- Action Buttons Footer -->
        <div class="pt-3 border-t border-slate-800/80 flex items-center justify-between gap-2">
          
          <div class="flex items-center gap-1">
            <!-- TTS Audio Button -->
            <button
              title="Narrate Snippet (TTS)"
              onclick="speakSnippetById(${s.id}, event)"
              class="p-2 rounded-lg bg-slate-800 hover:bg-blue-600/20 hover:text-blue-400 text-slate-300 transition-all active:scale-95"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z"/></svg>
            </button>

            <!-- Copy Snippet Button -->
            <button
              title="Copy 60s Summary"
              onclick="copySnippetSummary(${s.id}, event)"
              class="p-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 transition-all active:scale-95"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/></svg>
            </button>

            <!-- Bookmark Button -->
            <button
              title="${isBookmarked ? 'Remove Bookmark' : 'Bookmark Snippet'}"
              onclick="toggleBookmark(${s.id}, event)"
              class="p-2 rounded-lg bg-slate-800 hover:bg-slate-700 ${isBookmarked ? 'text-amber-400' : 'text-slate-400 hover:text-slate-200'} transition-all active:scale-95"
            >
              <svg class="w-4 h-4" fill="${isBookmarked ? 'currentColor' : 'none'}" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z"/></svg>
            </button>
          </div>

          <!-- Read Full Link & Detail Modal -->
          <div class="flex items-center gap-2">
            <button
              onclick="openDetailModal(${s.id})"
              class="px-2.5 py-1 text-xs font-semibold rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 transition-colors"
            >
              Details
            </button>
            <a
              href="${escapeHtml(s.url)}"
              target="_blank"
              rel="noopener noreferrer"
              title="Open Original Publisher Article"
              class="p-2 text-slate-400 hover:text-blue-400 transition-colors"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"/></svg>
            </a>
          </div>

        </div>

      </div>
    </article>
  `;
}

// Compact List Snippet HTML Template
function renderListSnippetHtml(s) {
  const catColor = CATEGORY_COLORS[s.category] || 'bg-slate-800 text-slate-300 border-slate-700';
  const isBookmarked = s.is_bookmarked === 1;
  const relTime = formatRelativeTime(s.published_at);

  return `
    <div class="p-4 bg-slate-900 border border-slate-800 rounded-xl flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 hover:border-slate-700 transition-all">
      <div class="space-y-1.5 flex-1 min-w-0">
        <div class="flex items-center gap-2">
          <span class="px-2 py-0.5 rounded-full text-[10px] font-semibold border ${catColor}">${escapeHtml(s.category)}</span>
          ${s.is_breaking ? '<span class="px-1.5 py-0.2 rounded text-[9px] font-bold uppercase bg-red-500/15 text-red-400">Breaking</span>' : ''}
          <span class="text-xs font-medium text-slate-300">${escapeHtml(s.publisher)}</span>
          <span class="text-xs text-slate-500">• ${relTime}</span>
        </div>
        <h4 onclick="openDetailModal(${s.id})" class="text-sm font-bold text-slate-100 hover:text-blue-400 cursor-pointer truncate">
          ${escapeHtml(s.title)}
        </h4>
        <p class="text-xs text-slate-400 line-clamp-1">${escapeHtml(s.summary)}</p>
      </div>

      <div class="flex items-center gap-2 shrink-0 self-end sm:self-center">
        <button onclick="speakSnippetById(${s.id}, event)" class="p-2 rounded bg-slate-800 hover:bg-slate-700 text-slate-300"><svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z"/></svg></button>
        <button onclick="toggleBookmark(${s.id}, event)" class="p-2 rounded bg-slate-800 hover:bg-slate-700 ${isBookmarked ? 'text-amber-400' : 'text-slate-400'}"><svg class="w-3.5 h-3.5" fill="${isBookmarked ? 'currentColor' : 'none'}" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z"/></svg></button>
        <button onclick="openDetailModal(${s.id})" class="px-2.5 py-1 text-xs rounded bg-slate-800 hover:bg-slate-700 text-slate-200">View</button>
      </div>
    </div>
  `;
}

// Update Top Breaking News Marquee Ticker
function updateTicker() {
  const ticker = document.getElementById('ticker-content');
  if (!ticker) return;

  const breakingOrTop = state.snippets.slice(0, 10);
  if (breakingOrTop.length === 0) return;

  const items = breakingOrTop.map(s => `
    <span class="inline-flex items-center gap-2 mr-8 cursor-pointer hover:text-blue-400" onclick="openDetailModal(${s.id})">
      <span class="font-bold text-slate-100">${escapeHtml(s.title)}</span>
      <span class="text-slate-400">(${escapeHtml(s.publisher)})</span>
      <span class="text-slate-600">•</span>
    </span>
  `).join('');

  ticker.innerHTML = items + items; // Duplicate for smooth infinite loop
}

// Update Filter Summary
function updateSummaryLabels() {
  const label = document.getElementById('active-filter-label');
  if (!label) return;

  const parts = [];
  if (state.activeCategory !== 'all') parts.push(state.activeCategory);
  if (state.onlyBookmarked) parts.push('Bookmarked Only');
  if (state.onlyBreaking) parts.push('Breaking Only');
  if (state.searchQuery) parts.push(`Query: "${state.searchQuery}"`);

  if (parts.length > 0) {
    label.textContent = parts.join(' | ');
    label.classList.remove('hidden');
  } else {
    label.classList.add('hidden');
  }
}

// Category Selection
function setCategory(cat) {
  state.activeCategory = cat;
  document.querySelectorAll('.cat-pill').forEach(btn => {
    if (btn.getAttribute('data-cat') === cat) {
      btn.className = 'cat-pill active px-3.5 py-1.5 text-xs font-semibold rounded-full bg-blue-600 text-white shadow-sm transition-all';
    } else {
      btn.className = 'cat-pill px-3.5 py-1.5 text-xs font-medium rounded-full bg-slate-800 text-slate-300 hover:bg-slate-700 hover:text-white transition-all';
    }
  });
  fetchSnippets();
}

// Search with Debounce
function handleSearch(val) {
  state.searchQuery = val;
  const clearBtn = document.getElementById('clear-search-btn');
  if (clearBtn) {
    if (val.trim()) clearBtn.classList.remove('hidden');
    else clearBtn.classList.add('hidden');
  }

  clearTimeout(searchDebounceTimer);
  searchDebounceTimer = setTimeout(() => {
    fetchSnippets();
  }, 250);
}

function clearSearch() {
  state.searchQuery = '';
  const searchInput = document.getElementById('search-input');
  if (searchInput) searchInput.value = '';
  const clearBtn = document.getElementById('clear-search-btn');
  if (clearBtn) clearBtn.classList.add('hidden');
  fetchSnippets();
}

// Toggle Bookmarked Only Filter
function toggleBookmarkFilter() {
  state.onlyBookmarked = !state.onlyBookmarked;
  const btn = document.getElementById('btn-filter-bookmarked');
  if (state.onlyBookmarked) {
    btn.className = 'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-amber-500/20 text-amber-300 border border-amber-500/40 transition-colors';
  } else {
    btn.className = 'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-700 text-slate-300 border border-slate-700 transition-colors';
  }
  fetchSnippets();
}

// Toggle Breaking Only Filter
function toggleBreakingFilter() {
  state.onlyBreaking = !state.onlyBreaking;
  const btn = document.getElementById('btn-filter-breaking');
  if (state.onlyBreaking) {
    btn.className = 'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-red-500/20 text-red-300 border border-red-500/40 transition-colors';
  } else {
    btn.className = 'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-700 text-slate-300 border border-slate-700 transition-colors';
  }
  fetchSnippets();
}

// Switch View Mode (Grid vs Compact List)
function setViewMode(mode) {
  state.viewMode = mode;
  const gridBtn = document.getElementById('btn-view-grid');
  const listBtn = document.getElementById('btn-view-list');
  if (mode === 'grid') {
    gridBtn.className = 'p-1.5 rounded bg-slate-700 text-blue-400';
    listBtn.className = 'p-1.5 rounded text-slate-400 hover:text-slate-200';
  } else {
    listBtn.className = 'p-1.5 rounded bg-slate-700 text-blue-400';
    gridBtn.className = 'p-1.5 rounded text-slate-400 hover:text-slate-200';
  }
  renderSnippets();
}

// Reset All Filters
function resetFilters() {
  state.activeCategory = 'all';
  state.searchQuery = '';
  state.onlyBookmarked = false;
  state.onlyBreaking = false;
  clearSearch();
  setCategory('all');
  const bBtn = document.getElementById('btn-filter-bookmarked');
  if (bBtn) bBtn.className = 'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-700 text-slate-300 border border-slate-700 transition-colors';
  const brkBtn = document.getElementById('btn-filter-breaking');
  if (brkBtn) brkBtn.className = 'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-700 text-slate-300 border border-slate-700 transition-colors';
  fetchSnippets();
}

// Toggle Bookmark via API
async function toggleBookmark(snippetId, event) {
  if (event) event.stopPropagation();
  try {
    const res = await fetch(`/api/snippets/${snippetId}/bookmark`, { method: 'POST' });
    if (!res.ok) throw new Error('Bookmark failed');
    const data = await res.json();
    
    // Update local state
    const snippet = state.snippets.find(s => s.id === snippetId);
    if (snippet) {
      snippet.is_bookmarked = data.is_bookmarked ? 1 : 0;
    }
    
    renderSnippets();
    fetchStats();
    showToast(data.is_bookmarked ? '🔖 Snippet saved to Bookmarks' : 'Removed from Bookmarks', 'info');
  } catch (err) {
    showToast('Failed to update bookmark', 'error');
  }
}

// Copy Snippet Summary to Clipboard
function copySnippetSummary(snippetId, event) {
  if (event) event.stopPropagation();
  const s = state.snippets.find(x => x.id === snippetId);
  if (!s) return;

  const text = `📰 ${s.title}\n\n${s.summary}\n\nSource: ${s.publisher} (${s.url})`;
  navigator.clipboard.writeText(text).then(() => {
    showToast('📋 60-Second summary copied to clipboard!', 'success');
  }).catch(() => {
    showToast('Failed to copy', 'error');
  });
}

// Trigger Live News Refresh
async function triggerLiveRefresh() {
  const btn = document.getElementById('refresh-btn');
  const icon = document.getElementById('refresh-icon');
  if (icon) icon.classList.add('animate-spin');
  if (btn) btn.disabled = true;

  showToast('🔄 Synchronizing latest RSS/Atom daily news feeds...', 'info');

  try {
    await fetch('/api/refresh', { method: 'POST' });
    setTimeout(async () => {
      await fetchSnippets();
      await fetchStats();
      if (icon) icon.classList.remove('animate-spin');
      if (btn) btn.disabled = false;
      showToast('✅ Feeds refreshed with latest public news snippets!', 'success');
    }, 2000);
  } catch (e) {
    if (icon) icon.classList.remove('animate-spin');
    if (btn) btn.disabled = false;
    showToast('Failed to refresh feeds', 'error');
  }
}

// Modal Detail Handlers
function openDetailModal(snippetId) {
  const s = state.snippets.find(x => x.id === snippetId);
  if (!s) return;
  state.currentModalSnippet = s;

  document.getElementById('modal-title').textContent = s.title;
  document.getElementById('modal-summary').textContent = s.summary;
  document.getElementById('modal-publisher').textContent = `${s.publisher} • ${formatRelativeTime(s.published_at)}`;
  
  const catBadge = document.getElementById('modal-category-badge');
  catBadge.textContent = `${CATEGORY_EMOJIS[s.category] || ''} ${s.category}`;
  catBadge.className = `px-2.5 py-0.5 rounded-full text-xs font-semibold border ${CATEGORY_COLORS[s.category] || ''}`;

  const brkBadge = document.getElementById('modal-breaking-badge');
  if (s.is_breaking) brkBadge.classList.remove('hidden');
  else brkBadge.classList.add('hidden');

  const imgContainer = document.getElementById('modal-image-container');
  const img = document.getElementById('modal-image');
  if (s.image_url && s.image_url.startsWith('http')) {
    img.src = s.image_url;
    imgContainer.classList.remove('hidden');
  } else {
    imgContainer.classList.add('hidden');
  }

  const bulletsList = document.getElementById('modal-bullets');
  const bullets = Array.isArray(s.bullet_points) ? s.bullet_points : [];
  bulletsList.innerHTML = bullets.map(b => `
    <li class="p-2.5 rounded-xl bg-slate-800/80 border border-slate-700/60 leading-relaxed">
      ${escapeHtml(b)}
    </li>
  `).join('');

  const sourceLink = document.getElementById('modal-link-source');
  sourceLink.href = s.url;

  document.getElementById('modal-detail').classList.remove('hidden');
}

function closeDetailModal() {
  document.getElementById('modal-detail').classList.add('hidden');
}

function copyModalSnippet() {
  if (!state.currentModalSnippet) return;
  copySnippetSummary(state.currentModalSnippet.id);
}

function playModalSnippetAudio() {
  if (!state.currentModalSnippet) return;
  speakSnippet(state.currentModalSnippet);
}

// Text-to-Speech (TTS) Narration Engine
function speakSnippetById(snippetId, event) {
  if (event) event.stopPropagation();
  const s = state.snippets.find(x => x.id === snippetId);
  if (s) speakSnippet(s);
}

function speakSnippet(snippet) {
  if (!state.tts.synth) {
    showToast('Audio Narration (TTS) is not supported in this browser.', 'error');
    return;
  }

  // Stop any active utterance
  state.tts.synth.cancel();

  const title = snippet.title;
  const summary = snippet.summary;
  const bullets = Array.isArray(snippet.bullet_points) ? snippet.bullet_points.map(b => b.replace(/[📌🔍💡]/g, '')).join('. ') : '';
  const narrative = `${title}. Published by ${snippet.publisher}. 60-second summary: ${summary}. Key points: ${bullets}.`;

  const utterance = new SpeechSynthesisUtterance(narrative);
  utterance.rate = state.tts.rate;
  utterance.pitch = 1.0;

  utterance.onstart = () => {
    state.tts.isPlaying = true;
    state.tts.isPaused = false;
    state.tts.currentSnippetId = snippet.id;
    showAudioBar(snippet.title);
  };

  utterance.onend = () => {
    state.tts.isPlaying = false;
    state.tts.isPaused = false;
    hideAudioBar();
  };

  utterance.onerror = () => {
    state.tts.isPlaying = false;
    hideAudioBar();
  };

  state.tts.utterance = utterance;
  state.tts.synth.speak(utterance);
}

function showAudioBar(title) {
  const bar = document.getElementById('audio-player-bar');
  const titleElem = document.getElementById('audio-snippet-title');
  if (titleElem) titleElem.textContent = title;
  if (bar) bar.classList.remove('hidden');
}

function hideAudioBar() {
  const bar = document.getElementById('audio-player-bar');
  if (bar) bar.classList.add('hidden');
}

function toggleTtsPlayPause() {
  if (!state.tts.synth) return;
  if (state.tts.synth.speaking) {
    if (state.tts.synth.paused) {
      state.tts.synth.resume();
      state.tts.isPaused = false;
    } else {
      state.tts.synth.pause();
      state.tts.isPaused = true;
    }
  }
}

function stopTts() {
  if (state.tts.synth) {
    state.tts.synth.cancel();
  }
  state.tts.isPlaying = false;
  state.tts.isPaused = false;
  hideAudioBar();
}

function changeTtsRate(rateVal) {
  state.tts.rate = parseFloat(rateVal) || 1.0;
  if (state.tts.isPlaying && state.tts.currentSnippetId) {
    const s = state.snippets.find(x => x.id === state.tts.currentSnippetId);
    if (s) speakSnippet(s);
  }
}

// Modal: Compose Snippet / URL
function openComposeModal() {
  document.getElementById('modal-compose').classList.remove('hidden');
}

function closeComposeModal() {
  document.getElementById('modal-compose').classList.add('hidden');
}

function setComposeTab(tab) {
  const tabUrl = document.getElementById('tab-btn-url');
  const tabManual = document.getElementById('tab-btn-manual');
  const formUrl = document.getElementById('form-parse-url');
  const formManual = document.getElementById('form-manual-snippet');

  if (tab === 'url') {
    tabUrl.className = 'px-4 py-2 text-xs font-semibold text-blue-400 border-b-2 border-blue-500';
    tabManual.className = 'px-4 py-2 text-xs font-medium text-slate-400 hover:text-slate-200';
    formUrl.classList.remove('hidden');
    formManual.classList.add('hidden');
  } else {
    tabManual.className = 'px-4 py-2 text-xs font-semibold text-blue-400 border-b-2 border-blue-500';
    tabUrl.className = 'px-4 py-2 text-xs font-medium text-slate-400 hover:text-slate-200';
    formManual.classList.remove('hidden');
    formUrl.classList.add('hidden');
  }
}

async function handleParseUrlSubmit(event) {
  event.preventDefault();
  const url = document.getElementById('input-parse-url').value.trim();
  const category = document.getElementById('select-parse-category').value;
  const btn = document.getElementById('btn-submit-parse');

  if (!url) return;
  btn.disabled = true;
  btn.textContent = 'Extracting & Summarizing Article...';

  try {
    const res = await fetch('/api/parse-url', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url, category })
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Extraction failed');
    }

    const snippet = await res.json();
    closeComposeModal();
    document.getElementById('form-parse-url').reset();
    showToast('✨ Article successfully summarized and added!', 'success');
    await fetchSnippets();
    await fetchStats();
    if (snippet.id) openDetailModal(snippet.id);
  } catch (e) {
    showToast(`Error: ${e.message}`, 'error');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Fetch, Summarize & Publish';
  }
}

async function handleManualSubmit(event) {
  event.preventDefault();
  const title = document.getElementById('input-manual-title').value.trim();
  const category = document.getElementById('select-manual-category').value;
  const publisher = document.getElementById('input-manual-publisher').value.trim();
  const content = document.getElementById('input-manual-content').value.trim();
  const is_breaking = document.getElementById('check-manual-breaking').checked;

  try {
    const res = await fetch('/api/snippets', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, category, publisher, content, is_breaking })
    });

    if (!res.ok) throw new Error('Submission failed');
    const snippet = await res.json();
    closeComposeModal();
    document.getElementById('form-manual-snippet').reset();
    showToast('✨ Custom news snippet published!', 'success');
    await fetchSnippets();
    await fetchStats();
    if (snippet.id) openDetailModal(snippet.id);
  } catch (e) {
    showToast('Failed to create snippet', 'error');
  }
}

// Modal: Export Digest
async function openExportModal() {
  document.getElementById('modal-export').classList.remove('hidden');
  await loadExportPreview('markdown');
}

function closeExportModal() {
  document.getElementById('modal-export').classList.add('hidden');
}

async function loadExportPreview(format) {
  state.exportFormat = format;
  const tabMd = document.getElementById('export-tab-md');
  const tabJson = document.getElementById('export-tab-json');
  const preview = document.getElementById('export-preview-content');

  if (format === 'markdown') {
    tabMd.className = 'px-3 py-1.5 text-xs font-semibold rounded-lg bg-blue-600 text-white';
    tabJson.className = 'px-3 py-1.5 text-xs font-medium rounded-lg bg-slate-800 text-slate-300 hover:bg-slate-700';
  } else {
    tabJson.className = 'px-3 py-1.5 text-xs font-semibold rounded-lg bg-blue-600 text-white';
    tabMd.className = 'px-3 py-1.5 text-xs font-medium rounded-lg bg-slate-800 text-slate-300 hover:bg-slate-700';
  }

  preview.value = 'Generating daily digest...';
  try {
    const res = await fetch(`/api/export?format=${format}`);
    if (!res.ok) throw new Error('Export error');
    if (format === 'json') {
      const data = await res.json();
      preview.value = JSON.stringify(data, null, 2);
    } else {
      const text = await res.text();
      preview.value = text;
    }
  } catch (e) {
    preview.value = 'Failed to generate export content.';
  }
}

function copyExportContent() {
  const content = document.getElementById('export-preview-content').value;
  navigator.clipboard.writeText(content).then(() => {
    showToast('📋 Export digest copied to clipboard!', 'success');
  });
}

function downloadExportFile() {
  const content = document.getElementById('export-preview-content').value;
  const ext = state.exportFormat === 'json' ? 'json' : 'md';
  const mime = state.exportFormat === 'json' ? 'application/json' : 'text/markdown';
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `daily-news-digest-${new Date().toISOString().split('T')[0]}.${ext}`;
  a.click();
  URL.revokeObjectURL(url);
  showToast('💾 Daily digest file downloaded!', 'success');
}

// Keyboard Shortcuts
function setupKeyboardShortcuts() {
  document.addEventListener('keydown', (e) => {
    // Focus search on '/'
    if (e.key === '/' && document.activeElement.tagName !== 'INPUT' && document.activeElement.tagName !== 'TEXTAREA') {
      e.preventDefault();
      const searchInput = document.getElementById('search-input');
      if (searchInput) searchInput.focus();
    }
    // Close modals on Escape
    if (e.key === 'Escape') {
      closeDetailModal();
      closeComposeModal();
      closeExportModal();
      closeInstallModal();
    }
  });
}

// Toast Notifications
function showToast(message, type = 'info') {
  const container = document.getElementById('toast-container');
  if (!container) return;

  const toast = document.createElement('div');
  const bgClass = type === 'error' ? 'bg-red-950 border-red-800 text-red-200' :
                  type === 'success' ? 'bg-emerald-950 border-emerald-800 text-emerald-200' :
                  'bg-slate-900 border-slate-700 text-slate-200';

  toast.className = `px-4 py-3 rounded-xl border ${bgClass} text-xs font-medium shadow-2xl flex items-center gap-2 transform transition-all duration-300 pointer-events-auto`;
  toast.innerHTML = `<span>${escapeHtml(message)}</span>`;

  container.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(-10px)';
    setTimeout(() => toast.remove(), 300);
  }, 3500);
}

// HTML Entity Escaper
function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}
