/*
  Tests for assets/js/planner-math.js.
  Run from the Landing_Page folder:  node tools/test_planner.js
  Expected values are computed independently with closed-form annuity formulas.
*/
const M = require("../assets/js/planner-math.js");

let passed = 0, failed = 0;
function near(name, actual, expected, tol) {
  const ok = Math.abs(actual - expected) <= tol;
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}: got ${actual.toFixed(2)}, expected ${expected.toFixed(2)} (±${tol})`);
  ok ? passed++ : failed++;
}
function eq(name, actual, expected) {
  const ok = actual === expected;
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}: got ${actual}, expected ${expected}`);
  ok ? passed++ : failed++;
}
const fvAnnuity = (pmt, i, n) => pmt * (Math.pow(1 + i, n) - 1) / i;

// 1. The check case from the brief: $500/month, 7%, monthly, 30 years, end of month = about $609,985.
const base = { start: 0, monthly: 500, rate: 0.07, compounding: "monthly", years: 30, timing: "end" };
const r1 = M.project(base);
near("Check case $500/mo, 7%, monthly, 30y", r1.balance, 609985, 1);
near("Check case closed form", r1.balance, fvAnnuity(500, 0.07 / 12, 360), 0.01);
eq("Total contributed", Math.round(r1.contributed), 180000);
near("Interest = balance - contributed", r1.interest, r1.balance - 180000, 1e-6);
eq("Year rows", r1.rows.length, 30);

// 2. Start-of-month deposits = end-of-month x (1 + i).
const r2 = M.project({ ...base, timing: "start" });
near("Start of month = end x (1+i)", r2.balance, r1.balance * (1 + 0.07 / 12), 0.01);

// 3. Effective monthly rate for each compounding frequency.
near("Monthly rate, monthly comp", M.effectiveMonthlyRate(0.07, 12) * 1e6, (0.07 / 12) * 1e6, 1e-6);
near("Monthly rate, annual comp", M.effectiveMonthlyRate(0.07, 1) * 1e6, (Math.pow(1.07, 1 / 12) - 1) * 1e6, 1e-6);
near("Monthly rate, quarterly comp", M.effectiveMonthlyRate(0.08, 4) * 1e6, (Math.pow(1.02, 1 / 3) - 1) * 1e6, 1e-6);
// Annual compounding: a lump sum of 1,000 for 10 years = 1000 x 1.07^10.
near("Lump sum, annual comp, 10y", M.project({ start: 1000, monthly: 0, rate: 0.07, compounding: "annually", years: 10, timing: "end" }).balance, 1000 * Math.pow(1.07, 10), 0.01);
// Semiannual: lump sum 1,000 at 6% for 5 years = 1000 x 1.03^10.
near("Lump sum, semiannual comp, 5y", M.project({ start: 1000, monthly: 0, rate: 0.06, compounding: "semiannually", years: 5, timing: "end" }).balance, 1000 * Math.pow(1.03, 10), 0.01);

// 4. Zero interest: balance = everything contributed.
const r4 = M.project({ start: 2500, monthly: 100, rate: 0, compounding: "monthly", years: 5, timing: "end" });
near("0% interest", r4.balance, 2500 + 100 * 60, 1e-9);
near("0% interest, no interest earned", r4.interest, 0, 1e-9);

// 5. Starting amount adds its own compounded growth.
const r5 = M.project({ ...base, start: 10000 });
near("Starting amount adds 10,000 x (1+i)^360", r5.balance - r1.balance, 10000 * Math.pow(1 + 0.07 / 12, 360), 0.01);

// 6. Yearly contribution increase: year 2 deposits are 3% higher.
const r6 = M.project({ start: 0, monthly: 100, rate: 0, compounding: "monthly", years: 2, timing: "end", increase: 0.03 });
near("3% raise, 0% rate, 2y", r6.balance, 1200 + 1236, 1e-9);
near("Year 2 monthly deposit", r6.rows[1].monthlyDeposit, 103, 1e-9);

// 7. Inflation: today's money = balance / (1 + inflation)^years.
const r7 = M.project({ ...base, inflation: 0.03 });
near("Today's money at 3% inflation", r7.realBalance, r1.balance / Math.pow(1.03, 30), 0.01);

// 8. Income ratios.
const ratios = M.incomeRatios(r1, 500, 5000, "month");
near("Contribution as % of income (500 / 5,000)", ratios.contributionPctOfIncome * 100, 10, 1e-9);
near("Balance x yearly income (60,000)", ratios.balanceTimesYearlyIncome, r1.balance / 60000, 1e-9);
const ratiosYear = M.incomeRatios(r1, 500, 60000, "year");
near("Yearly income entered directly", ratiosYear.contributionPctOfIncome * 100, 10, 1e-9);
eq("No income gives no ratios", M.incomeRatios(r1, 500, 0, "month"), null);

console.log(`\n${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
