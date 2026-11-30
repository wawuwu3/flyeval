const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.join(__dirname, '..', 'js');
const langs = fs.readFileSync(path.join(root, 'langs.js'), 'utf8');
const widget = fs.readFileSync(path.join(root, 'uav-assistant-widget.js'), 'utf8');
const manual = fs.readFileSync(path.join(root, 'ajaxReCalc.js'), 'utf8');
const context = { window: { langDict: { preLang: 'zh' } } };
vm.createContext(context);

function loadFunctions(source, names, indent = '') {
  for (const name of names) {
    const start = source.indexOf(indent + 'function ' + name + '(');
    const end = source.indexOf('\n' + indent + 'function ', start + 1);
    assert(start >= 0, `${name} exists`);
    vm.runInContext(source.slice(start, end < 0 ? undefined : end), context);
  }
}

vm.runInContext(langs.slice(langs.indexOf('var uavPriceUsdToCny'), langs.indexOf('function applyItemLang')), context);
loadFunctions(widget, ['comparisonAircraftPriceAvailable', 'comparisonAircraftPriceLabel', 'comparisonAircraftPriceTitle', 'comparisonComponentPriceTitle'], '  ');
context.selectionV2Text = key => key;
loadFunctions(manual, ['selectionV2AircraftPriceParts', 'selectionV2ComponentPriceTitles']);

const candidate = {
  aircraft: {
    estimated_price_cny: 6676.1,
    price_breakdown: {
      motor_set_cny: 667.61, esc_set_cny: 667.61,
      propeller_set_cny: 667.61, battery_cny: 4673.27,
      size_factor: 1, motor_price_kind: 'observed'
    }
  }
};
const labels = { setPrice: 'Aircraft', priceUnknown: 'Unknown', priceEstimateNote: 'Estimate', componentObservedPrice: 'Listed', observedShort: 'Listed', componentUnitPrice: 'Unit' };
assert.equal(context.comparisonAircraftPriceLabel(candidate, labels), 'Aircraft ≈¥6,676.10');
assert.equal(context.comparisonComponentPriceTitle(candidate, 'motor_set_cny', 'motor_price_kind', 2, labels, true), 'Listed ¥333.81');

context.window.langDict.preLang = 'en';
assert.equal(context.comparisonAircraftPriceLabel(candidate, labels), 'Aircraft ≈$1,000.00');
assert.equal(context.comparisonComponentPriceTitle(candidate, 'motor_set_cny', 'motor_price_kind', 2, labels, true), 'Listed $50.00');
assert.match(context.comparisonAircraftPriceTitle(candidate, labels), /2026-10-21 reference rate/);
assert.equal(context.selectionV2ComponentPriceTitles('aircraft:6676.1:1:667.61:667.61:667.61:observed:official:predicted:battery:4673.27', '2:1')[0].startsWith('componentObservedPrice $50.00'), true);
console.log('PASS: CNY/USD amounts, component unit prices, and conversion disclosure.');
