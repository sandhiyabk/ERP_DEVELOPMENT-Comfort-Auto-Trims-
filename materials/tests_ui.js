const fs = require('fs');
const path = require('path');
const vm = require('vm');

const HTML_PATH = path.join(__dirname, '..', 'templates', 'materials', 'index.html');
const html = fs.readFileSync(HTML_PATH, 'utf8');

function extractInlineScript(content) {
  const scripts = [...content.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)];
  const inline = scripts.find((m) => !m[1].includes('src'));
  if (!inline) throw new Error('No inline <script> found in index.html');
  return inline[2];
}

function makeEl() {
  return {
    innerHTML: '',
    textContent: '',
    value: '',
    disabled: false,
    checked: false,
    hidden: false,
    style: {},
    classList: {
      add() {},
      remove() {},
      toggle() {},
      contains() { return false; },
    },
    setAttribute() {},
    getAttribute() { return null; },
    appendChild() {},
    remove() {},
    addEventListener() {},
    focus() {},
    querySelectorAll() { return []; },
    querySelector() { return null; },
    parentElement: null,
    dataset: {},
  };
}

function makeDocument() {
  const els = new Map();
  return {
    getElementById(id) {
      if (!els.has(id)) els.set(id, makeEl());
      return els.get(id);
    },
    querySelectorAll() { return []; },
    querySelector() { return null; },
    addEventListener() {},
    createElement() { return makeEl(); },
    cookie: '',
    title: '',
  };
}

// Represents the records the Django ORM would return from Supabase.
function seedMaterials() {
  return [
    { id: 1, materialNumber: 'R184321370', materialDesc: 'Vardhman B6823 - A11702 TKT 40 NYLON 6.6 3000m', materialType: 'RAW', baseUnit: 'PCE', plant: 'HSR1', status: 'approved', updated: 'Today, 11:02', dateISO: '2026-08-08', submittedBy: 'Sreekanth K', allFields: {} },
    { id: 2, materialNumber: 'F220981004', materialDesc: 'Comfort Auto Trims - Seat Cover Assembly Std.', materialType: 'FIN', baseUnit: 'PCE', plant: 'HSR1', status: 'draft', updated: 'Yesterday', dateISO: '2026-08-07', submittedBy: 'Sreekanth K', allFields: {} },
    { id: 3, materialNumber: 'P330761120', materialDesc: 'PACK - Corrugated Carton 24x18x12', materialType: 'PACK', baseUnit: 'PCE', plant: 'CHN1', status: 'changes', updated: 'Yesterday', dateISO: '2026-08-07', submittedBy: 'Arun M', allFields: {} },
    { id: 4, materialNumber: 'S771102934', materialDesc: 'Bonded Nylon Thread TKT 20 White', materialType: 'SEMI', baseUnit: 'M', plant: 'HSR2', status: 'pending', updated: '2 days ago', dateISO: '2026-08-06', submittedBy: 'Arun M', allFields: {} },
  ];
}

let saveSeq = 0;
function makeFetchStub() {
  return async (url, opts) => {
    const method = (opts && opts.method) || 'GET';
    if (method === 'GET') {
      return { ok: true, status: 200, json: async () => ({ materials: seedMaterials() }) };
    }
    const body = JSON.parse((opts && opts.body) || '{}');
    const payload = body.payload || {};
    const isSubmit = String(url).includes('submit');
    saveSeq += 1;
    const material = {
      id: 9000 + saveSeq,
      materialNumber: payload.materialNumber || ('M' + (900000000 + saveSeq)),
      materialDesc: payload.materialDesc || 'Untitled material',
      materialType: payload.materialType || 'RAW',
      baseUnit: payload.baseUnit || 'PCE',
      plant: payload.plant || 'HSR1',
      status: isSubmit ? 'pending' : 'draft',
      updated: 'Just now',
      dateISO: '2026-08-14',
      submittedBy: payload.submittedBy || 'Sreekanth K',
      allFields: payload,
    };
    return { ok: true, status: 200, json: async () => ({ ok: true, material }) };
  };
}

const sandbox = {
  console,
  Math,
  Number,
  String,
  Date,
  isNaN,
  setTimeout,
  clearTimeout,
  document: makeDocument(),
  fetch: makeFetchStub(),
};
vm.createContext(sandbox);

const code = extractInlineScript(html) + `
;this.__tests = {
  collectErrors: collectErrors,
  countTabErrors: countTabErrors,
  submitMaterial: submitMaterial,
  saveDraft: saveDraft,
  loadMaterials: loadMaterials,
  renderTable: renderTable,
  selectRole: selectRole,
  FIELD_GROUPS: FIELD_GROUPS,
  getSampleData: function () { return sampleData; },
  getFormData: function () { return formData; },
  getErrors: function () { return errors; },
  getEditingIndex: function () { return editingIndex; },
  getTableHTML: function () { return document.getElementById('matTable').innerHTML; },
  getCurrentRole: function () { return currentRole; },
  setCurrentRole: function (r) { currentRole = r; },
  setApproverAuthenticated: function (a) { approverAuthenticated = a; },
};
`;
vm.runInContext(code, sandbox);

const t = sandbox.__tests;
const assert = (cond, msg) => {
  if (!cond) {
    console.error('FAIL:', msg);
    process.exit(1);
  }
  console.log('ok:', msg);
};

const REQUIRED = {
  companyId: 'COAT',
  materialDesc: 'Test Material',
  materialType: 'RAW',
  baseUnit: 'PCE',
  hsnSac: '54010000',
  salesOrg: 'HSR1',
  plant: 'HSR1',
  procurementType: 'EX',
  currencyCode: 'INR',
  valueGroup: 'RM',
};

const countRequired = () =>
  t.FIELD_GROUPS.flatMap((g) => g.fields).filter((f) => f.req).length;

async function main() {
  // 0) Dashboard loads persisted records from the Django ORM API.
  await t.loadMaterials();
  assert(t.getSampleData().length === 4, 'dashboard loads persisted records from the API');

  // 1) Submit with all required fields empty must be BLOCKED (no server call, no record).
  {
    const total = countRequired();
    const before = t.getSampleData().length;
    const pendingBefore = t.getSampleData().filter((r) => r.status === 'pending').length;
    t.submitMaterial();
    const errCount = Object.keys(t.getErrors()).length;
    assert(errCount === total, `blocked submit reports ${total} missing required fields (got ${errCount})`);
    assert(t.getSampleData().length === before, 'blocked submit must NOT create a record');
    const pendingAfter = t.getSampleData().filter((r) => r.status === 'pending').length;
    assert(pendingAfter === pendingBefore, 'blocked submit must NOT create a new pending material');
  }

  // 2) Tab counts reflect the number of missing required fields per tab.
  {
    const general = t.FIELD_GROUPS.find((g) => g.key === 'general');
    assert(t.countTabErrors(general) === 5, 'General tab shows 5 missing required fields');
  }

  // 3) Submit with all required fields filled must persist a pending material.
  {
    const fd = t.getFormData();
    Object.entries(REQUIRED).forEach(([id, val]) => { fd[id] = val; });
    const before = t.getSampleData().length;
    await t.submitMaterial();
    assert(t.getSampleData().length === before + 1, 'valid submit creates a record');
    assert(t.getSampleData()[0].status === 'pending', 'valid submit creates a pending material');
    assert(Object.keys(t.getErrors()).length === 0, 'no validation errors remain after valid submit');
  }

  // 4) Save Draft must still work even when required fields are empty.
  {
    const fd = t.getFormData();
    Object.keys(REQUIRED).forEach((id) => { delete fd[id]; });
    const before = t.getSampleData().length;
    await t.saveDraft();
    assert(t.getSampleData().length === before + 1, 'Save Draft creates a draft even when required fields are empty');
    assert(t.getSampleData()[0].status === 'draft', 'saved record is a draft');
  }

  // 5) Edit (pencil) icon is shown for Draft/Rejected rows but hidden for Approved/Under Review.
  {
    t.renderTable();
    const rows = t.getTableHTML().split('<tr>');
    const rowFor = (matNo) => rows.find((b) => b.includes(matNo) && b.includes('matno'));
    assert(rowFor('F220981004').includes('title="Edit material"'), 'draft row shows Edit icon');
    assert(rowFor('P330761120').includes('title="Edit material"'), 'rejected row shows Edit icon');
    assert(!rowFor('S771102934').includes('title="Edit material"'), 'under-review row hides Edit icon');
    assert(!rowFor('R184321370').includes('title="Edit material"'), 'approved row hides Edit icon');
    assert(/title="Edit material" onclick="openFullPage\(\d+\)"/.test(rowFor('F220981004')), 'draft row Edit opens the wizard in edit mode (no readOnly)');
  }

  // 6) Delete (trash) icon is shown only for Draft rows.
  {
    t.renderTable();
    const rows = t.getTableHTML().split('<tr>');
    const rowFor = (matNo) => rows.find((b) => b.includes(matNo) && b.includes('matno'));
    assert(rowFor('F220981004').includes('title="Delete material"'), 'draft row shows Delete icon');
    assert(!rowFor('P330761120').includes('title="Delete material"'), 'rejected row hides Delete icon');
    assert(!rowFor('S771102934').includes('title="Delete material"'), 'under-review row hides Delete icon');
    assert(!rowFor('R184321370').includes('title="Delete material"'), 'approved row hides Delete icon');
    assert(/title="Delete material" onclick="askDelete\(\d+\)"/.test(rowFor('F220981004')), 'draft row Delete opens the confirm overlay');
  }

  // 7) Selecting Approver when already logged in as Approver shows message and does not switch.
  {
    t.setCurrentRole('approver');
    t.setApproverAuthenticated(true);
    t.selectRole('approver');
    assert(t.getCurrentRole() === 'approver', 'already in Approver stays in Approver');
  }

  console.log('\nAll UI persistence tests passed.');
}

main().then(
  () => {},
  (err) => {
    console.error('FAIL:', err && err.message ? err.message : err);
    process.exit(1);
  }
);
