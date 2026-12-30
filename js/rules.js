'use strict';
/* What is good and what is bad. This list is the only place that decides it; colours everywhere follow from it.
   Key: "series id@show". The first match counts. Without a match: rise green, fall red (no good or bad direction), for example shares and currencies.
   A published rate has the same key as a calculated one: gb.cpi_yoy.core is judged as gb.cpi.core@yoy, and gb.gdp_qoq as gb.gdp@chg.
   target + far: good near the target, bad at that distance. centre + far: good above (dir -1: below).
   rank: a high (-1: low) place in the own history is good. up -1: a rise is bad. */
economix.controller.rules([
  /* prices */
  [/^(tr|ar|eg|ng|in|br|za|mx|ru|ua|co|cl|pe|id|ph|sa|ke|gh|pk|kz|vn)\.(weo\.inflation|cpi.*@(yoy|saar|3m))/, { target: 3.5, far: 4 }],
  [/\.(cpi|pce)(_core)?\b.*@(yoy|saar|3m)$|\.weo\.inflation|^exp\..*(infl|umich|cpi|sce|spf)|\.bei\.|\.real\.y\d+@minus|^us\.y\d+@minus/, { target: 2, far: 2 }],
  [/\.(ppi|import_prices).*@(yoy|saar|3m)/, { target: 2, far: 6 }],
  [/\.(wages|ulc|eci|labour_cost).*@yoy|wage_tracker/, { target: 3, far: 3 }],
  [/\.hpi.*@yoy/, { target: 3, far: 6 }],
  [/\.(m1|m2|m3).*@yoy/, { target: 5, far: 5 }],
  [/cpi_contrib/, { up: -1 }],
  [/selling_prices|\.costs/, { rank: -1 }],
  /* regions of Europe */
  [/^\w{4,5}\.gdp_pc/, { centre: 85, far: 45 }],
  [/^\w{4,5}\.gdp_eur@chg/, { centre: 3, far: 6 }],
  [/^\w{4,5}\.employment@chg/, { centre: 0, far: 4 }],
  /* activity */
  [/^risk\..*growth_at_risk|\.weo\.gdp_growth|^now\..*gdp/, { centre: 1, far: 2.5 }],
  [/\.gdp\.\w+@(yoy|saar)/, { centre: 0, far: 8 }],
  [/\.gdp@(yoy|saar)/, { centre: 1, far: 2.5 }],
  [/\.gdp@chg/, { centre: 0.1, far: 0.7 }],
  [/\.(ip|retail|construction|exports|imports|orders|car_registrations|semi_sales|sales).*@yoy/, { centre: 0, far: 8 }],
  [/^us\.employment@diff/, { centre: 50, far: 150 }],
  [/^us\.employment\.\w+@diff/, { centre: 0, far: 60 }],
  [/\.unemp/, { centre: 7, far: 4, dir: -1 }],
  [/\.(esi|cli)\b/, { centre: 100, far: 8 }],
  [/\.pmi/, { centre: 50, far: 5 }],
  [/\.job_postings/, { centre: 100, far: 25 }],
  [/\.(cci|bci|vacancy_rate|quit_rate|hire_rate|permits|housing_starts|home_sales)/, { rank: 1 }],
  [/claims|layoff/, { up: -1 }],
  /* public finance, external balance and credit rating */
  [/\.gov_debt|\.weo\.debt/, { centre: 75, far: 45, dir: -1 }],
  [/\.gov_balance|\.weo\.balance/, { centre: -3, far: 4 }],
  [/current_account|trade_balance/, { centre: 0, far: 5 }],
  [/\.outlays|\.gov_interest/, { up: -1 }],
  [/\.rating\./, { centre: 14, far: 7 }],
  /* credit: growth near its usual pace is good; tighter banks, late payments and high debt are not */
  [/\.(loans|credit|banks)\w*(\.\w+)?@yoy/, { target: 4, far: 6 }],
  [/firms_demand|house_demand/, { centre: 0, far: 30 }],
  [/\.sloos\.|\.bls\./, { centre: 0, far: 30, dir: -1 }],
  [/arrears|delinquency|\.credit_(firms|hh)|\.dsr/, { rank: -1 }],
  /* rates: dearer money and wider spreads are pressure */
  [/@spread:|spread|\.ebp|\.oas|\.cds/, { up: -1 }],
  [/\.policy|\.y\d|\.m\d|\.aaa\.|\.real|\.fwd\.|\.cp\.|term_premium|estr|sofr|effr|iorb|euribor|\.loan_rate|mortgage/, { up: -1 }],
  /* risk */
  [/news_sentiment|\.erp/, { rank: 1 }],
  [/^risk\.|\.cape\b|conflict_deaths/, { rank: -1 }],
  [/mineral_share/, { centre: 40, far: 40, dir: -1 }],
  [/^ship\.rate\.(b[dcps]i|vcfi)/, { up: -1 }],
  [/^ship\./, { rank: 1 }],
  /* energy, raw materials and food are costs; stocks and output help against them. Precious metals have no good or bad direction. */
  [/^en\..*(stocks|storage|spr|supply|output)/, { up: 1 }],
  [/^cmd\.(gold|silver|platinum|palladium)/, { up: 0 }],
  [/^(en|cmd)\./, { up: -1 }],
]);
