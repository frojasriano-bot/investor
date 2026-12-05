# Research Summary: Why Warren Buffett's Alpha Is So High

This document synthesizes the core academic literature that explains Warren Buffett /
Berkshire Hathaway's long-run outperformance, and translates the findings into a
concrete, computable factor model used by this project's screener (see
`../src/`). Nothing here is investment advice — it's a research basis for a
rules-based educational screening tool.

---

## 1. The central paper: "Buffett's Alpha"

**Frazzini, A., Kabiller, D., & Pedersen, L. H. (2018).** *Buffett's Alpha.*
Financial Analysts Journal, 74(4), 35–55. (Originally NBER Working Paper No. 19681, 2013.)

- Peer-reviewed published version: [Financial Analysts Journal, Taylor &
  Francis, DOI 10.2469/faj.v74.n4.3](https://www.tandfonline.com/doi/full/10.2469/faj.v74.n4.3)
- Open-access preprint (same paper, pre-journal-formatting): [NBER Working
  Paper No. 19681](https://www.nber.org/system/files/working_papers/w19681/w19681.pdf)
  (NBER is a peer institution working-paper series, standard pre-publication
  venue in economics/finance, not a commercial or blog source)

**Headline findings:**

1. From 1976–2017, Berkshire Hathaway achieved a **Sharpe ratio of 0.76**, roughly
   double the broad stock market's, and higher than *any other stock or mutual
   fund with a 30+ year track record* in the authors' sample.
2. Berkshire did experience **large drawdowns and high volatility** — Buffett's
   edge is not a smooth ride, it's a superior *long-run* risk-adjusted return
   that requires patience through underperforming stretches.
3. The authors regress Berkshire's returns against standard risk factors. Once you
   control for exposure to two specific factors — **Betting-Against-Beta (BAB)**
   and **Quality-Minus-Junk (QMJ)** — Berkshire's abnormal alpha **drops to a
   statistically insignificant ~0.3% annualized** for the publicly-traded stock
   portion of the portfolio. In other words: *Buffett's "magic" is largely
   explained by a specific, replicable style, not unexplainable skill.*
4. Buffett uses **leverage of about 1.6-to-1 on average**, financed cheaply via
   insurance float (cost of float historically below Treasury bill rates) and
   other low-cost liabilities — not margin debt. This cheap, stable leverage
   amplifies his returns.
5. Decomposing the portfolio into public stocks vs. wholly-owned private
   companies, the **publicly traded stock-picking performs best** — suggesting
   the edge is mostly *stock selection*, not Buffett's effect on operating
   management.

**Their conclusion, in the authors' own framing:** Buffett has (a) found a
cheap and stable source of leverage, and (b) consistently bought **safe,
high-quality, cheap (undervalued)** stocks and held them for the long term.
These three ingredients — leverage, safety/quality, and cheapness — applied
with extraordinary discipline and patience, explain the bulk of his
performance.

---

## 2. Why safe, low-volatility stocks outperform: "Betting Against Beta"

**Frazzini, A., & Pedersen, L. H. (2014).** *Betting Against Beta.*
Journal of Financial Economics, 111(1), 1–25. DOI: 10.1016/j.jfineco.2013.10.005

- Peer-reviewed published version: [ScienceDirect/Elsevier record via
  RePEc](https://econpapers.repec.org/RePEc:eee:jfinec:v:111:y:2014:i:1:p:1-25)
- Open-access preprint: [NBER Working Paper No. 16601](https://www.nber.org/system/files/working_papers/w16601/w16601.pdf)

**Core idea:** Standard finance theory (CAPM) says higher-beta (more volatile)
stocks should earn proportionally higher returns. Empirically they don't — the
relationship is much flatter, and low-beta stocks earn *more* than CAPM
predicts on a risk-adjusted basis.

**Why:** Many real-world investors (e.g., pension funds, retail investors)
cannot or will not use leverage. To still get higher expected returns, they
buy high-beta/high-volatility stocks instead of leveraging up safe ones. This
structural demand **bids up risky stocks and bids down safe ones**, flattening
the risk-return line. An investor who *can* access cheap leverage can exploit
this by buying safe, low-beta stocks and leveraging them modestly — earning a
better risk-adjusted return than the market. This is exactly the mechanism
Frazzini-Kabiller-Pedersen find at work in Berkshire's portfolio.

**Takeaway for the bot:** favor lower-beta, lower-volatility, financially
sound (low-leverage, stable-earnings) companies over speculative high-beta
names.

---

## 3. What "quality" means quantitatively: "Quality Minus Junk"

**Asness, C. S., Frazzini, A., & Pedersen, L. H. (2019).** *Quality Minus Junk.*
Review of Accounting Studies, 24(1), 34–112. DOI: 10.1007/s11142-018-9470-2

- Peer-reviewed published version: [Springer/Review of Accounting
  Studies](https://link.springer.com/article/10.1007/s11142-018-9470-2)
- Open-access preprint (same paper, pre-journal-formatting): [Yale working
  paper copy](http://www.econ.yale.edu/~shiller/behfin/2013_04-10/asness-frazzini-pedersen.pdf)

QMJ defines "quality" as a composite of four measurable sub-factors, combined
into a single score:

| Sub-factor | Definition | Example metrics |
|---|---|---|
| **Profitability** | Profits per unit of book value/assets | ROE, ROA, gross margin, Novy-Marx gross profitability (gross profit / assets) |
| **Growth** | Growth in profitability over time | 5-year trend in margins/ROE |
| **Safety** | Low risk of financial distress | Low leverage, low earnings volatility, low beta |
| **Payout** | Fraction of profit returned to shareholders (signals it's real, not needed to plug holes) | Dividend + buyback yield, low share issuance |

A long high-quality / short low-quality (junk) portfolio earns a strong,
statistically significant risk-adjusted return (information ratio above 1) in
the U.S. and in 24 countries studied. Buying **profitable, safe, growing,
high-payout** companies — the opposite of unprofitable, risky, shrinking,
low-payout "junk" — is a distinct and durable premium.

---

## 4. "Quality" is partly just profitability in disguise: Novy-Marx

**Novy-Marx, R. (2013).** *The Other Side of Value: The Gross Profitability
Premium.* Journal of Financial Economics, 108(1), 1–28. DOI: 10.1016/j.jfineco.2013.01.003
(winner of the 2013 Fama-DFA Prize for the best JFE capital markets paper).

- Peer-reviewed published version: [ScienceDirect/Elsevier record via
  RePEc](https://econpapers.repec.org/RePEc:eee:jfinec:v:108:y:2013:i:1:p:1-28)
- Open-access preprint: [author's own copy, University of
  Rochester](https://mysimon.rochester.edu/novy-marx/research/OSoV.pdf)

**Key finding:** A very simple metric — **gross profit (revenue − cost of
goods sold) divided by total assets** — predicts the cross-section of stock
returns about as well as the classic value metric (book-to-market), and is
*negatively correlated* with value. This means a value investor can tilt
toward profitable, high-quality businesses (rather than cheap-but-mediocre
ones) **without giving up expected return or taking on extra risk** — buying
cheap AND good, not just cheap. Novy-Marx argues most "quality" signals are
really indirect ways of capturing profitability; profitability itself is the
cleanest version.

**Takeaway for the bot:** this is the academic justification for Buffett's
famous preference for "a wonderful company at a fair price" over "a fair
company at a wonderful price" — gross profitability is the most efficient
single proxy for that distinction.

---

## 5. The value premium itself: Fama & French

**Fama, E. F., & French, K. R. (1992).** *The Cross-Section of Expected
Stock Returns.* Journal of Finance, 47(2), 427–465. DOI: 10.1111/j.1540-6261.1992.tb04398.x

**Fama, E. F., & French, K. R. (1993).** *Common Risk Factors in the Returns
on Stocks and Bonds.* Journal of Financial Economics, 33(1), 3–56.
DOI: 10.1016/0304-405X(93)90023-5

- Peer-reviewed published versions: [Journal of Finance / Wiley, 1992
  paper](https://onlinelibrary.wiley.com/doi/10.1111/j.1540-6261.1992.tb04398.x) ·
  [JFE 1993 paper record via RePEc](https://econpapers.repec.org/RePEc:bla:jfinan:v:47:y:1992:i:2:p:427-65)
- Open-access preprint of the 1993 paper (author-hosted teaching copy):
  [bauer.uh.edu](https://www.bauer.uh.edu/rsusmel/phd/Fama-French_JFE93.pdf)

**Core finding:** High book-to-market ("value") stocks have historically
outperformed low book-to-market ("growth") stocks (the **HML** factor), and
this — together with market beta and size (**SMB**) — explains far more of
the cross-section of stock returns (~90%) than CAPM alone (~70%).

**Caveat (important, and worth being honest about):** the pure value premium
(cheap book-to-market alone, with no quality filter) has **weakened
materially in the last ~15–20 years**, especially versus mega-cap growth
stocks. This is exactly why the bot in this project does **not** use raw
book-to-market alone — it follows the Novy-Marx/QMJ insight and combines
cheapness with quality and safety, which is closer to what Buffett himself
and the Frazzini-Kabiller-Pedersen decomposition actually show drove his
returns.

---

## 6. Qualitative Buffett/Munger principles (for the "rationale" text, not scoring)

These come from Buffett's own shareholder letters and Graham's *The
Intelligent Investor*, which underpin the quantitative factors above:

- **Circle of competence** — only invest in businesses you can understand.
- **Durable competitive advantage ("economic moat")** — pricing power, brand,
  network effects, switching costs that protect long-run profitability.
- **Margin of safety** (Graham) — buy meaningfully below estimated intrinsic
  value to cushion against error/bad luck.
- **Long holding periods, low turnover** — compounding and tax efficiency
  reward patience; Buffett is famous for near-zero portfolio turnover on core
  holdings.
- **Owner-oriented, honest management** with rational capital allocation.
- **Avoid leverage at the company level you don't control** — Buffett avoids
  highly levered businesses even while using cheap leverage himself at the
  Berkshire holding-company level.

These are captured in the bot as qualitative rationale/flags rather than hard
numeric scores, since they require judgment that fundamentals data alone
can't fully encode.

---

## 7. Synthesis → the factor model used in this project

Putting it together, the literature says Buffett's edge ≈

```
cheap leverage  ×  (safety  +  quality/profitability  +  cheapness)  ×  long holding periods
```

Since this project is a **suggestion/screener tool, not a leveraged fund**, we
drop the leverage component (no borrowing) and implement a four-factor
**Buffett Score** per stock, each roughly equal-weighted and z-scored across
the screened universe:

1. **Quality / Profitability** — ROE, ROIC, gross margin, Novy-Marx gross
   profitability, profit trend.
2. **Safety** — low debt/equity, low beta, earnings stability (low volatility
   in EPS growth), interest coverage.
3. **Value / Cheapness** — P/E, P/B, EV/EBITDA, FCF yield relative to
   quality-adjusted peers (cheap *given* its quality, not cheap in isolation).
4. **Capital discipline / Payout** — dividend + buyback yield, share count
   trend, reasonable payout ratio.

A composite "Buffett Score" ranks the screened universe, and the dashboard
shows the factor breakdown + a plain-language rationale per stock so the
suggestion is explainable, not a black box.

---

## 8. Deep dive: additional academic literature

The four papers above (sections 1–5) are the core of the factor model. This
section goes further into adjacent literature — some of it reinforces the
model, some of it complicates or challenges it. Included for intellectual
honesty before "fine-tuning" any strategy on top of this research.

### 8.1 An independent academic replication: Martin & Puthenpurackal (2008)

**Martin, G. S., & Puthenpurackal, J. (2008).** *Imitation is the Sincerest
Form of Flattery: Warren Buffett and Berkshire Hathaway.* Working paper,
American University / University of Nevada, Las Vegas.

- Source: [SSRN working paper](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=806246)
- **Caveat on venue:** unlike the other papers in this document, this one
  appears to remain an SSRN working paper rather than a formally published,
  peer-reviewed journal article, despite being widely cited (including by
  the peer-reviewed *Buffett's Alpha* paper itself). Treated here as a
  well-known, heavily-cited working paper — a notch below the peer-reviewed
  sources elsewhere in this document — not as published, refereed research.

Studying Berkshire's equity portfolio from 1976–2006, this paper is a useful
cross-check on Frazzini-Kabiller-Pedersen because it was done independently
and earlier:

- Contrary to the popular narrative, it finds Berkshire's holdings skew
  toward **large-cap growth**, not classic deep-value, by the simple
  book-to-market definition of "value." This is an important nuance: Buffett
  is not a pure Fama-French "value" investor — he is a *quality-at-a-reasonable-price*
  investor, which is consistent with section 4 (Novy-Marx) more than raw HML.
- A copycat portfolio that bought Berkshire's disclosed holdings **one month
  after** the public 13F disclosure still earned **+10.75% abnormal return
  over the S&P 500** over the sample period — meaning Buffett's edge wasn't
  just about speed of information or front-running his own filings; the
  picks kept working even with a lag.
- The authors conclude Buffett, Munger, and the late Lou Simpson (GEICO's
  investment chief) show skill that's hard to fully explain away with
  market-efficiency arguments alone — a more skill-friendly reading than
  Frazzini-Kabiller-Pedersen's "it's mostly a replicable factor tilt" framing.
  **The honest takeaway: the two leading academic treatments of Buffett's
  performance partially disagree on how much is "factor exposure" vs.
  "genuine skill."** This project treats the factor-based explanation as the
  implementable part (skill/judgment isn't codeable), while acknowledging it
  likely doesn't capture 100% of the real Buffett edge.

### 8.2 Momentum: Jegadeesh & Titman (1993)

**Jegadeesh, N., & Titman, S. (1993).** *Returns to Buying Winners and
Selling Losers: Implications for Stock Market Efficiency.* Journal of
Finance, 48(1), 65–91. DOI: 10.1111/j.1540-6261.1993.tb04702.x

- Peer-reviewed published version: [Journal of Finance /
  Wiley](https://onlinelibrary.wiley.com/doi/abs/10.1111/j.1540-6261.1993.tb04702.x)
- Related peer-reviewed follow-up evaluation (also NBER/JF lineage):
  [NBER Working Paper No. 7159](https://www.nber.org/system/files/working_papers/w7159/w7159.pdf)

Buying recent "winners" (strong 3–12 month price performance) and selling
recent "losers" produced significant positive returns (~1.5%/month in the
original sample) not explained by CAPM beta, and this has replicated
internationally and across asset classes.

**Why this matters here, and why it's *not* in the current factor model:**
momentum is a real, persistent anomaly, but it is philosophically the
**opposite of Buffett's stated approach** — he explicitly buys on weakness
and is indifferent to (or contrarian against) recent price action ("be
greedy when others are fearful"). Momentum also has notorious violent crash
risk (sharp reversals, e.g. 2009) and requires much higher turnover, which
cuts against Buffett's low-turnover, tax-efficient compounding approach.
**Decision:** keep momentum out of the core Buffett Score, but it's worth
surfacing as a *separate, optional* diagnostic later (e.g., flag when a
high-scoring "Buffett stock" is also in a strong uptrend vs. knife-catching a
downtrend) rather than blending it into the composite.

### 8.3 The broader low-volatility anomaly: Ang, Hodrick, Xing & Zhang (2006)

**Ang, A., Hodrick, R. J., Xing, Y., & Zhang, X. (2006).** *The Cross-Section
of Volatility and Expected Returns.* Journal of Finance, 61(1), 259–299.

- Sources: [NBER](https://www.nber.org/system/files/working_papers/w10852/w10852.pdf) ·
  [Journal of Finance](https://onlinelibrary.wiley.com/doi/full/10.1111/j.1540-6261.2006.00836.x)

Independent of (and preceding) Frazzini-Pedersen's beta-based explanation,
this paper shows stocks with **high idiosyncratic volatility** earn
*abysmally low* average returns — an effect not explained by size,
book-to-market, momentum, or liquidity. This is a second, distinct academic
lineage (volatility-based rather than beta-based) arriving at a similar
conclusion to BAB: **calm, boring companies quietly outperform expectations,
and exciting/volatile ones quietly underperform.** It reinforces, from a
different angle, why "safety" deserves to be one of the four pillars rather
than an afterthought.

### 8.4 The modern academic consensus model: Fama & French five-factor (2015)

**Fama, E. F., & French, K. R. (2015).** *A Five-Factor Asset Pricing
Model.* Journal of Financial Economics, 116(1), 1–22. DOI: 10.1016/j.jfineco.2014.10.010

- Peer-reviewed published version: [ScienceDirect/Elsevier record via
  RePEc](https://econpapers.repec.org/RePEc:eee:jfinec:v:116:y:2015:i:1:p:1-22)

Fama and French themselves updated their 1993 three-factor model (market,
size, value) by adding:

- **RMW (Robust Minus Weak)** — a profitability factor: high-operating-profitability
  firms minus low.
- **CMA (Conservative Minus Aggressive)** — an investment factor: firms that
  invest conservatively (don't aggressively grow assets/capex) minus those
  that invest aggressively.

Critically, they find **HML (the classic value factor) becomes statistically
redundant** once RMW and CMA are included — its explanatory power is
absorbed by profitability and investment conservatism. This is the same
story as Novy-Marx (section 4) from the most mainstream possible source:
**"cheap" alone is a weaker signal than "cheap + profitable + capital-disciplined."**
This directly validates this project's choice to never score raw cheapness
in isolation, and suggests the existing "quality" and "value" factors already
implicitly cover what CMA would add (low capex/asset growth ≈ capital
discipline, already partially captured by the payout factor). A future
refinement could add an explicit asset-growth / capex-discipline metric as
its own CMA-style input.

### 8.5 Why Buffett's leverage is so unusually cheap: insurance float economics

Building on section 1's leverage point — Frazzini-Kabiller-Pedersen estimate
Berkshire's **average cost of float at just 1.72%, about 3 percentage points
*below* the T-bill rate**, with roughly 35% of Berkshire's liabilities being
float. When underwriting is profitable (premiums > claims), the cost of
float goes *negative* — Buffett is effectively paid to hold investable cash.
This is structurally unavailable to an individual retail investor or a
typical screener (you can't underwrite insurance from a stock-picking app),
which is precisely why this project's design decision — **model the stock
*selection* factors (safety/quality/value/payout) but drop the leverage
component** — is the right scope boundary: it replicates the replicable part
of Buffett's edge and is honest about the part (float-financed leverage)
that it cannot.

### 8.6 Why don't these anomalies get arbitraged away? Limits to arbitrage

**Shleifer, A., & Vishny, R. W. (1997).** *The Limits of Arbitrage.* Journal
of Finance, 52(1), 35–55. DOI: 10.1111/j.1540-6261.1997.tb03807.x

- Peer-reviewed published version: [Journal of Finance /
  Wiley](https://onlinelibrary.wiley.com/doi/full/10.1111/j.1540-6261.1997.tb03807.x)
- Open-access preprint (author-hosted teaching copy):
  [Stanford](https://web.stanford.edu/~piazzesi/Reading/ShleiferVishny1997.pdf)

A natural objection to all of the above: if "buy safe+quality+cheap" reliably
beats the market, why hasn't the trade been arbitraged away? Shleifer &
Vishny's answer: real-world arbitrageurs manage *other people's money* and
face redemption risk — if a mispricing persists or worsens before it
corrects, clients pull capital at exactly the wrong time, forcing
arbitrageurs to unwind. This means anomalies that (a) take a long time to
pay off and (b) can look bad in the short run **before** they pay off tend to
survive precisely because few institutions can stomach the interim pain.
This is a strong theoretical explanation for why Buffett's edge has persisted
publicly (via the AQR paper) since 2013 without being competed away: **it
requires exactly the kind of patience (permanent capital, no redemption
pressure) that almost no other market participant has.** It's also the
academic case for why *this bot's suggestions need a long holding-period
mindset to work* — the edge is real but slow, not a short-term trading signal.

### 8.7 Size effect: Banz (1981) — considered and deliberately excluded

**Banz, R. W. (1981).** *The Relationship Between Return and Market Value of
Common Stocks.* Journal of Financial Economics, 9(1), 3–18.
DOI: 10.1016/0304-405X(81)90018-0 ·
[ScienceDirect/Elsevier record via RePEc](https://econpapers.repec.org/RePEc:eee:jfinec:v:9:y:1981:i:1:p:3-18)

Small-cap stocks historically outperformed large-caps (1936–1975), even
risk-adjusted, and the effect is strongest in the very smallest names. This
is one of the oldest documented anomalies. **Deliberately not included** in
the Buffett Score: (a) Buffett himself moved toward large/mega-caps as
Berkshire's capital base grew — small-cap investing doesn't scale, and this
project's default universe is explicitly large/mid-cap; (b) the size effect
has been much weaker and less reliable post-1980s in replication studies;
(c) it would cut against the "safety" factor, since small-caps are typically
higher-beta and more fragile. Noted here for completeness, not adopted.

### 8.8 How many stocks should a "Buffett-style" suggestion list hold?

Diversification research gives a wide range — classic studies say 8–16
stocks capture most of the diversification benefit; more recent peer-reviewed
work using modern correlation structures says 20–40 (see the systematic
literature review in the *Journal of Risk and Financial Management*, 14(11),
551, DOI: 10.3390/jrfm14110551). Buffett/Munger's own practice
(section 6, and the "Superinvestors of Graham-and-Doddsville" speech,
Columbia Business School, 1984) is **far more concentrated** than any of
these academic diversification optima — Munger in particular argued that
truly understanding a small number of businesses deeply beats owning many
businesses shallowly. **Implication for this tool:** the dashboard's "Top N"
selector (default 15) sits deliberately between the academic
minimum-diversification range (~20–40) and Buffett's actual concentration —
it's a *screening shortlist for further research*, not a recommendation to
mechanically buy all N names, since true Buffett-style investing would then
concentrate further based on qualitative judgment (moat, management,
circle of competence) this tool cannot assess.

### 8.9 Economic moats: peer-reviewed evidence is mixed, not a slam dunk

**Kanuri, S., & McLeod, R. W. (2016).** *Sustainable Competitive Advantage
and Stock Performance: The Case for Wide Moat Stocks.* Applied Economics,
48(52), 5117–5127. DOI: 10.1080/00036846.2016.1170938

- [Published version (Taylor & Francis)](https://www.tandfonline.com/doi/abs/10.1080/00036846.2016.1170938)

This peer-reviewed study finds "wide moat" portfolios outperformed the S&P
500 and Russell 3000 on multiple risk-adjusted metrics (Sharpe, Sortino,
Treynor) and retained a statistically significant positive alpha even after
controlling for the Fama-French five factors — i.e., moat quality isn't just
a repackaging of the factors already discussed above.

**Liu, Y., & Mantecon, T. (2017).** *Is Sustainable Competitive Advantage an
Advantage for Stock Investors?* Quarterly Review of Economics and Finance,
63, 299–314. DOI: 10.1016/j.qref.2016.04.004

- [Published version (ScienceDirect)](https://ideas.repec.org/a/eee/quaeco/v63y2017icp299-314.html)

A second peer-reviewed study on the same question finds a more tempered
result: wide-moat ("sustainable competitive advantage") firms do **not**
earn higher *raw* returns than other firms — but once you control for size,
book-to-market, and other standard risk factors, moat status is a
statistically positive factor, and moat firms are better at resisting
mean-reversion in profitability (i.e., their high returns on capital persist
longer than non-moat firms' do).

**Conclusion for this project, reconciling the two studies:** moats appear
to matter for the *durability* of quality (consistent with the
mean-reversion-resistance finding above) more than for *cheap, easy excess
returns on a raw basis* — you don't get paid extra for identifying a moat if
you also overpay for it. This reinforces why this tool pairs a quality
score with a separate valuation-discipline score rather than scoring quality
(or moat-like durability) in isolation.

---

## 9. Devil's advocate: reasons this whole approach might not work

Everything above makes the case *for* a Buffett-style factor model. Here is
the strongest honest case *against* relying on it — read this before trusting
any suggestion the bot produces.

### 9.1 Published anomalies decay — possibly including this exact one

**McLean, R. D., & Pontiff, J. (2016).** *Does Academic Research Destroy
Stock Return Predictability?* Journal of Finance, 71(1), 5–32.
DOI: 10.1111/jofi.12365

- Peer-reviewed published version: [Journal of Finance /
  Wiley](https://onlinelibrary.wiley.com/doi/abs/10.1111/jofi.12365)

Testing 97 academically-documented return predictors, they find predictability
decays **~35% after publication** (vs. only ~10% out-of-sample-but-pre-publication,
which isn't even statistically distinguishable from zero). The mechanism:
once a mispricing is public, informed capital trades against it and the edge
shrinks — decay *accelerates* in years 3–5 after publication, not immediately.

**Direct implication:** *Buffett's Alpha* was published in 2013 (NBER) /
2018 (FAJ). BAB (2014) and QMJ (2019) are likewise public, widely known, and
now sit inside commercial products (AQR runs BAB/QMJ-style funds; countless
"quality" and "low-vol" ETFs exist). Per McLean-Pontiff's own finding, we
should *expect* these exact factors to have **weaker forward-looking power
than their original backtest**, not equal power. This bot is built on
anomalies that are, by the literature's own logic, partially self-destructing.

### 9.2 The "factor zoo" problem — maybe it was never that real to begin with

**Cochrane, J. H. (2011).** *Presidential Address: Discount Rates.* Journal
of Finance, 66(4), 1047–1108. DOI: 10.1111/j.1540-6261.2011.01671.x

- Peer-reviewed published version: [Journal of Finance /
  Wiley](https://onlinelibrary.wiley.com/doi/abs/10.1111/j.1540-6261.2011.01671.x)

Cochrane's AFA presidential address coined the term **"factor zoo"** to
describe the explosion of claimed return predictors in the literature, and
reframed the central question of asset pricing from "is the market
efficient?" to "why do expected returns vary, and how many of these
claimed factors are actually distinct?"

**Harvey, C. R., Liu, Y., & Zhu, H. (2016).** *…and the Cross-Section of
Expected Returns.* Review of Financial Studies, 29(1), 5–68.
DOI: 10.1093/rfs/hhv059

- Peer-reviewed published version: [Oxford/RFS via
  RePEc](https://ideas.repec.org/a/oup/rfinst/v29y2016i1p5-68..html)

This paper puts a number on the factor-zoo problem directly. Because
*hundreds* of candidate factors get tested (often on overlapping data)
before a handful are published, the conventional significance bar (t-stat
≈ 1.96) massively overstates how many "discoveries" are real. Applying a
multiple-testing-adjusted hurdle of t-stat > 3.0 to 313 previously claimed
return-predicting factors, the authors find **only 9 of 313 (under 3%)
survive** — leading them to conclude most claimed findings in empirical
asset pricing are likely false positives. QMJ and BAB are among the more
rigorously-vetted, widely-replicated factors in the literature (not obscure
one-off anomalies), which is a mitigating factor — but Harvey-Liu-Zhu's
framework is the reason no published factor, however well-regarded, should
be taken at full face value.

**Implication:** a healthy prior is that the *true* forward edge from any
published factor combination is smaller than the historical backtest number,
possibly by a lot. Nothing in this project's design corrects for this — it's
a limitation to carry, not a bug to fix.

### 9.3 These exact factors already underperformed badly during real crises

**Hasaj, M., & Scherer, B. (2021).** *Covid-19 and Smart Beta: A Case Study
on the Role of Sectors.* Financial Markets and Portfolio Management, 35(3).
DOI: 10.1007/s11408-021-00383-7

- [Published version (Springer)](https://link.springer.com/article/10.1007/s11408-021-00383-7)

This peer-reviewed study finds smart-beta factor products (including
value and low-volatility) suffered sharp cross-sectional underperformance
during the COVID-19 crash, and attributes it mainly to **sector
composition** — defensive/value factors happened to be underweight the
technology sector that drove the recovery — rather than to the long-run
structural factor premium being broken. That is a more forgiving reading
than "the factor is dead," but it reveals a real, practical risk: factor
portfolios can carry large, unintended sector bets that cause severe
short-term pain independent of whether the long-run academic premium is real.

**Foglia, M., Recchioni, M. C., & Polinesi, G. (2021).** *Smart Beta
Allocation and Macroeconomic Variables: The Impact of COVID-19.* Risks,
9(2), 34. DOI: 10.3390/risks9020034 (open access, peer-reviewed)

- [Published version (MDPI)](https://doi.org/10.3390/risks9020034)

A second peer-reviewed study on the same crisis period, examining how
smart-beta/multi-factor portfolio weights interact with macroeconomic
regime shifts — reinforcing that factor strategies are regime-dependent
rather than delivering a steady premium in all macro environments.

**Implication for using this bot:** expect multi-year stretches —
potentially painful ones — where the top-ranked "Buffett Score" names
noticeably lag a plain S&P 500 index fund, especially in momentum-driven,
speculative, or high-growth-led markets. The academic case is about a
multi-decade edge, not a smooth every-year one; Buffett's own record (section
1) includes serious drawdowns too. If you can't tolerate underperforming the
index for 3-5+ years at a stretch, this strategy isn't for you regardless of
its long-run academic merit.

### 9.4 Berkshire's edge includes advantages this bot structurally cannot replicate

Beyond the float-leverage point already conceded in section 8.5, Buffett has
additional structural advantages no public-market screener can give you:

- **Preferential private deal terms** unavailable to any other investor —
  e.g. the 2008 Goldman Sachs preferred stock at a 10% dividend plus warrants,
  the 2011 Bank of America preferred deal at 9% plus deep-discount warrants.
  These deals alone generated billions and were simply not available to
  anyone buying the common stock on an exchange.
- **Permanent, redemption-proof capital** (section 8.6) — no client can pull
  money from Berkshire at the bottom, which is precisely the mechanism
  Shleifer-Vishny say lets an edge survive. A retail investor using this bot
  *does* face behavioral redemption risk (panic-selling during a drawdown),
  so even a theoretically sound strategy can be destroyed by the investor's
  own behavior in a way it can't be for Berkshire.
- **Reputational "white knight" status** — counterparties sometimes bring
  Buffett deals specifically *because* it's Buffett (certainty of close,
  calming signal to markets), a reflexive advantage that compounds over time
  and cannot be bootstrapped by a new screener.

**Implication:** even a perfect replication of the *stock-picking* factors
(quality/safety/value/payout) will structurally underperform the real
Buffett/Berkshire return stream, because that stream also includes
unreplicable deal-flow and financing advantages. The bot's benchmark should
be "a disciplined factor-tilted equity strategy," not "matching Berkshire's
actual historical returns."

### 9.5 Model-specific weaknesses in *this* implementation (not just the theory)

Separate from whether the academic factors work at all, this specific
codebase has its own weaknesses worth naming plainly:

- **Cross-sectional, not sector-neutral, z-scoring** — a capital-intensive
  utility will always look "unsafe" (high leverage) next to an
  asset-light software company, even if it's safe *for a utility*. Current
  scores can systematically penalize entire sectors rather than finding the
  best names within each.
- **Free, unaudited data** (`yfinance`/Yahoo) — fields are sometimes stale,
  wrong, or missing with no SLA; a quantitative score computed on bad inputs
  is confidently wrong, not usefully uncertain.
- **Point-in-time snapshot, no backtest** — the tool has not been tested on
  history yet (see README "Limitations"), so there is currently **zero
  empirical evidence this specific implementation would have worked**, only
  that the underlying academic factors have historically worked when
  constructed carefully by the original researchers with point-in-time,
  survivorship-bias-free institutional data — a materially higher bar than a
  free API snapshot.
- **No qualitative overlay** — moat durability, management integrity,
  accounting red flags, and circle-of-competence judgment are exactly the
  things Buffett himself says matter most, and none of them are in this
  model. The bot can tell you a stock *scores* like a Buffett stock; it
  cannot tell you whether it actually *is* one.

### 9.6 The honest bottom line

The case *for* this approach is real, peer-reviewed, and replicated across
decades and 24+ countries — it is not pseudoscience. But every piece of
evidence "for" has a credible, published "against": the factors are known
and may be arbitraged down (9.1), could be partly statistical artifacts
(9.2), have already underperformed for years at a time in the real world
(9.3), omit advantages that are core to the actual Buffett track record
(9.4), and this specific implementation adds its own data and design
limitations on top (9.5). **Treat this bot as a disciplined starting
shortlist for further research, run with multi-year patience and realistic
expectations of long underperforming stretches — not as a guarantee, a
trading signal, or a substitute for your own judgment.**

---

## References (for further reading)

All entries below are peer-reviewed journal articles unless explicitly
marked otherwise. Each gives the DOI and/or official publisher link, plus
an open-access preprint link where one exists (NBER/SSRN/author-hosted
copies of the *same* peer-reviewed paper — standard practice in economics,
not a substitute source).

- Frazzini, Kabiller & Pedersen (2018), *Buffett's Alpha*, Financial
  Analysts Journal, 74(4), 35–55. DOI: 10.2469/faj.v74.n4.3 —
  https://www.tandfonline.com/doi/full/10.2469/faj.v74.n4.3
- Frazzini & Pedersen (2014), *Betting Against Beta*, Journal of Financial
  Economics, 111(1), 1–25. DOI: 10.1016/j.jfineco.2013.10.005
- Asness, Frazzini & Pedersen (2019), *Quality Minus Junk*, Review of
  Accounting Studies, 24(1), 34–112. DOI: 10.1007/s11142-018-9470-2 —
  https://link.springer.com/article/10.1007/s11142-018-9470-2
- Novy-Marx (2013), *The Other Side of Value: The Gross Profitability
  Premium*, Journal of Financial Economics, 108(1), 1–28.
  DOI: 10.1016/j.jfineco.2013.01.003
- Fama & French (1992), *The Cross-Section of Expected Stock Returns*,
  Journal of Finance, 47(2), 427–465. DOI: 10.1111/j.1540-6261.1992.tb04398.x
- Fama & French (1993), *Common Risk Factors in the Returns on Stocks and
  Bonds*, Journal of Financial Economics, 33(1), 3–56.
  DOI: 10.1016/0304-405X(93)90023-5
- Fama & French (2015), *A Five-Factor Asset Pricing Model*, Journal of
  Financial Economics, 116(1), 1–22. DOI: 10.1016/j.jfineco.2014.10.010
- Jegadeesh & Titman (1993), *Returns to Buying Winners and Selling Losers:
  Implications for Stock Market Efficiency*, Journal of Finance, 48(1),
  65–91. DOI: 10.1111/j.1540-6261.1993.tb04702.x
- Ang, Hodrick, Xing & Zhang (2006), *The Cross-Section of Volatility and
  Expected Returns*, Journal of Finance, 61(1), 259–299.
  DOI: 10.1111/j.1540-6261.2006.00836.x
- Shleifer & Vishny (1997), *The Limits of Arbitrage*, Journal of Finance,
  52(1), 35–55. DOI: 10.1111/j.1540-6261.1997.tb03807.x
- Banz (1981), *The Relationship Between Return and Market Value of Common
  Stocks*, Journal of Financial Economics, 9(1), 3–18.
  DOI: 10.1016/0304-405X(81)90018-0
- McLean & Pontiff (2016), *Does Academic Research Destroy Stock Return
  Predictability?*, Journal of Finance, 71(1), 5–32. DOI: 10.1111/jofi.12365
- Cochrane (2011), *Presidential Address: Discount Rates*, Journal of
  Finance, 66(4), 1047–1108. DOI: 10.1111/j.1540-6261.2011.01671.x
- Harvey, Liu & Zhu (2016), *…and the Cross-Section of Expected Returns*,
  Review of Financial Studies, 29(1), 5–68. DOI: 10.1093/rfs/hhv059
- Kanuri & McLeod (2016), *Sustainable Competitive Advantage and Stock
  Performance: The Case for Wide Moat Stocks*, Applied Economics, 48(52),
  5117–5127. DOI: 10.1080/00036846.2016.1170938
- Liu & Mantecon (2017), *Is Sustainable Competitive Advantage an Advantage
  for Stock Investors?*, Quarterly Review of Economics and Finance, 63,
  299–314. DOI: 10.1016/j.qref.2016.04.004
- Hasaj & Scherer (2021), *Covid-19 and Smart Beta: A Case Study on the Role
  of Sectors*, Financial Markets and Portfolio Management, 35(3).
  DOI: 10.1007/s11408-021-00383-7
- Foglia, Recchioni & Polinesi (2021), *Smart Beta Allocation and
  Macroeconomic Variables: The Impact of COVID-19*, Risks, 9(2), 34
  (open access). DOI: 10.3390/risks9020034
- Diversification literature review: *How Many Stocks Are Sufficient for
  Equity Portfolio Diversification? A Review of the Literature*, Journal of
  Risk and Financial Management, 14(11), 551 (open access).
  DOI: 10.3390/jrfm14110551

**Non-peer-reviewed, included only as explicitly-flagged exceptions:**

- Martin & Puthenpurackal (2008), *Imitation is the Sincerest Form of
  Flattery: Warren Buffett and Berkshire Hathaway* — SSRN working paper,
  apparently never formally published in a refereed journal despite being
  widely cited (including by the peer-reviewed *Buffett's Alpha* paper). See
  the explicit caveat in section 8.1.
- Graham, B., *The Intelligent Investor* — a book, not a journal article;
  the qualitative foundation (margin of safety, circle of competence) behind
  the quantitative literature above, not itself an empirical research
  source.
