// Attach CSRF token to HTMX requests
function getCookie(name) {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(';').shift();
}

document.addEventListener('htmx:configRequest', (evt) => {
  const csrftoken = getCookie('csrftoken');
  if (csrftoken) {
    evt.detail.headers['X-CSRFToken'] = csrftoken;
  }
});

document.addEventListener('DOMContentLoaded', () => {
  /* ============ VIEW SWITCHING ============ */
  const titles = {
    dashboard:'Executive Dashboard', workspace:'Material Workspace', create:'Create Material',
    bulkupload:'Bulk Upload Center', approvals:'Approvals',
    importhistory:'Import History'
  };
  window.switchView = function(name){
    document.querySelectorAll('.view').forEach(v=>v.classList.remove('active'));
    const targetView = document.getElementById('view-'+name);
    if(targetView) targetView.classList.add('active');
    document.querySelectorAll('.nav-item[data-view]').forEach(n=>n.classList.remove('active'));
    const navBtn = document.querySelector('.nav-item[data-view="'+name+'"]');
    if(navBtn) navBtn.classList.add('active');
    const titleEl = document.getElementById('pageTitle');
    if(titleEl && titles[name]) titleEl.textContent = titles[name];
    const breadcrumbEl = document.getElementById('breadcrumb');
    if(breadcrumbEl && titles[name]) breadcrumbEl.innerHTML = 'Home <span>/</span> Material Master <span>/</span> <b>'+titles[name]+'</b>';
  };

  document.querySelectorAll('.nav-item[data-view]').forEach(btn=>{
    btn.addEventListener('click', ()=>{
      if(btn.dataset.view === 'create'){ newMaterial(); }
      else{ switchView(btn.dataset.view); }
    });
  });

  /* ============ DARK MODE ============ */
  const themeToggle = document.getElementById('themeToggle');
  if(themeToggle){
    themeToggle.addEventListener('click', ()=>{
      const html = document.documentElement;
      const next = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      html.setAttribute('data-theme', next);
    });
  }

  /* ============ TOASTS ============ */
  window.showToast = function(msg){
    const wrap = document.getElementById('toastWrap');
    if(!wrap) return;
    const t = document.createElement('div');
    t.className = 'toast';
    t.innerHTML = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M20 6L9 17l-5-5"/></svg>' + msg;
    wrap.appendChild(t);
    setTimeout(()=>{ t.style.opacity='0'; t.style.transition='opacity .25s'; setTimeout(()=>t.remove(),250); }, 2400);
  };

  const exportBtn = document.getElementById('exportBtn');
  if(exportBtn) exportBtn.addEventListener('click', ()=> showToast('Preparing export of current view…'));
  const colChooserBtn = document.getElementById('colChooserBtn');
  if(colChooserBtn) colChooserBtn.addEventListener('click', ()=> showToast('Column chooser would open here'));

  /* ============ NOTIFICATIONS DROPDOWN ============ */
  const notifBtn = document.getElementById('notifBtn');
  const notifDropdown = document.getElementById('notifDropdown');
  if(notifBtn && notifDropdown){
    notifBtn.addEventListener('click', (e)=>{ e.stopPropagation(); notifDropdown.classList.toggle('show'); });
    document.addEventListener('click', ()=> notifDropdown.classList.remove('show'));
  }

  /* ============ COMMAND PALETTE ============ */
  const cmdkOverlay = document.getElementById('cmdkOverlay');
  function openCmdkFn(){ if(cmdkOverlay) { cmdkOverlay.classList.add('show'); const inp = document.getElementById('cmdkInput'); if(inp) inp.focus(); } }
  window.closeCmdk = function(){ if(cmdkOverlay) cmdkOverlay.classList.remove('show'); };
  const openCmdkBtn = document.getElementById('openCmdk');
  if(openCmdkBtn) openCmdkBtn.addEventListener('click', openCmdkFn);
  if(cmdkOverlay) cmdkOverlay.addEventListener('click', (e)=>{ if(e.target === cmdkOverlay) closeCmdk(); });

  document.addEventListener('keydown', (e)=>{
    if((e.ctrlKey||e.metaKey) && e.key.toLowerCase()==='k'){ e.preventDefault(); openCmdkFn(); }
    if(e.key === 'Escape') closeCmdk();
  });

  /* ============ WORKVIEW TABLE / CARD TOGGLE & SELECT ============ */
  const tableViewBtn = document.getElementById('tableViewBtn');
  const cardViewBtn = document.getElementById('cardViewBtn');
  const tableCard = document.getElementById('tableCard');
  const cardGrid = document.getElementById('cardGrid');

  if(tableViewBtn && cardViewBtn && tableCard && cardGrid){
    tableViewBtn.addEventListener('click', function(){
      this.classList.add('active'); cardViewBtn.classList.remove('active');
      tableCard.style.display=''; cardGrid.style.display='none';
    });
    cardViewBtn.addEventListener('click', function(){
      this.classList.add('active'); tableViewBtn.classList.remove('active');
      tableCard.style.display='none'; cardGrid.style.display='grid';
    });
  }

  const selectAll = document.getElementById('selectAll');
  if(selectAll){
    selectAll.addEventListener('change', (e)=>{
      document.querySelectorAll('.row-chk').forEach(cb=>{ cb.checked = e.target.checked; cb.closest('tr').classList.toggle('selected', e.target.checked); });
      updateBulkBar();
    });
  }

  window.updateBulkBar = function(){
    const n = document.querySelectorAll('.row-chk:checked').length;
    const countEl = document.getElementById('bulkCount');
    if(countEl) countEl.textContent = n;
    const bulkBar = document.getElementById('bulkBar');
    if(bulkBar) bulkBar.classList.toggle('show', n>0);
  };

  window.clearSelection = function(){
    document.querySelectorAll('.row-chk').forEach(cb=>{ cb.checked=false; cb.closest('tr').classList.remove('selected'); });
    if(selectAll) selectAll.checked=false;
    updateBulkBar();
  };

  document.querySelectorAll('.row-chk').forEach(cb=>{
    cb.addEventListener('change', ()=>{
      cb.closest('tr').classList.toggle('selected', cb.checked);
      updateBulkBar();
    });
  });

  // Create material helpers
  window.newMaterial = function(){
    switchView('create');
  };
});
