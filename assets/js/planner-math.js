/*
  MBM Wealth Planner: savings growth math.
  Runs entirely in the browser (and in Node for tests). No network, no storage.

  Effective monthly rate i = (1 + r/c)^(c/12) - 1, where r is the annual rate
  (as a decimal) and c is the number of compounding periods per year.
  Deposits are made at the END of each month by default, or at the START.
  The monthly deposit grows once a year by `increase` (as a decimal).
*/
(function (root) {
  "use strict";

  const COMPOUNDING = { monthly: 12, quarterly: 4, semiannually: 2, annually: 1 };

  function effectiveMonthlyRate(annualRate, periodsPerYear) {
    return Math.pow(1 + annualRate / periodsPerYear, periodsPerYear / 12) - 1;
  }

  /*
    p = {
      start: number >= 0,            starting amount
      monthly: number >= 0,          monthly contribution in year 1
      rate: number,                  annual rate as a decimal (0.07 = 7%)
      compounding: "monthly" | "quarterly" | "semiannually" | "annually",
      years: integer 1..60,
      timing: "end" | "start",       when each monthly deposit is made
      increase: number >= 0,         yearly increase in contribution (decimal), optional
      inflation: number >= 0,        yearly inflation (decimal), optional
    }
  */
  function project(p) {
    const c = COMPOUNDING[p.compounding];
    if (!c) throw new Error("Unknown compounding: " + p.compounding);
    const i = effectiveMonthlyRate(p.rate, c);
    const increase = p.increase || 0;
    const inflation = p.inflation || 0;
    const atStart = p.timing === "start";

    let balance = p.start;
    let contributed = p.start;
    const rows = [];
    for (let y = 1; y <= p.years; y++) {
      const deposit = p.monthly * Math.pow(1 + increase, y - 1);
      let yearContribution = 0;
      for (let m = 0; m < 12; m++) {
        if (atStart) { balance += deposit; balance *= 1 + i; }
        else { balance *= 1 + i; balance += deposit; }
        yearContribution += deposit;
      }
      contributed += yearContribution;
      rows.push({
        year: y,
        monthlyDeposit: deposit,
        yearContribution,
        contributed,
        interest: balance - contributed,
        balance,
        realBalance: balance / Math.pow(1 + inflation, y),
      });
    }
    const last = rows[rows.length - 1];
    return {
      monthlyRate: i,
      balance: last.balance,
      contributed: last.contributed,
      interest: last.interest,
      realBalance: last.realBalance,
      rows,
    };
  }

  /* Income comparisons. income is gross, per month or per year. */
  function incomeRatios(result, monthlyContribution, income, incomePeriod) {
    if (!(income > 0)) return null;
    const yearly = incomePeriod === "year" ? income : income * 12;
    const monthly = yearly / 12;
    return {
      yearlyIncome: yearly,
      contributionPctOfIncome: monthlyContribution / monthly,
      balancePctOfYearlyIncome: result.balance / yearly,
      balanceTimesYearlyIncome: result.balance / yearly,
    };
  }

  const api = { COMPOUNDING, effectiveMonthlyRate, project, incomeRatios };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.PlannerMath = api;
})(typeof window !== "undefined" ? window : globalThis);
