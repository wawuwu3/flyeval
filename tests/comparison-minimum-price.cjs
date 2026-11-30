const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../js/uav-assistant-widget.js'), 'utf8');
const context = {};
vm.createContext(context);
for (const name of ['comparisonAircraftPriceAvailable', 'chooseDistinctComparisonCandidates']) {
  const start = source.indexOf('  function ' + name + '(');
  const end = source.indexOf('\n  function ', start + 1);
  vm.runInContext(source.slice(start, end), context);
}
const profiles = ['balanced', 'endurance', 'value'].map(option_id => ({ option_id }));
const candidate = (uid, price, full = true, status = 'available') => ({
  uid, full_match: full, endurance_ratio: 0.99, motor: { sale_status: status },
  aircraft: { estimated_price_cny: price, hover_time_min: 30 }
});
const select = responses => context.chooseDistinctComparisonCandidates(responses, profiles);
const responses = [
  { candidates: [candidate('balanced', 76946.02)] },
  { candidates: [candidate('endurance', 11348.64)] },
  { candidates: [candidate('value', 15961.32)] }
];
assert.equal(select(responses)[2].candidate.uid, 'endurance');
responses[0].candidates.push(candidate('partial', 1, false), candidate('delisted', 2, true, 'delisted'), candidate('unknown', null));
assert.equal(select(responses)[2].candidate.uid, 'endurance');
responses[2] = { candidates: [], error: 'no_priced_feasible_candidate' };
assert.equal(select(responses)[2].candidate.uid, 'endurance');
assert.equal(select(responses)[2].error, '');
responses[0].candidates.push(candidate('cheapest', 9000));
assert.equal(select(responses)[2].candidate.uid, 'cheapest');
const empty = select(profiles.map(() => ({ candidates: [candidate('partial', 1, false)] })));
assert.equal(empty[2].candidate, null);
assert.equal(empty[2].error, 'no_priced_feasible_candidate');
console.log('PASS: cross-profile minimum, duplicate choices, infeasible/delisted/unknown prices, empty result.');
