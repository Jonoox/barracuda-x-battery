'use strict';
// Exercise the real JavaScript localization and formatting functions with a minimal DOM/Chart stub.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.join(__dirname, '..', 'ui');
const catalog = JSON.parse(fs.readFileSync(path.join(root, 'locales.json'), 'utf8'));
const label = { dataset: { i18n: 'Overview' }, textContent: '' };
const document = {
  documentElement: {},
  querySelectorAll: selector => selector === '[data-i18n]' ? [label] : [],
};
const sandbox = vm.createContext({
  window: { addEventListener() {} },
  document,
  Chart: { defaults: { font: {}, animation: {}, plugins: { legend: {}, tooltip: {} } } },
});
vm.runInContext(fs.readFileSync(path.join(root, 'app.js'), 'utf8'), sandbox);
const evaluate = expression => vm.runInContext(expression, sandbox);

function choose(lang) {
  sandbox.metaFixture = {
    language: lang,
    translations: lang === 'en' ? {} : Object.fromEntries(
      Object.entries(catalog).map(([key, entry]) => [key, entry[lang]])),
  };
  evaluate('applyLanguage(metaFixture)');
  assert.equal(document.documentElement.lang, lang);
}

choose('pl');
assert.equal(label.textContent, 'Przegląd');
assert.equal(evaluate('fmtDur(5400)'), '1 godz. 30 min');
assert.equal(evaluate('fmtRate(5.5)'), '5,5%/godz.');
assert.equal(evaluate('pctText(42)'), '42%');
assert.equal(evaluate('DAYS[0]'), 'Poniedziałek');
assert.equal(evaluate('t("Sessions: {count}", {count: 3})'), 'Sesje: 3');

choose('en');
assert.equal(label.textContent, 'Overview');
assert.equal(evaluate('fmtDur(5400)'), '1 h 30 min');
assert.equal(evaluate('fmtRate(5.5)'), '5.5%/h');
assert.equal(evaluate('pctText(42)'), '42%');

choose('tr');
assert.equal(label.textContent, 'Genel bakış');
assert.equal(evaluate('fmtDur(5400)'), '1 sa 30 dk');
assert.equal(evaluate('fmtRate(5.5)'), '%5,5/sa');
assert.equal(evaluate('pctText(42)'), '%42');
console.log('Language switching and JS formatting: OK');
