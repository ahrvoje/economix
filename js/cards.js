'use strict';
/* The registry: the only list of cards. Layout, contexts and tests derive from it.
   id: permanent. group: neighbours on the wall. size: weight of the area. form: see js/forms.js. title, short: long name and shorter names separated by |.
   The first four lines are red, blue, yellow and magenta. A complete group can have more lines.
   Each line is ['Long name|Short', series, substitute, ...]. The first series that exists is shown.
   The text of a series is explained in js/controller.js. */
/* The legend and the frames use the same domain IDs. */
economix.domains = {
  inflation: ['Inflation & policy', 'CPI'],
  commodities: ['Commodities & energy', 'Cmd'],
  equity: ['Equities', 'Eq'],
  rates: ['Rates & credit', 'Rates'],
  fx: ['FX & reserves', 'FX'],
  activity: ['Activity & budgets', 'GDP'],
  risk: ['Risk & trade', 'Risk'],
  calendar: ['Calendar & news', 'Cal'],
  maps: ['Maps', 'Map']
};
economix.cards = (() => {
  const NAME = { us: 'US', ca: 'Canada', mx: 'Mexico', ea: 'Euro area', eu: 'EU', de: 'Germany', fr: 'France', it: 'Italy', es: 'Spain', nl: 'Netherlands', be: 'Belgium', at: 'Austria', ie: 'Ireland', pt: 'Portugal', gr: 'Greece', fi: 'Finland',
    hr: 'Croatia', si: 'Slovenia', sk: 'Slovakia', hu: 'Hungary', pl: 'Poland', cz: 'Czechia', ro: 'Romania', bg: 'Bulgaria', ee: 'Estonia', lv: 'Latvia', lt: 'Lithuania', lu: 'Luxembourg', cy: 'Cyprus', mt: 'Malta', dk: 'Denmark', se: 'Sweden',
    gb: 'UK', ch: 'Switzerland', no: 'Norway', is: 'Iceland', rs: 'Serbia', ba: 'Bosnia & H.', me: 'Montenegro', mk: 'N. Macedonia', xk: 'Kosovo', al: 'Albania', tr: 'Turkey', ru: 'Russia', ua: 'Ukraine',
    jp: 'Japan', cn: 'China', in: 'India', kr: 'South Korea', tw: 'Taiwan', hk: 'Hong Kong', sg: 'Singapore', id: 'Indonesia', my: 'Malaysia', th: 'Thailand', ph: 'Philippines', vn: 'Vietnam', pk: 'Pakistan', kz: 'Kazakhstan',
    sa: 'Saudi Arabia', ae: 'UAE', qa: 'Qatar', kw: 'Kuwait', il: 'Israel', ir: 'Iran', iq: 'Iraq', eg: 'Egypt', za: 'South Africa', ng: 'Nigeria', ke: 'Kenya', ma: 'Morocco', dz: 'Algeria', et: 'Ethiopia', gh: 'Ghana',
    br: 'Brazil', ar: 'Argentina', cl: 'Chile', co: 'Colombia', pe: 'Peru', au: 'Australia', nz: 'New Zealand', world: 'World' };
  const list = [];
  let group = '', more = {};
  const start = (name, extra = {}) => { group = name; more = extra; };
  const add = (form, id, size, title, short, rest) => { list.push({ id, group, domain: group, size, form, title, short, ...more, ...rest }); };
  const line = (id, size, title, short, lines, rest) => add('line', id, size, title, short, { lines, ...rest });
  const range = (id, size, title, short, lines) => add('range', id, size, title, short, { lines });
  const quotes = (id, size, title, short, lines) => add('quotes', id, size, title, short, { lines });
  const table = (id, size, title, short, rows, ...cols) => add('table', id, size, title, short, { rows, cols });
  const curve = (id, size, title, short, ...curves) => add('curve', id, size, title, short, { curves });
  const futures = (id, title, short, prefix, count, spec) => add('curve', id, 6, title, short, {
    contract: prefix, curves: [{ label: short, points: Array.from({ length: count }, (_, i) => [i + 1, spec + (i + 1)]) }]
  });
  const map = (id, size, title, short, shape, view, ...of) => add('map', id, size, title, short, { map: shape, view, of });
  const code = k => k === 'gb' ? 'UK' : k.toUpperCase(), both = k => `${NAME[k] ?? code(k)}|${code(k)}`;
  const lands = codes => codes.split(' ').map(k => [both(k), k]);
  /* Apply the same selection and order to all indicators of a country group. */
  const byCountry = (codes, ...specs) => codes.split(' ').map(k => [both(k), ...specs.map(s => typeof s === 'function' ? s(k) : s.replaceAll('{}', k))]);
  /* Columns of a performance table: price change in %, or basis points for interest rates */
  const PERF = [['Last', '{}'], ['1D', '{}@move~1d'], ['WTD', '{}@move~1w'], ['MTD', '{}@move~1m'], ['QTD', '{}@move~1q'], ['YTD', '{}@move~1y'], ['1Y', '{}@move1y~1d', '{}@move1y~1w', '{}@move1y~1m']];
  const EU_ALL = 'ea de fr it es nl be at ie pt gr fi hr si sk hu pl cz ro bg ee lv lt lu cy mt dk se';
  const MAIN = 'us ea gb jp', EURO = 'de fr it es', ASIA = 'cn in kr th id';
  const NEIGHBOURS = 'hr si hu it rs ba me', EX_YU = 'hr si rs ba me mk', CEE = 'pl cz hu sk ro', RING = 'it at hu ro bg gr al';
  const REGION = [...new Set([NEIGHBOURS, EX_YU, 'xk', RING, CEE].join(' ').split(' '))].join(' ');
  const without = (codes, ...missing) => codes.split(' ').filter(k => !missing.includes(k)).join(' ');
  const LOCAL_YIELDS = without(NEIGHBOURS, 'rs', 'ba', 'me');
  const WAGES = ['{}.wages@yoy', '{}.wages.gross@yoy', '{}.wages_yoy'];
  const CPI = economix.controller.inflation('{}.cpi'), CORE = ['{}.cpi.core_nsa@yoy', '{}.cpi.core@yoy', '{}.cpi_yoy.core'];
  const GDP = ['{}.gdp@yoy', '{}.gdp_yoy'];

  /* ---------- trios: inflation, yield and policy rate of the same economies, side by side ---------- */
  start('trio', { domain: 'inflation', across: 3, natural: '1m', years: 4 });
  for (const [k, name, codes, size] of [['main', 'main economies', MAIN, 12], ['euro', 'euro area', EURO, 10], ['hr', 'Croatia and neighbours', NEIGHBOURS, 9], ['cee', 'Visegrád Four and Romania', CEE, 8],
    ['north', 'other Europe', 'ch se no dk', 7], ['asia', 'Asia', ASIA, 8], ['pacific', 'Americas and Oceania', 'ca mx au nz', 7], ['south', 'South America and Africa', 'br cl co za', 7]]) {
    line('cpi_' + k, size, `Inflation, y/y: ${name}`, 'Inflation', byCountry(codes, ...CPI));
    const issuers = k === 'hr' ? LOCAL_YIELDS : k === 'asia' ? without(codes, 'id') : codes;
    line('y10_' + k, size, `10-year yield: ${k === 'hr' ? 'Croatia, Slovenia, Hungary and Italy' : name}`, '10y yield', byCountry(issuers, '{}.y10'));
    if (k === 'euro') line('policy_' + k, size, `ECB rate less inflation: ${name}`, 'Real ECB rate', byCountry(codes, 'ea.policy@real:{}.cpi'));
    else if (k === 'hr') line('policy_hr', size, 'Policy rate less inflation, Croatia, Slovenia, Hungary, Italy and Serbia', 'Real rates',
      byCountry(without(codes, 'ba', 'me'), g => `${['hu', 'rs'].includes(g) ? g : 'ea'}.policy@real:${g}.cpi`));
    else line('policy_' + k, size, `Policy rate: ${name}`, 'Policy rate', byCountry(codes, g => (g === 'sk' ? 'ea' : g) + '.policy'));
  }

  /* ---------- commodities: food, raw materials and energy, for the US, the EU and Asia ---------- */
  start('commodities', { across: 3, natural: '1m', years: 2 });
  line('us_food', 9, 'US food prices', 'US food', [['Wheat', 'cmd.wheat'], ['Maize', 'cmd.maize'], ['Soybeans|Soy', 'cmd.soybeans'], ['Beef', 'cmd.us_beef']], { rebase: true });
  line('us_raw', 9, 'US raw material prices', 'US raw', [['Copper', 'cmd.copper_ny'], ['Steel', 'cmd.us_steel'], ['Lumber', 'cmd.us_lumber'], ['Cotton', 'cmd.cotton']], { rebase: true });
  line('us_energy', 9, 'US energy prices', 'US energy', [['Oil WTI|WTI', 'en.wti'], ['Gas Henry Hub|Gas', 'en.henryhub'], ['Electricity|Power', 'en.power.us', 'en.power_price.us'], ['Gasoline|Petrol', 'en.gasoline_ny']], { rebase: true });
  line('eu_food', 9, 'EU food prices', 'EU food', [['Wheat', 'cmd.eu.wheat_fr'], ['Maize', 'cmd.eu.maize_fr'], ['Butter', 'cmd.eu.butter'], ['Pork', 'cmd.eu.pork']], { rebase: true });
  const metals = [['Copper', 'cmd.copper'], ['Aluminium|Alu', 'cmd.aluminium'], ['Nickel', 'cmd.nickel'], ['Zinc', 'cmd.zinc'], ['Lead', 'cmd.lead'], ['Tin', 'cmd.tin']];
  line('eu_raw', 9, 'London industrial metals, US cents/lb, month-end', 'LME prices', metals, { rebase: true });
  line('eu_energy', 9, 'EU energy prices', 'EU energy', [['Oil Brent|Brent', 'en.brent'], ['Gas TTF|TTF', 'en.eu_lng@minus:en.eu_lng_minus_ttf'], ['Electricity DE|Power', 'en.power.de'], ['CO2 permit|CO2', 'en.eua']], { rebase: true });
  line('asia_food', 9, 'Asian food prices', 'Asia food', [['Rice', 'cmd.rice'], ['Soybeans CN|Soy', 'cmd.cn.soybeans', 'cmd.soybean_oil'], ['Palm oil|Palm', 'cmd.palm_oil'], ['Hogs CN|Hogs', 'cmd.cn.hog']], { rebase: true });
  line('asia_raw', 9, 'Asian raw material prices', 'Asia raw', [['Iron ore|Iron', 'cmd.iron_ore'], ['Steel CN|Steel', 'cmd.cn.rebar'], ['Rubber', 'cmd.rubber'], ['Lithium', 'cmd.lithium']], { rebase: true });
  line('asia_energy', 9, 'Asian energy prices', 'Asia energy', [['Oil Dubai|Dubai', 'en.dubai.avg'], ['LNG Japan|LNG', 'en.lng_japan.avg'], ['Electricity JP|Power', 'en.jp_power'], ['Coal AU|Coal', 'en.coal_au']], { rebase: true });
  line('oil', 8, 'Oil, USD per barrel', 'Oil', [['WTI, US|WTI', 'en.wti'], ['Brent, Europe|Brent', 'en.brent'], ['Dubai, Asia|Dubai', 'en.dubai.avg']]);
  line('gas', 8, 'Gas, USD per mn Btu', 'Gas', [['Henry Hub, US|US', 'en.henryhub'], ['Europe|EU', 'en.gas_eu.avg'], ['LNG Japan|JP', 'en.lng_japan.avg'], ['LNG Asia, spot|Asia', 'en.lng_asia.avg']]);
  line('power', 8, 'Day-ahead electricity, large euro economies, EUR per MWh', 'Electricity', byCountry(EURO, 'en.power.{}'));

  const supply = (block, options) => start('supply', { domain: 'commodities', block, natural: '1m', years: 2, ...options });
  supply('energy_futures', { across: 2 });
  futures('wti_futures', 'WTI crude oil futures, 5-day mean settlement, USD/bbl', 'WTI futures|WTI fut', 'M+', 12, 'en.wti.futures.m');
  futures('gas_futures', 'Henry Hub gas futures, 5-day mean settlement, USD/MMBtu', 'Gas futures|Gas fut', 'M+', 12, 'en.henryhub.futures.m');
  for (const [prefix, period, count] of [['w', 'weekly', 4], ['m', 'monthly', 6], ['q', 'quarterly', 6], ['y', 'annual', 6]]) {
    const rank = prefix.toUpperCase();
    futures('power_futures_' + prefix, 'German baseload electricity futures, ' + period + ', EUR/MWh', 'Power futures ' + rank + '|Elec fut ' + rank + '|Pwr ' + rank, rank + '#', count, 'en.power.de.futures.' + prefix);
  }

  supply('metals');
  line('lme_gbp', 5, 'London industrial metals, converted GBP per tonne', 'LME GBP/t|LME £|LME', metals.map(([name, id]) => [name, id + '@gbptonne:fx.gbpusd']), { rebase: true });
  line('cn_metals', 5, 'Chinese industrial metals, CNY per tonne', 'Metals CNY/t|CN metals|CN ¥', [['Copper', 'cmd.cn.copper'], ['Aluminium|Alu', 'cmd.cn.aluminium'], ['Rebar', 'cmd.cn.rebar'], ['Hot-rolled sheet|Sheet', 'cmd.cn.steel_sheet']], { rebase: true });
  line('power_ring', 5, 'Day-ahead electricity, Croatia and neighbours except Bosnia, EUR/MWh', 'Power HR', byCountry(without(NEIGHBOURS, 'ba'), 'en.power.{}'), { block: 'power' });
  line('power_cee', 4, 'Day-ahead electricity, Visegrád Four and Romania, EUR/MWh', 'Power CEE|CEE', byCountry(CEE, 'en.power.{}'), { block: 'power' });
  line('copper_venues', 4, 'Industrial metals, New York and London copper, US cents per lb', 'Copper US/UK|Cu NY/LME|Cu', [['New York|NY', 'cmd.copper_ny'], ['London|LME', 'cmd.copper']]);
  line('precious', 6, 'Precious metal prices', 'Precious', [['Gold', 'cmd.gold'], ['Silver', 'cmd.silver'], ['Platinum|Plat', 'cmd.platinum'], ['Palladium|Pall', 'cmd.palladium']], { rebase: true });

  supply('food');
  line('fao', 4, 'FAO world food prices, 2014–16 = 100', 'FAO food', [['Cereals', 'cmd.fao.cereals'], ['Oils', 'cmd.fao.oils'], ['Meat', 'cmd.fao.meat'], ['Dairy', 'cmd.fao.dairy']]);
  line('crops', 4, 'Agricultural prices, grain and oilseeds, USD per tonne', 'Grain and soy|Grain', [['Wheat', 'cmd.wheat.avg'], ['Maize', 'cmd.maize.avg'], ['Soybeans|Soy', 'cmd.soybeans.avg'], ['Soybean meal|Meal', 'cmd.soybean_meal']]);
  line('feed', 5, 'Animal feed prices, Europe, EUR per tonne', 'Animal feed|Feed', [['Wheat DE', 'cmd.eu.feed_wheat_de'], ['Barley IT', 'cmd.eu.feed_barley_it'], ['Maize HR', 'cmd.eu.maize_hr'], ['Oats AT', 'cmd.eu.feed_oats_at'], ['Maize HU', 'cmd.eu.maize_hu']]);
  line('livestock', 4, 'Pork, eggs and chicken, EUR per 100 kg', 'Livestock', [['Pork HR', 'cmd.eu.pork_hr'], ['Pork EU', 'cmd.eu.pork'], ['Eggs HR', 'cmd.eu.eggs_hr'], ['Eggs EU', 'cmd.eu.eggs'], ['Chicken EU', 'cmd.eu.chicken']]);
  line('milk', 5, 'Raw milk prices paid to farmers, EUR per 100 kg', 'Raw milk|Milk', byCountry('hr si hu it at de eu', k => k === 'eu' ? 'cmd.eu.milk' : 'cmd.eu.milk_' + k));
  line('dairy', 4, 'EU dairy products, EUR per 100 kg', 'EU dairy|Dairy', [['Butter', 'cmd.eu.butter'], ['Gouda', 'cmd.eu.gouda'], ['Skimmed powder|Powder', 'cmd.eu.milk_powder'], ['Raw milk|Milk', 'cmd.eu.milk']], { rebase: true });
  line('softs', 3, 'Tropical crop prices', 'Crop prices', [['Coffee', 'cmd.coffee_arabica'], ['Cocoa', 'cmd.cocoa'], ['Sugar', 'cmd.sugar'], ['Cotton', 'cmd.cotton']], { rebase: true });
  line('fertilisers', 2.5, 'Fertilisers, USD per tonne', 'Fertiliser', [['Urea', 'cmd.urea'], ['DAP', 'cmd.dap'], ['Potash', 'cmd.potash'], ['Phosphate|Phos', 'cmd.phosphate']], { rebase: true });

  supply('fuel');
  line('oil_stocks', 4, 'US oil inventories, thousand barrels', 'US oil stocks', [['Crude', 'en.us_crude_stocks'], ['Reserve|SPR', 'en.us_spr'], ['Gasoline|Petrol', 'en.us_gasoline_stocks'], ['Distillate|Diesel', 'en.us_distillate_stocks']], { rebase: true });
  line('gas_stocks', 4, 'Gas storage in Europe, % full', 'Gas storage', [['EU', 'en.gas_storage.eu'], ['Germany|DE', 'en.gas_storage.de'], ['Italy|IT', 'en.gas_storage.it'], ['Austria|AT', 'en.gas_storage.at']]);
  line('gas_from', 3, 'EU gas imports by origin, million m³', 'EU gas imports', [['Norway|NO', 'en.eu_gas_from.no'], ['Russia|RU', 'en.eu_gas_from.ru'], ['Algeria|DZ', 'en.eu_gas_from.dz'], ['LNG', 'en.eu_lng_imports']]);
  line('oil_balance', 3, 'World oil, mn barrels per day', 'Oil balance', [['Supply', 'en.oil_supply'], ['Demand', 'en.oil_demand']]);
  line('oil_output', 3, 'Oil supply, million barrels per day', 'Oil output', [['US', 'en.oil_output.us'], ['Saudi Arabia|SA', 'en.oil_output.sa'], ['Russia|RU', 'en.oil_output.ru'], ['Iraq|IQ', 'en.oil_output.iq']]);
  line('pump', 3, 'Petrol prices with tax, EUR per 1,000 litres', 'Petrol 95', byCountry('hr si hu it de', 'en.petrol.{}'));

  supply('prices');
  table('cmd_perf', 42, 'Commodity prices and % changes', 'Price Δ %', [
    ['Brent', 'en.brent'], ['WTI', 'en.wti'], ['Henry Hub', 'en.henryhub'], ['LNG Europe', 'en.eu_lng'], ['Electricity DE', 'en.power.de'], ['CO2', 'en.eua'], ['Gasoline', 'en.gasoline_ny'], ['Diesel', 'en.diesel_ny'],
    ['Gold', 'cmd.gold'], ['Silver', 'cmd.silver'], ['Platinum', 'cmd.platinum'], ...metals,
    ['Copper NY|Cu NY', 'cmd.copper_ny'], ['Copper CN|Cu CN', 'cmd.cn.copper'], ['Aluminium CN|Alu CN', 'cmd.cn.aluminium'],
    ['Wheat US', 'cmd.wheat'], ['Maize US', 'cmd.maize'], ['Rice Thailand|Rice', 'cmd.rice'], ['Soybeans US|Soy', 'cmd.soybeans'],
    ['Feed wheat DE|Feed DE', 'cmd.eu.feed_wheat_de'], ['Feed maize HR|Maize HR', 'cmd.eu.maize_hr'], ['Pork US', 'cmd.us_pork'], ['Beef US', 'cmd.us_beef'],
    ['Raw milk HR|Milk HR', 'cmd.eu.milk_hr'], ['Raw milk EU|Milk EU', 'cmd.eu.milk']
  ], ...PERF, ['2Y', '{}@move2y~1m']);

  start('supply', { domain: 'commodities', block: 'power', natural: '1y' });
  line('industry_power', 5, 'Industrial electricity, band ID, EUR/kWh excl. VAT, latest half', 'Ind. power|Ind. el.|Elec', byCountry(NEIGHBOURS, 'en.industry.power.{}'));
  line('industry_gas', 5, 'Industrial gas, band I3, EUR/kWh excl. VAT, latest half', 'Ind. gas|Gas I3', byCountry(without(NEIGHBOURS, 'me'), 'en.industry.gas.{}'));
  table('industry_prices', 9, 'Industrial energy, EUR/kWh excl. VAT, latest half of each year', 'Industry energy|Ind. energy|Ind. E', lands(NEIGHBOURS + ' mk ' + without(CEE, 'hu') + ' de fr at eu'),
    ['Electricity ID|Power', 'en.industry.power.{}'], ['Gas I3|Gas', 'en.industry.gas.{}']);

  /* ---------- currencies ---------- */
  start('fx');
  const fx = pairs => pairs.split(' ').map(p => [`${p.slice(0, 3)}/${p.slice(3)}|${p.slice(p.startsWith('eur') && p !== 'eurusd' || p.startsWith('usd') ? 3 : 0, p.startsWith('eur') && p !== 'eurusd' || p.startsWith('usd') ? 6 : 3)}`.toUpperCase(), 'fx.' + p]);
  line('fx_eur', 7, 'Exchange rates per euro', 'EUR rates', [['USD', 'fx.eurusd'], ['GBP', 'fx.eurgbp'], ['CHF', 'fx.eurchf'], ['JPY', 'fx.eurjpy']], { rebase: true });
  line('fx_usd', 6, 'Exchange rates in USD per currency unit', 'USD quotes', fx('eurusd gbpusd audusd nzdusd'), { rebase: true });
  line('fx_asia', 5, 'Asian exchange rates per US dollar', 'Asia FX', fx('usdcny usdinr usdkrw usdthb usdidr usdjpy'), { rebase: true });
  line('fx_america', 4, 'American exchange rates per US dollar', 'Americas FX', fx('usdcad usdmxn usdbrl usdclp'), { rebase: true });
  line('fx_cee', 5, 'Visegrád Four and Romania, non-euro currencies per EUR', 'CEE FX', fx('eurpln eurczk eurhuf eurron'), { rebase: true });
  line('fx_north', 3.5, 'Exchange rates per euro, northern and eastern Europe', 'EUR crosses', fx('eursek eurnok eurrsd euruah'), { rebase: true });
  line('fx_pressed', 3.5, 'TRY, ARS, EGP and NGN per US dollar', 'USD crosses', fx('usdtry usdars usdegp usdngn'), { rebase: true });
  line('neer', 4, 'Trade-weighted currencies, 2020 = 100', 'NEER', byCountry('us ea jp cn', '{}.neer'));
  line('reer', 4, 'Real trade-weighted currencies', 'REER', byCountry('us ea jp cn', '{}.reer'));
  line('crypto', 3, 'Crypto prices in USD', 'Crypto USD', [['Bitcoin|BTC', 'fx.btcusd'], ['Ether|ETH', 'fx.ethusd'], ['Solana|SOL', 'fx.solusd'], ['XRP', 'fx.xrpusd']], { rebase: true });
  line('reserves', 3, 'Foreign exchange reserves', 'FX reserves', byCountry('cn jp ch in', '{}.fx_reserves'), { rebase: true });
  line('gold_banks', 3, 'Central bank gold reserves', 'Gold reserves', byCountry('cn in pl tr', '{}.gold_reserves'), { rebase: true });
  line('reserve_share', 3, 'World FX reserves by currency, %', 'FX shares', [['USD', 'world.reserve_share.usd'], ['EUR', 'world.reserve_share.eur'], ['JPY', 'world.reserve_share.jpy'], ['CNY', 'world.reserve_share.cny']]);
  table('fx_perf', 30, 'Exchange rates and % changes', 'FX Δ %', 'eurusd usdjpy gbpusd usdchf usdcad audusd nzdusd eurgbp eurchf eurjpy eursek eurnok eurpln eurhuf eurczk eurron usdcny usdinr usdkrw usdbrl usdmxn usdzar usdtry'.split(' ').map(p => [`${p.slice(0, 3)}/${p.slice(3)}`.toUpperCase(), 'fx.' + p]), ...PERF);

  /* ---------- inflation and its drivers ---------- */
  start('inflation');
  table('infl_world', 26, 'Inflation in the world, y/y', 'World CPI', lands('us ea gb jp cn in ca au nz ch se no pl cz hu tr br mx cl co kr id th ph za sa eg ng ru ar'), ['Headline|CPI', ...CPI, '{}.weo.inflation'], ['Core', ...CORE], ['Producer|PPI', '{}.ppi@yoy', '{}.ppi_yoy'], ['Policy rate|Rate', '{}.policy'], ['Real rate|Real', '{}.policy@real:{}.cpi']);
  table('infl_eu', 22, 'Inflation in Europe, y/y', 'EU CPI', lands(EU_ALL), ['Headline|All', '{}.cpi@yoy'], ['Core', '{}.cpi.core@yoy'], ['Services|Serv', '{}.cpi.services@yoy'], ['Food', '{}.cpi.food@yoy'], ['Energy|En', '{}.cpi.energy@yoy']);
  line('core', 6, 'Core consumer inflation, y/y', 'Core CPI', byCountry(MAIN, ...CORE));
  line('services', 5, 'Consumer services inflation, y/y', 'Services CPI', byCountry(MAIN, '{}.cpi.services@yoy', '{}.cpi_yoy.services'));
  line('food', 4, 'Consumer food inflation, y/y', 'Food CPI', byCountry(MAIN, '{}.cpi.food@yoy', '{}.cpi_yoy.food'));
  line('ppi', 5, 'Producer prices, y/y', 'PPI', byCountry('us ea cn jp', '{}.ppi@yoy', '{}.ppi_yoy'));
  line('wages', 5, 'National wage growth, y/y', 'Wages', byCountry(MAIN, ...WAGES));
  line('wages_euro', 4, 'Hourly wage growth, large euro economies, y/y', 'Wages euro|€ wages', byCountry(EURO, ...WAGES));
  line('wages_ring', 5, 'Wage growth, Croatia and neighbours, y/y', 'HR wages|HR pay', byCountry(NEIGHBOURS, ...WAGES));
  line('ex_yu_wages', 4, 'Wage growth, ex-Yugoslavia, y/y', 'Wages ex-YU|YU pay', byCountry(EX_YU, ...WAGES));
  line('wages_cee', 4, 'Hourly wage growth, Visegrád Four and Romania, y/y', 'Wages CEE|CEE pay', byCountry(CEE, ...WAGES));
  quotes('wage_growth', 10, 'National wage growth in Europe, y/y, %', 'Wages Europe|Eur. pay', (EU_ALL + ' rs ba me mk al gb no is').split(' ').map(k => {
    if (k === 'be') return ['Belgium, per employee', 'be.wages.per_employee@yoy'];
    if (k === 'gb') return ['UK, weekly ex bonuses', 'gb.wages@yoy'];
    if (['ba', 'me', 'mk', 'al'].includes(k)) return [NAME[k] + ', gross', k + '.wages.gross@yoy'];
    return [NAME[k] + ', hourly', k + '.wages@yoy'];
  }));
  line('us_cpi', 6, 'US consumer prices, y/y', 'US CPI', [['Headline|All', ...CPI.map(s => s.replace('{}', 'us'))], ['Core', ...CORE.map(s => s.replace('{}', 'us'))], ['Services|Serv', 'us.cpi.services@yoy'], ['Goods', 'us.cpi.goods@yoy']]);
  line('us_cpi_life', 4, 'US cost of living, y/y', 'US living', [['Food', 'us.cpi.food@yoy'], ['Energy|En', 'us.cpi.energy@yoy'], ['Rent', 'us.cpi.shelter@yoy'], ['Other services|Serv', 'us.cpi.services_ex_rent@yoy']]);
  line('us_pce', 5, 'US PCE prices, y/y', 'US PCE', [['Headline|All', 'us.pce@yoy'], ['Core', 'us.pce.core@yoy'], ['Supercore|Super', 'us.pce.supercore@yoy'], ['Goods', 'us.pce.goods@yoy']]);
  line('us_now', 5, 'US consumer prices, 3-month annualised change', 'US CPI 3m', [['Core CPI|CPI', 'us.cpi.core@3m'], ['Core PCE|PCE', 'us.pce.core@3m'], ['Supercore|Super', 'us.pce.supercore@3m'], ['Core PPI|PPI', 'us.ppi.core@3m']]);
  line('us_trend', 4, 'US underlying inflation, y/y', 'US core CPI', [['Median', 'us.cpi_yoy.median'], ['Trimmed|Trim', 'us.cpi_yoy.trimmed'], ['Sticky', 'us.cpi_yoy.sticky'], ['Flexible|Flex', 'us.cpi_yoy.flexible']]);
  line('ea_cpi', 6, 'Euro area consumer prices, y/y', 'EA CPI', [['Headline|All', 'ea.cpi@yoy'], ['Core', 'ea.cpi.core@yoy'], ['Services|Serv', 'ea.cpi.services@yoy'], ['Goods', 'ea.cpi.goods@yoy']]);
  line('ea_parts', 5, 'Euro area inflation by source, points', 'EA parts', [['Services|Serv', 'ea.cpi_contrib.services'], ['Goods', 'ea.cpi_contrib.goods'], ['Food', 'ea.cpi_contrib.food'], ['Energy|En', 'ea.cpi_contrib.energy']]);
  line('ea_trend', 4, 'Euro area underlying inflation, y/y', 'EA core CPI', [['Supercore|Super', 'ea.cpi_yoy.supercore'], ['Trimmed|Trim', 'ea.cpi_yoy.trimmed'], ['Median', 'ea.cpi_yoy.median'], ['PCCI', 'ea.cpi_yoy.pcci']]);
  line('us_wages', 4, 'US wages, y/y', 'US wages|US pay', [['Hourly pay|Pay', 'us.wages@yoy'], ['Tracker|Track', 'us.wages_yoy.tracker'], ['Job changers|Move', 'us.wages_yoy.switchers'], ['Private pay ECI|ECI', 'us.labour_cost.wages@yoy', 'us.labour_cost.wages.nsa@yoy']]);
  line('ea_wages', 4, 'Euro area wages, y/y', 'EA wages|EA pay', [['Negotiated|Deal', 'ea.wages_yoy.negotiated'], ['Per employee|Pay', 'ea.wages.per_employee@yoy'], ['Tracker|Track', 'ea.wage_tracker'], ['Unit cost|ULC', 'ea.ulc@yoy']]);
  line('exp_us', 5, 'US expected inflation, %', 'US exp. CPI', [['Michigan 1y|UM 1y', 'exp.us.umich_1y'], ['Michigan 5y|UM 5y', 'exp.us.umich_5y'], ['NY Fed 1y|NY 1y', 'exp.us.sce_infl_1y'], ['NY Fed 3y|NY 3y', 'exp.us.sce_infl_3y']]);
  line('exp_ea', 4, 'Euro area expected inflation, %', 'EA exp. CPI', [['Felt now|Now', 'exp.ea.ces_infl_past'], ['In 1 year|1y', 'exp.ea.ces_infl_1y'], ['In 3 years|3y', 'exp.ea.ces_infl_3y'], ['In 5 years|5y', 'exp.ea.ces_infl_5y']]);
  line('exp_market', 5, 'Break-even inflation', 'Break-even', [['US 5y', 'us.y5@minus:us.real.y5'], ['US 10y', 'us.y10@minus:us.real.y10'], ['US 5y5y', 'us.bei.5y5y'], ['UK 10y', 'gb.bei.y10']]);
  line('inflation_forwards', 6, 'US inflation forwards, instantaneous compensation, %', 'Infl forwards|Infl fwd',
    [2, 5, 10, 20].map(y => [y + 'y ahead|' + y + 'y', 'us.bei.fwd' + y]), { implied: true });
  line('exp_firms', 3, 'Firms planning price changes, net balance', 'Price plans', byCountry('ea de fr es', 'exp.{}.selling_prices'));
  line('us_pipe', 4, 'US input prices and labour costs, y/y', 'US input costs', [['Imports|Imp', 'us.import_prices.core@yoy'], ['Intermediate|Mid', 'us.ppi.intermediate@yoy'], ['Producer|PPI', 'us.ppi.core@yoy'], ['Labour|ULC', 'us.ulc@yoy']]);
  line('ea_pipe', 4, 'Euro area import and producer prices, y/y', 'EA input costs', [['Imports|Imp', 'ea.import_prices@yoy'], ['Intermediate|Mid', 'ea.ppi.intermediate@yoy'], ['Consumer goods|Cons', 'ea.ppi.consumer@yoy'], ['Energy|En', 'ea.ppi.energy@yoy']]);
  line('us_costs', 3, 'US firms: costs, balance', 'US costs', [['New York|NY', 'us.bci.new_york.costs'], ['Philadelphia|Phil', 'us.bci.philadelphia.costs'], ['Dallas', 'us.bci.dallas.costs'], ['Services NY|Serv', 'us.bci_services.new_york.costs']]);
  line('hpi', 4, 'House prices, y/y', 'Houses', byCountry('us ea gb hr', '{}.hpi@yoy', '{}.hpi_yoy'));

  /* ---------- central banks ---------- */
  start('cb', { domain: 'rates' });
  table('cb_table', 34, 'Central banks, policy rates, meetings and economic indicators', 'Policy rates', lands('us ea gb jp ch ca au nz se no cn in kr id br mx cl co pe za tr pl cz hu ro rs il sa ru'), ['Rate', '{}.policy'], ['1y chg|1y', '{}.policy@year'], ['Next|Nxt', '{}.policy@when'], ['CPI', ...CPI, '{}.weo.inflation'], ['Core', ...CORE], ['Real rate|Real', '{}.policy@real:{}.cpi'], ['Growth|GDP', ...GDP, '{}.weo.gdp_growth'], ['Jobless|Jobs', '{}.unemp', '{}.weo.unemp']);
  quotes('fed', 8, 'What the Fed watches', 'Fed', [['Core PCE y/y', 'us.pce.core@yoy'], ['Core PCE 3m rate', 'us.pce.core@3m'], ['Supercore PCE y/y', 'us.pce.supercore@yoy'], ['Median CPI y/y', 'us.cpi_yoy.median'], ['Wage tracker y/y', 'us.wages_yoy.tracker'], ['Private pay ECI y/y', 'us.labour_cost.wages@yoy', 'us.labour_cost.wages.nsa@yoy'], ['Unemployment', 'us.unemp'], ['New jobs, thousand', 'us.employment@diff'], ['Vacancy rate', 'us.vacancy_rate'], ['Quit rate', 'us.quit_rate'], ['Michigan 5y', 'exp.us.umich_5y'], ['Break-even 5y5y', 'us.bei.5y5y'], ['GDPNow', 'now.us.gdpnow'], ['Conditions NFCI', 'risk.us.nfci'], ['2y less Fed rate', 'us.y2@spread:us.policy']]);
  quotes('ecb', 8, 'What the ECB watches', 'ECB', [['Inflation y/y', 'ea.cpi@yoy'], ['Core y/y', 'ea.cpi.core@yoy'], ['Services y/y', 'ea.cpi.services@yoy'], ['Persistent PCCI', 'ea.cpi_yoy.pcci'], ['Negotiated wages', 'ea.wages_yoy.negotiated'], ['Expected in 3y', 'exp.ea.ces_infl_3y'], ['GDP q/q', 'ea.gdp@chg'], ['Unemployment', 'ea.unemp'], ['Sentiment ESI', 'ea.esi'], ['Money M3 y/y', 'ea.m3@yoy'], ['Loans to firms y/y', 'ea.loans_firms@yoy'], ['Credit standards', 'ea.bls.firms_standards'], ['Italy 10y spread', 'it.y10@spread:de.y10'], ['Euro, weighted', 'ea.eer40'], ['Euribor 12m less €STR', 'ea.euribor.12m@spread:ea.estr']]);
  quotes('boe', 5, 'What the BoE watches', 'BoE', [['Inflation y/y', 'gb.cpi@yoy', 'gb.cpi_yoy'], ['Core y/y', 'gb.cpi.core@yoy', 'gb.cpi_yoy.core'], ['Services y/y', 'gb.cpi.services@yoy', 'gb.cpi_yoy.services'], ['Wages y/y', 'gb.wages@yoy', 'gb.wages_yoy'], ['Unemployment', 'gb.unemp'], ['GDP q/q', 'gb.gdp@chg', 'gb.gdp_qoq'], ['Break-even 10y', 'gb.bei.y10'], ['10y yield', 'gb.y10'], ['30y yield', 'gb.y30'], ['Pound, weighted', 'gb.neer']]);
  quotes('boj', 5, 'What the BoJ watches', 'BoJ', [['Inflation y/y', 'jp.cpi@yoy', 'jp.cpi_yoy'], ['Core y/y', 'jp.cpi.core@yoy', 'jp.cpi_yoy.core'], ['Wages y/y', 'jp.wages@yoy', 'jp.wages_yoy'], ['Unemployment', 'jp.unemp'], ['GDP q/q', 'jp.gdp@chg', 'jp.gdp_qoq'], ['USD/JPY', 'fx.usdjpy'], ['Yen, weighted', 'jp.neer'], ['2y yield', 'jp.y2'], ['10y yield', 'jp.y10'], ['30y yield', 'jp.y30']]);
  line('real_rate', 6, 'Policy rate less annual inflation', 'Real rates', byCountry(MAIN, '{}.policy@real:{}.cpi'), { natural: '1m' });
  line('fed_assets', 4, 'Fed assets and reserves, USD mn', 'Fed assets', [['Assets', 'us.cb_assets'], ['Treasuries|UST', 'us.cb_treasuries'], ['MBS', 'us.cb_mbs'], ['Bank reserves|Res', 'us.bank_reserves']]);
  line('ecb_assets', 4, 'Eurosystem balance sheet, EUR mn', 'ECB assets', [['Assets', 'ea.cb_assets'], ['Securities|Sec', 'ea.cb_securities'], ['Lending|Lend', 'ea.cb_lending'], ['Excess liquidity|Liq', 'ea.excess_liquidity']]);
  line('cb_size', 4, 'Central bank asset growth since start', 'CB assets', byCountry(MAIN, '{}.cb_assets'), { rebase: true });
  line('cb_high', 4, 'Policy rates in Turkey, Russia, Ukraine and Nigeria', 'Policy rates', byCountry('tr ru ua ng', '{}.policy'), { natural: '1m' });
  line('cb_asia', 3, 'Policy rates in South-East Asia', 'SE Asia rates', byCountry('id my ph th', '{}.policy'), { natural: '1m' });
  line('cb_gulf', 3, 'Policy rates: Middle East and Africa', 'ME rates', byCountry('sa il za kw', '{}.policy'), { natural: '1m' });

  /* ---------- money markets and bonds ---------- */
  start('rates', { block: 'bonds', row: 'curves' });
  const points = k => [
    ...(['us', 'ea'].includes(k) ? [[0.25, `${k}.y3m`], [0.5, `${k}.y6m`]] : []),
    ...[1, 2, 3, 5, 7, 10, 20, 30].map(m => [m, `${k}.y${m}`]),
  ];
  curve('curves', 9, 'Government yield curves', 'Curves', ...['us', 'de', 'gb', 'jp'].map(k => ({ label: both(k), points: points(k) })));
  for (const [k, size] of [['ea', 4], ['us', 7], ['de', 6], ['gb', 4], ['jp', 4]]) curve('curve_' + k, size, `Yield curve: ${NAME[k]}`, `${code(k)} curve`, { label: NAME[k], points: points(k) });
  start('rates', { block: 'bonds', row: 'yields', natural: '1m', years: 4 });
  line('y10', 6, '10-year government bond yields', '10y yields', byCountry('us de gb jp', '{}.y10'));
  line('y2', 5, '2-year government bond yields', '2y yields', byCountry('us de gb jp', '{}.y2'));
  for (const [k, size, short] of [['us', 7, 'US'], ['de', 6, 'DE'], ['gb', 4, 'UK'], ['jp', 4, 'JP']]) line('yields_' + k, size, `${NAME[k]} government bond yields`, `${short} yields`, [['2 years|2y', k + '.y2'], ['5 years|5y', k + '.y5'], ['10 years|10y', k + '.y10'], ['30 years|30y', k + '.y30']]);
  start('rates', { natural: '1m', years: 4 });
  line('slope', 5, 'Curve: 10 years less 2 years, bp', '10y−2y', byCountry('us de gb jp', '{}.y10@spread:{}.y2'));
  line('spread_euro', 6, 'Euro area 10y spreads to Germany, bp', '10y vs DE', byCountry('it fr es pt at gr', '{}.y10@spread:de.y10'));
  line('spread_ring', 5, 'Croatia, Slovenia, Hungary and Italy 10y spreads to Germany, bp', 'Region vs DE', byCountry(LOCAL_YIELDS, '{}.y10@spread:de.y10'));
  line('spread_cee', 4, 'Visegrád Four and Romania 10y yield less Germany, bp', 'CEE vs DE', byCountry(CEE, '{}.y10@spread:de.y10'));
  line('spread_us', 4, 'US 10y yield less foreign yields, bp', 'US spreads', [['Germany|DE', 'us.y10@spread:de.y10'], ['UK', 'us.y10@spread:gb.y10'], ['Japan|JP', 'us.y10@spread:jp.y10']]);
  line('real_yield', 5, 'US inflation-linked bond yields, %', 'US real yields', [['5 years|5y', 'us.real.y5'], ['10 years|10y', 'us.real.y10'], ['30 years|30y', 'us.real.y30'], ['5y5y', 'us.real.5y5y']]);
  start('rates');
  for (const [k, label] of [['us', 'US Treasury'], ['ea', 'Euro area AAA']]) {
    curve('fwd_curve_' + k, 5, label + ' instantaneous forward rates, %', code(k) + ' fwd curve',
      { label, points: [1, 2, 3, 5, 7, 10, 15, 20].map(m => [m, k + '.fwd.' + m + 'y']) });
  }
  line('sofr_futures', 5, 'SOFR futures options, implied 3-month mean rates, %', 'SOFR implied', [
    ['1st window|Q1', 'us.sofr.implied.q1'], ['2nd window|Q2', 'us.sofr.implied.q2'], ['3rd window|Q3', 'us.sofr.implied.q3'], ['4th window|Q4', 'exp.us.policy.1y']
  ], { implied: true });
  line('forward_us', 5, 'US forward rates', 'US forward', [['1y in 1y|1y1y', 'us.fwd.1y1y'], ['1y in 4y|4y1y', 'us.fwd.4y1y'], ['1y in 9y|9y1y', 'us.fwd.9y1y'], ['Fed rate|Fed', 'us.policy']]);
  line('forward_ea', 5, 'Euro area forward rates', 'EA forward', [['In 1 year|1y', 'ea.fwd.1y'], ['In 3 years|3y', 'ea.fwd.3y'], ['In 10 years|10y', 'ea.fwd.10y'], ['ECB rate|ECB', 'ea.policy']]);
  line('money_us', 4, 'US money market rates, %', 'US cash rates', [['SOFR', 'us.sofr'], ['Fed funds|EFFR', 'us.effr'], ['Bills 3m|3m', 'us.y3m'], ['On reserves|IORB', 'us.iorb']]);
  line('money_ea', 5, 'Euro money market rates, %', 'EA cash rates', [['€STR', 'ea.estr'], ['Euribor 3m|3m', 'ea.euribor.3m'], ['Euribor 6m|6m', 'ea.euribor.6m'], ['Euribor 12m|12m', 'ea.euribor.12m']]);
  line('term', 3, 'US term premium', 'Term premium', [['10 years|10y', 'us.term_premium.y10'], ['2 years|2y', 'us.term_premium.y2'], ['10y (Fed)|Fed', 'us.term_premium_kw.y10']]);
  line('liquidity', 4, 'US reserves, reverse repo and Treasury cash', 'US liquidity', [['Reserves|Res', 'us.bank_reserves'], ['Reverse repo|RRP', 'us.reverse_repo'], ['Treasury cash|TGA', 'us.gov_deposits']]);
  line('auction_us', 3, 'US auctions, bids per bond sold', 'US auctions', [['2 years|2y', 'us.auction.y2.cover'], ['5 years|5y', 'us.auction.y5.cover'], ['10 years|10y', 'us.auction.y10.cover'], ['30 years|30y', 'us.auction.y30.cover']]);
  line('auction_de', 3, 'German auctions, bids per bond sold', 'DE auctions', [['2 years|2y', 'de.auction.y2.cover'], ['5 years|5y', 'de.auction.y5.cover'], ['10 years|10y', 'de.auction.y10.cover'], ['30 years|30y', 'de.auction.y30.cover']]);

  /* ---------- credit ---------- */
  start('credit', { domain: 'rates' });
  line('house_loans', 4, 'Mortgage interest rates, %', 'Mortgages', byCountry('us ea gb hr', '{}.loan_rate_house'));
  line('firm_loans', 3, 'Interest rates on corporate loans, %', 'Firm loans', byCountry('de fr it hr', '{}.loan_rate_firms'));
  line('spreads_us', 4, 'US corporate bond spreads', 'US credit', [['Spread', 'us.gz_spread'], ['Excess premium|EBP', 'us.ebp']]);
  line('paper', 3, 'US commercial paper rates, %', 'Paper rates', [['Banks|Fin', 'us.cp.fin'], ['Firms', 'us.cp.nonfin'], ['Weak firms|A2P2', 'us.cp.a2p2'], ['Asset-backed|ABCP', 'us.cp.abcp']]);
  line('sloos', 4, 'US banks: tighter credit, balance', 'US lending', [['Firms', 'us.sloos.ci_large'], ['Offices|CRE', 'us.sloos.cre'], ['Cards', 'us.sloos.cards'], ['Cars', 'us.sloos.auto']]);
  line('bls', 4, 'Euro area banks: tighter credit, balance', 'EA lending', [['Firms', 'ea.bls.firms_standards'], ['Houses', 'ea.bls.house_standards'], ['Consumers|Cons', 'ea.bls.consumer_standards'], ['Firm demand|Dem', 'ea.bls.firms_demand']]);
  line('firm_credit', 3, 'Bank loans to firms, y/y', 'Firm credit', byCountry('de fr it hr', '{}.loans_firms_yoy'));
  line('home_credit', 3, 'Bank loans to households, y/y', 'Home credit', byCountry('de fr it hr', '{}.loans_hh_yoy'));
  line('banks_us', 3, 'US bank loans by borrower, y/y', 'US loans', [['Firms', 'us.banks.ci@yoy'], ['Offices|CRE', 'us.banks.cre@yoy'], ['Houses', 'us.banks.house@yoy'], ['Consumers|Cons', 'us.banks.consumer@yoy']]);
  line('money', 4, 'Money supply, y/y', 'Money', [['US M2|US', 'us.m2@yoy'], ['Euro area M3|EA', 'ea.m3@yoy'], ['China M2|CN', 'cn.m2@yoy', 'cn.m2_yoy'], ['Japan M2|JP', 'jp.m2@yoy', 'jp.m2_yoy']]);
  line('arrears', 4, 'US households: late payments, %', 'US arrears', [['Cards', 'us.household_arrears.cards'], ['Cars', 'us.household_arrears.cars'], ['Houses', 'us.household_arrears.mortgages'], ['Students|Stud', 'us.household_arrears.students']]);
  line('bad_loans', 3, 'US bad loans, %', 'US bad loans', [['Cards', 'us.delinquency.cards'], ['Firms', 'us.delinquency.ci'], ['Offices|CRE', 'us.delinquency.cre'], ['Houses', 'us.delinquency.house']]);
  line('debt_firms', 3, 'Debt of firms, % of GDP', 'Firm debt', byCountry('us ea cn jp', '{}.credit_firms'));
  line('debt_homes', 3, 'Debt of households, % of GDP', 'Home debt', byCountry('us ea cn gb', '{}.credit_hh'));
  line('debt_service', 3, 'Debt service of firms and households, % of income', 'Debt service', byCountry('us gb cn jp', '{}.dsr'));

  /* ---------- equities: by geography, by sector and by industry ---------- */
  start('equity', { rebase: true });
  line('eq_world', 7, 'Equity benchmarks in major markets', 'Equities', [['US S&P 500|US', 'eq.us.sp500_fund'], ['Europe 600|EU', 'eq.eu.stoxx600_fund'], ['Japan Nikkei|JP', 'eq.jp.nikkei'], ['China CSI 300|CN', 'eq.cn.csi300']]);
  line('eq_us', 6, 'US equity benchmarks', 'US equity', [['S&P 500|S&P', 'eq.us.sp500_fund'], ['Nasdaq 100|NDX', 'eq.us.nasdaq100_fund'], ['Dow Jones|Dow', 'eq.us.dow'], ['Russell 2000|RTY', 'eq.us.russell2000_fund']]);
  line('eq_europe', 6, 'European equity benchmarks', 'EU equity', [['DAX', 'eq.de.dax_fund'], ['CAC 40|CAC', 'eq.fr.cac40_fund'], ['FTSE MIB|MIB', 'eq.it.ftsemib_fund'], ['FTSE 100|FTSE', 'eq.gb.ftse100_fund']]);
  line('eq_asia', 5, 'Asian equity benchmarks', 'Asia equity', [['Korea|KR', 'eq.kr.msci_fund'], ['Taiwan|TW', 'eq.tw.taiex'], ['India|IN', 'eq.in.msci_fund'], ['China tech|CN', 'eq.theme.china_tech']]);
  const markets = { hr: 'crobex', si: 'sbitop', hu: 'bux', it: 'ftsemib_fund', rs: 'belex15', ba: 'sasx10', me: 'shares', mk: 'mbi10_fund' };
  const market = k => `eq.${k}.${markets[k]}`;
  line('eq_ring', 5, 'Croatia and neighbouring equity markets', 'Region equity', byCountry(NEIGHBOURS, market));
  line('ex_yu_equity', 4, 'Equity markets of ex-Yugoslavia', 'Equity ex-YU', byCountry(EX_YU, market));
  line('eq_cee', 4, 'Share price indices, Visegrád Four and Romania', 'Equity CEE', byCountry(CEE, 'eq.{}.shares'));
  line('eq_emerging', 4, 'Emerging market equity benchmarks', 'Other equity', [['Brazil|BR', 'eq.br.ibovespa'], ['Latin America|LatAm', 'eq.emg.latin_america_fund'], ['East Europe|EE', 'eq.emg.eastern_europe_fund'], ['Africa|Afr', 'eq.emg.africa_fund']]);
  line('eq_small', 4, 'European equity benchmarks by country', 'Other EU', [['Switzerland|CH', 'eq.ch.smi'], ['Spain|ES', 'eq.es.ibex'], ['Nordic|North', 'eq.eu.nordic_fund'], ['Poland|PL', 'eq.pl.wig20_fund']]);
  line('eq_breadth', 4, 'US equity funds by company size and weighting', 'US breadth', [['Largest firms|Mega', 'eq.us.mega_cap_fund'], ['All others|Rest', 'eq.us.ex_mega_cap_fund'], ['Equal weights|Equal', 'eq.us.sp500_equal_fund'], ['Medium firms|Mid', 'eq.us.sp400_fund']]);
  line('eq_style', 3, 'European equity funds by investment style', 'EU factors', [['Value', 'eq.eu.value_fund'], ['Growth|Grow', 'eq.eu.growth_fund'], ['Momentum|Mom', 'eq.eu.momentum_fund'], ['Low risk|Low', 'eq.eu.min_vol_fund']]);
  line('ai_chips', 6, 'AI processor makers, share prices', 'AI chips', [['NVIDIA|NVDA', 'co.nvda.gettex', 'co.nvda'], ['AMD', 'co.amd.gettex', 'co.amd'], ['Broadcom|AVGO', 'co.avgo.gettex', 'co.avgo'], ['Intel|INTC', 'co.intc.gettex', 'co.intc']]);
  line('ai_memory', 5, 'Memory and foundry share prices', 'Memory', [['Micron|MU', 'co.mu.gettex', 'co.mu'], ['Sandisk|SNDK', 'co.sndk.gettex', 'co.sndk'], ['TSMC|TSM', 'co.tsm'], ['Memory fund|Fund', 'eq.theme.memory']]);
  line('ai_tools', 4, 'Chip equipment share prices', 'Chip tools', [['ASML', 'co.asml.gettex', 'co.asml'], ['Applied|AMAT', 'co.amat.gettex', 'co.amat'], ['Lam|LRCX', 'co.lrcx.gettex', 'co.lrcx'], ['KLA|KLAC', 'co.klac.gettex', 'co.klac']]);
  line('ai_cloud', 5, 'Cloud computing share prices', 'Cloud', [['Microsoft|MSFT', 'co.msft.gettex', 'co.msft'], ['Alphabet|GOOG', 'co.googl.gettex', 'co.googl'], ['Amazon|AMZN', 'co.amzn.gettex', 'co.amzn'], ['Meta|META', 'co.meta.gettex', 'co.meta']]);
  line('ai_servers', 4, 'Server and data centre share prices', 'Servers', [['Dell', 'co.dell.gettex', 'co.dell'], ['Super Micro|SMCI', 'co.smci.gettex', 'co.smci'], ['Hon Hai|HonHai', 'co.honhai'], ['Quanta|QNTA', 'co.quanta']]);
  line('ai_power', 4, 'Data centre power and cooling share prices', 'AI power', [['Vertiv|VRT', 'co.vrt.gettex', 'co.vrt'], ['Schneider|SU', 'co.su.gettex', 'co.su'], ['Siemens Energy|ENR', 'co.enr.gettex', 'co.enr'], ['Grids fund|Grids', 'eq.theme.electrification']]);
  line('software', 5, 'Enterprise software share prices', 'Software', [['SAP', 'co.sap.gettex', 'co.sap'], ['IBM', 'co.ibm.gettex', 'co.ibm'], ['Oracle|ORCL', 'co.orcl.gettex', 'co.orcl'], ['Salesforce|CRM', 'co.crm.gettex', 'co.crm']]);
  line('software_new', 4, 'Data and AI software share prices', 'AI software', [['Palantir|PLTR', 'co.pltr.gettex', 'co.pltr'], ['ServiceNow|NOW', 'co.now.gettex', 'co.now'], ['Adobe|ADBE', 'co.adbe.gettex', 'co.adbe'], ['Cisco|CSCO', 'co.csco.gettex', 'co.csco']]);
  line('games', 4, 'Games and graphics share prices', 'Games', [['Games fund|Fund', 'eq.theme.video_games'], ['Take-Two|TTWO', 'co.ttwo.gettex', 'co.ttwo'], ['Roblox|RBLX', 'co.rblx.gettex', 'co.rblx'], ['Unity|U', 'co.u.gettex', 'co.u']]);
  line('cars_eu', 4, 'European carmaker share prices', 'EU cars', [['Volkswagen|VW', 'co.vow3.gettex', 'co.vow3'], ['BMW', 'co.bmw.gettex', 'co.bmw'], ['Mercedes|MBG', 'co.mbg.gettex', 'co.mbg'], ['Renault|RNO', 'co.rno.gettex', 'co.rno']]);
  line('cars_us', 4, 'US carmaker share prices', 'US cars', [['Tesla|TSLA', 'co.tsla.gettex', 'co.tsla'], ['GM', 'co.gm.gettex', 'co.gm'], ['Ford|F', 'co.f.gettex', 'co.f'], ['Stellantis|STLA', 'co.stla.gettex', 'co.stla']]);
  line('aero', 4, 'Aerospace share prices', 'Aerospace', [['Boeing|BA', 'co.ba.gettex', 'co.ba'], ['Airbus|AIR', 'co.air.gettex', 'co.air'], ['RTX', 'co.rtx.gettex', 'co.rtx'], ['Lockheed|LMT', 'co.lmt.gettex', 'co.lmt']]);
  line('engines', 4, 'Aircraft engine maker share prices', 'Engines', [['GE Aerospace|GE', 'co.ge.gettex', 'co.ge'], ['Safran|SAF', 'co.saf.gettex', 'co.saf'], ['Rolls-Royce|RR', 'co.rr.gettex', 'co.rr'], ['MTU|MTX', 'co.mtx.gettex', 'co.mtx']]);
  line('defence', 4, 'European defence share prices', 'Defence', [['Rheinmetall|RHM', 'co.rhm.gettex', 'co.rhm'], ['Hensoldt|HAG', 'co.hag.gettex', 'co.hag'], ['BAE', 'co.bae.gettex', 'co.bae'], ['Leonardo|LDO', 'co.ldo.gettex', 'co.ldo']]);
  line('oil_firms', 4, 'Oil company share prices', 'Oil firms', [['Chevron|CVX', 'co.cvx.gettex', 'co.cvx'], ['Shell|SHEL', 'co.shel.gettex', 'co.shel'], ['Total|TTE', 'co.tte.gettex', 'co.tte'], ['BP', 'co.bp.gettex', 'co.bp']]);
  line('utilities', 4, 'Electric utility share prices', 'Utilities', [['Siemens Energy|ENR', 'co.enr.gettex', 'co.enr'], ['E.ON|EOAN', 'co.eoan.gettex', 'co.eoan'], ['RWE', 'co.rwe.gettex', 'co.rwe'], ['Vestas|VWS', 'co.vws.gettex', 'co.vws']]);
  line('food_firms', 4, 'Food and beverage share prices', 'Food firms', [['Nestlé|NESN', 'co.nesn.gettex', 'co.nesn'], ['Danone|BN', 'co.bn.gettex', 'co.bn'], ['Mondelez|MDLZ', 'co.mdlz.gettex', 'co.mdlz'], ['Coca-Cola|KO', 'co.ko.gettex', 'co.ko']]);
  line('farm_firms', 3, 'Agricultural share prices', 'Farm firms', [['Deere|DE', 'co.de.gettex', 'co.de'], ['ADM', 'co.adm.gettex', 'co.adm'], ['Bayer|BAYN', 'co.bayn.gettex', 'co.bayn'], ['Farm fund|Fund', 'eq.theme.agribusiness']]);
  line('banks', 4, 'Bank share prices', 'Banks', [['JPMorgan|JPM', 'co.jpm.gettex', 'co.jpm'], ['Deutsche|DBK', 'co.dbk.gettex', 'co.dbk'], ['Erste|EBS', 'co.ebs.gettex', 'co.ebs'], ['US regional|KRE', 'eq.us.sector.regional_banks']]);
  line('hr_shares', 4, 'Croatian share prices', 'HR shares', [['Končar|KOEI', 'co.koei'], ['Podravka|PODR', 'co.podr'], ['Hrvatski Telekom|HT', 'co.ht'], ['Zagrebačka|ZABA', 'co.zaba']]);
  line('ring_shares', 3, 'Slovenian and Hungarian share prices', 'Region shares', [['Krka|KRKG', 'co.krkg'], ['NLB', 'co.nlbr'], ['OTP', 'co.otp'], ['MOL', 'co.mol']]);
  line('chip_sales', 4, 'World sales of chips, y/y', 'Chip sales', [['World', 'world.semi_sales@yoy'], ['America|US', 'world.semi_sales.americas@yoy'], ['Asia', 'world.semi_sales.asia_pacific@yoy'], ['Europe|EU', 'world.semi_sales.europe@yoy']], { rebase: false });
  line('taiwan_sales', 4, 'Taiwan company sales, y/y', 'TW sales', [['TSMC', 'co.tsm.sales@yoy'], ['Hon Hai', 'co.honhai.sales@yoy'], ['Quanta', 'co.quanta.sales@yoy'], ['Nanya, memory|Nanya', 'co.nanya.sales@yoy']], { rebase: false });
  line('valuation', 4, 'S&P 500 cyclically adjusted P/E ratio', 'S&P CAPE', [['Price to 10y profit|CAPE', 'eq.us.cape']], { rebase: false });
  line('premium', 3, 'US equity risk premium and 10y real yield', 'US ERP', [['Equity premium|ERP', 'eq.us.erp'], ['Real yield 10y|Real', 'us.real.y10']], { rebase: false });
  const SECTOR = [['Technology', 'technology'], ['Semiconductors', 'semis'], ['Software', 'software'], ['Communication', 'communication'], ['Consumer goods', 'consumer_discretionary'], ['Staples', 'consumer_staples'], ['Energy', 'energy'], ['Financials', 'financials'], ['Regional banks', 'regional_banks'], ['Health', 'health'], ['Biotech', 'biotech'], ['Industrials', 'industrials'], ['Aerospace', 'aerospace'], ['Transport', 'transport'], ['Materials', 'materials'], ['Metals, mines', 'metals_mining'], ['Homebuilders', 'homebuilders'], ['Real estate', 'real_estate'], ['Utilities', 'utilities'], ['Retail', 'retail']];
  table('eq_perf', 12, 'Equity prices and % changes by market', 'Equity Δ %', [['World', 'eq.world.msci_acwi_fund'], ['S&P 500', 'eq.us.sp500_fund'], ['Nasdaq 100', 'eq.us.nasdaq100_fund'], ['Dow Jones', 'eq.us.dow'], ['Russell 2000', 'eq.us.russell2000_fund'], ['Europe 600', 'eq.eu.stoxx600_fund'], ['Euro 50', 'eq.ea.eurostoxx50_fund'], ['DAX', 'eq.de.dax_fund'], ['CAC 40', 'eq.fr.cac40_fund'], ['FTSE MIB', 'eq.it.ftsemib_fund'], ['IBEX', 'eq.es.ibex'], ['FTSE 100', 'eq.gb.ftse100_fund'], ['SMI', 'eq.ch.smi'], ['Nikkei', 'eq.jp.nikkei'], ['CSI 300', 'eq.cn.csi300'], ['TAIEX', 'eq.tw.taiex'], ['Korea', 'eq.kr.msci_fund'], ['India', 'eq.in.msci_fund'], ['Ibovespa', 'eq.br.ibovespa'], ['Emerging', 'eq.emg.msci_em_fund'], ['CROBEX', 'eq.hr.crobex'], ['SBITOP', 'eq.si.sbitop'], ['BUX', 'eq.hu.bux'], ['WIG 20', 'eq.pl.wig20_fund'], ['Turkey', 'eq.tr.msci_fund']], ...PERF);
  table('eq_sectors', 11, 'US sector fund prices and % changes', 'US sector Δ %', SECTOR.map(([name, k]) => [name, 'eq.us.sector.' + k]), ...PERF);
  table('eq_sectors_eu', 7, 'European sector fund prices and % changes', 'EU sector Δ %', [['Technology', 'technology'], ['Telecom', 'telecom'], ['Consumer goods', 'consumer_discretionary'], ['Staples', 'consumer_staples'], ['Energy', 'energy'], ['Banks', 'banks'], ['Insurance', 'insurance'], ['Health', 'health'], ['Industrials', 'industrials'], ['Materials', 'materials'], ['Mines, steel', 'basic_resources'], ['Utilities', 'utilities'], ['Real estate', 'real_estate']].map(([name, k]) => [name, 'eq.eu.sector.' + k]), ...PERF);
  table('eq_themes', 8, 'Thematic fund prices and % changes', 'Themes Δ %', [['Semiconductors', 'semis'], ['Memory', 'memory'], ['Robots, AI', 'robotics_ai'], ['Data centres', 'data_centres'], ['Electric grids', 'electrification'], ['China tech', 'china_tech'], ['Electric cars', 'smart_mobility'], ['New energy', 'new_energy'], ['Defence EU', 'defence_europe'], ['Space', 'space'], ['Video games', 'video_games'], ['Gold mines', 'gold_miners'], ['Rare metals', 'critical_metals'], ['Farming', 'agribusiness'], ['Luxury', 'luxury'], ['Water', 'water']].map(([name, k]) => [name, 'eq.theme.' + k]), ...PERF);

  /* ---------- economic activity ---------- */
  start('activity');
  table('eu_table', 40, 'Europe GDP growth, jobs, industry and public finances', 'EU activity', lands(EU_ALL), ['GDP y/y|GDP', ...GDP, '{}.weo.gdp_growth'], ['Jobless|Jobs', '{}.unemp'], ['Industry|IP', '{}.ip@yoy'], ['Retail|Ret', '{}.retail@yoy'], ['Mood|ESI', '{}.esi'], ['Houses|HPI', '{}.hpi@yoy'], ['Debt', '{}.gov_debt', '{}.weo.debt'], ['Balance|Bal', '{}.gov_balance', '{}.weo.balance']);
  table('world_table', 40, 'World GDP growth, jobs, trade and public finances', 'World activity', lands('us cn jp in gb br ca ru kr au mx id tr sa ch tw ar za sg my th vn ph eg ng il ae cl co pk'), ['GDP y/y|GDP', ...GDP, '{}.weo.gdp_growth'], ['Jobless|Jobs', '{}.unemp', '{}.weo.unemp'], ['Industry|IP', '{}.ip@yoy', '{}.ip_yoy'], ['Retail|Ret', '{}.retail@yoy', '{}.retail_yoy'], ['Exports|Exp', '{}.exports@yoy', '{}.exports_yoy'], ['Debt', '{}.weo.debt'], ['Balance|Bal', '{}.weo.balance'], ['Current account|C/A', '{}.weo.current_account']);
  line('gdp', 7, 'Real GDP growth, y/y', 'GDP', byCountry(MAIN, ...GDP));
  line('gdp_euro', 5, 'Real GDP growth, y/y: euro area', 'GDP euro', byCountry(EURO, ...GDP));
  line('gdp_asia', 4, 'Real GDP growth, y/y: Asia', 'GDP Asia', byCountry(ASIA, ...GDP));
  line('gdp_cee', 4, 'Real GDP growth, y/y: Visegrád Four and Romania', 'GDP CEE', byCountry(CEE, ...GDP));
  line('gdp_ring', 4, 'Real GDP growth, y/y: Croatia and neighbours', 'GDP region', byCountry(NEIGHBOURS, ...GDP));
  line('ex_yu_gdp', 4, 'Real GDP growth, y/y, ex-Yugoslavia', 'GDP ex-YU', byCountry(EX_YU, ...GDP));
  line('unemp', 6, 'Unemployment rate, %', 'Jobless %', byCountry(MAIN, '{}.unemp'));
  line('unemp_euro', 4, 'Euro area unemployment rates, %', 'EA jobless', byCountry(EURO, '{}.unemp'));
  line('unemp_ring', 4, 'Unemployment rates in Croatia and neighbours, %', 'HR jobless', byCountry(NEIGHBOURS, '{}.unemp'));
  line('ex_yu_unemp', 4, 'Unemployment in ex-Yugoslavia, %', 'Jobs ex-YU', byCountry(EX_YU, '{}.unemp'));
  line('unemp_cee', 4, 'Unemployment in the Visegrád Four and Romania, %', 'Jobs CEE', byCountry(CEE, '{}.unemp'));
  line('us_jobs', 5, 'US jobs, change in thousand', 'US jobs', [['All', 'us.employment@diff'], ['Private|Priv', 'us.employment.private@diff'], ['Health', 'us.employment.health@diff'], ['Government|Gov', 'us.employment.government@diff']]);
  line('us_unemp', 4, 'US unemployment by group', 'US jobless', [['All', 'us.unemp'], ['Broad U6|U6', 'us.unemp.u6'], ['Age 20 to 24|20-24', 'us.unemp.age20_24'], ['Graduates|Grad', 'us.unemp.graduates']]);
  line('us_turnover', 4, 'US labour turnover, %', 'US turnover', [['Vacancies|Vac', 'us.vacancy_rate'], ['Hires', 'us.hire_rate'], ['Quits', 'us.quit_rate'], ['Layoffs|Lay', 'us.layoff_rate']]);
  line('us_claims', 4, 'US claims for unemployment benefit', 'US claims', [['New', 'us.claims'], ['Insured|Ins', 'us.claims.insured']], { rebase: true });
  line('ip', 4, 'Industrial output, y/y', 'Industry', byCountry('us ea cn jp', '{}.ip@yoy', '{}.ip_yoy'));
  line('retail', 4, 'Retail sales, y/y', 'Retail', byCountry('us ea gb cn', '{}.retail@yoy', '{}.retail_yoy'));
  line('esi', 4, 'Economic sentiment, average = 100', 'Sentiment', byCountry('ea de fr it', '{}.esi'));
  line('bci', 4, 'Euro area confidence by sector, net balance', 'EA confidence', [['Industry|Ind', 'ea.bci'], ['Services|Serv', 'ea.bci.services'], ['Retail', 'ea.bci.retail'], ['Consumers|Cons', 'ea.cci']]);
  line('us_bci', 4, 'US factories by region, balance', 'US factories', [['New York|NY', 'us.bci.new_york'], ['Philadelphia|Phil', 'us.bci.philadelphia'], ['Richmond|Rich', 'us.bci.richmond'], ['Dallas', 'us.bci.dallas']]);
  line('us_growth', 4, 'US demand, y/y', 'US demand', [['Consumers|Cons', 'us.gdp.consumption@yoy'], ['Equipment|Equip', 'us.gdp.equipment@yoy'], ['Housing|House', 'us.gdp.housing@yoy'], ['Government|Gov', 'us.gdp.government@yoy']]);
  line('us_capex', 4, 'US investment by type, annual rate in USD mn', 'US capex', [['Computers|Comp', 'us.capex.computers'], ['Software|Soft', 'us.capex.software'], ['Data centres|DC', 'us.capex.data_centres'], ['Factories|Fact', 'us.capex.factories']]);
  line('us_housing', 4, 'US homes, thousand per year', 'US homes', [['Permits|Perm', 'us.permits'], ['Starts', 'us.housing_starts'], ['New home sales|Sales', 'us.home_sales.new']]);
  line('de_pulse', 3, 'German factory orders, output and truck traffic', 'DE output', [['Orders', 'de.orders'], ['Output', 'de.ip'], ['Energy-heavy|Heavy', 'de.ip.energy_intensive'], ['Truck toll|Trucks', 'de.truck_toll']], { rebase: true, natural: '1m' });
  line('job_ads', 3, 'Job adverts, February 2020 = 100', 'Job ads', byCountry('us de fr es', '{}.job_postings'));
  line('exports', 4, 'Exports, y/y', 'Exports', byCountry('cn kr de us', '{}.exports@yoy', '{}.exports_yoy'));
  line('external', 3, 'Current account, % of GDP', 'C/A', byCountry('us ea cn jp', '{}.current_account', '{}.weo.current_account'));
  line('cars', 3, 'New car registrations, y/y', 'Car sales', byCountry(EURO, '{}.car_registrations@yoy'));

  /* ---------- public finance ---------- */
  start('public', { domain: 'activity' });
  line('debt', 4, 'Government debt, % of GDP', 'Debt', byCountry(MAIN, '{}.weo.debt'));
  line('debt_euro', 4, 'Government debt, % of GDP: euro area', 'Debt euro', byCountry(EURO, '{}.gov_debt'));
  line('debt_ring', 3, 'Government debt, % of GDP, Croatia and neighbours, annual IMF', 'Debt region', byCountry(NEIGHBOURS, '{}.weo.debt'));
  line('ex_yu_debt', 3, 'Government debt, % of GDP, ex-Yugoslavia, annual IMF', 'Debt ex-YU', byCountry(EX_YU, '{}.weo.debt'));
  line('debt_cee', 3, 'Government debt, % of GDP, Visegrád Four and Romania', 'Debt CEE', byCountry(CEE, '{}.gov_debt'));
  line('balance_euro', 3, 'Government balance, % of GDP: euro area', 'Balance euro', byCountry(EURO, '{}.gov_balance'));
  line('balance_ring', 3, 'Government balance, % of GDP, Croatia and neighbours, annual IMF', 'Balance region', byCountry(NEIGHBOURS, '{}.weo.balance'));
  line('ex_yu_balance', 3, 'Government balance, % of GDP, ex-Yugoslavia, annual IMF', 'Balance ex-YU', byCountry(EX_YU, '{}.weo.balance'));
  line('balance_cee', 3, 'Government balance, % of GDP, Visegrád Four and Romania', 'Balance CEE', byCountry(CEE, '{}.gov_balance'));
  line('interest', 3, 'Government interest cost, % of GDP', 'Interest cost', byCountry(EURO, '{}.gov_interest'));
  line('us_budget', 4, 'US federal budget, sum of 12 months', 'US budget', [['Income', 'us.receipts@roll'], ['Spending|Spend', 'us.outlays@roll'], ['Interest|Int', 'us.outlays.interest@roll'], ['Balance|Bal', 'us.budget_balance@roll']]);
  line('us_holders', 3, 'Foreign holders of US debt, USD bn', 'UST holders', byCountry('jp gb cn be', '{}.ust_holdings'));

  /* ---------- risk ---------- */
  start('risk');
  futures('vix_futures', 'VIX volatility futures, monthly settlements in points', 'VIX futures', 'VX', 8, 'risk.us.vix.futures.m');
  line('ciss', 5, 'Financial stress index by economy (CISS)', 'CISS', byCountry('us ea gb cn', 'risk.{}.ciss'));
  line('ofr', 4, 'OFR world financial stress index by component', 'OFR stress', [['Credit', 'risk.world.ofr_fsi.credit'], ['Equity', 'risk.world.ofr_fsi.equity'], ['Funding|Fund', 'risk.world.ofr_fsi.funding'], ['Volatility|Vol', 'risk.world.ofr_fsi.volatility']]);
  line('nfci', 4, 'US financial conditions, average = 0', 'Conditions', [['All', 'risk.us.nfci'], ['Risk', 'risk.us.nfci.risk'], ['Credit', 'risk.us.nfci.credit'], ['Leverage|Lev', 'risk.us.nfci.leverage']]);
  line('gpr', 4, 'Geopolitical risk index', 'GPR index', [['Threats', 'risk.world.gpr_daily.threats'], ['Acts', 'risk.world.gpr_daily.acts']]);
  line('epu', 4, 'Economic policy uncertainty index', 'Policy risk', byCountry('us de cn gb', 'risk.{}.epu'));
  line('recession', 4, 'US recession probability', 'Recession', [['Yield curve|Curve', 'risk.us.recession_prob'], ['Bond premium|Bonds', 'risk.us.recession_prob_ebp']]);
  line('at_risk', 4, 'US real GDP growth scenarios, next 12 months', 'GDP range', [['Bad case|10%', 'risk.us.growth_at_risk.p10'], ['Middle|50%', 'risk.us.growth_at_risk.p50'], ['Good case|90%', 'risk.us.growth_at_risk.p90']]);
  line('cot_fx', 3, 'Hedge funds: currencies, net contracts', 'Funds FX', [['EUR', 'cot.eur.lev_long@minus:cot.eur.lev_short'], ['JPY', 'cot.jpy.lev_long@minus:cot.jpy.lev_short'], ['GBP', 'cot.gbp.lev_long@minus:cot.gbp.lev_short'], ['CHF', 'cot.chf.lev_long@minus:cot.chf.lev_short']]);
  line('cot_rates', 3, 'Hedge funds: US Treasuries, net contracts', 'Funds UST', [['2 years|2y', 'cot.ust2.lev_long@minus:cot.ust2.lev_short'], ['5 years|5y', 'cot.ust5.lev_long@minus:cot.ust5.lev_short'], ['10 years|10y', 'cot.ust10.lev_long@minus:cot.ust10.lev_short'], ['30 years|30y', 'cot.ust30.lev_long@minus:cot.ust30.lev_short']]);
  line('cot_equity', 3, 'Hedge funds: equities, net contracts', 'Funds equity', [['S&P 500|S&P', 'cot.sp500.lev_long@minus:cot.sp500.lev_short'], ['Nasdaq|NDX', 'cot.nasdaq.lev_long@minus:cot.nasdaq.lev_short'], ['Russell|RTY', 'cot.russell.lev_long@minus:cot.russell.lev_short'], ['VIX', 'cot.vix.lev_long@minus:cot.vix.lev_short']]);
  line('cot_goods', 3, 'Funds: commodities, net contracts', 'Funds goods', [['Gold', 'cot.gold.fund_long@minus:cot.gold.fund_short'], ['Oil', 'cot.oil.fund_long@minus:cot.oil.fund_short'], ['Copper', 'cot.copper.fund_long@minus:cot.copper.fund_short'], ['Gas', 'cot.gas.fund_long@minus:cot.gas.fund_short']]);
  range('gauges', 7, 'Financial risk indicators in their historical ranges', 'Risk ranges', [['Stress US', 'risk.us.ciss'], ['Stress euro area', 'risk.ea.ciss'], ['Stress China', 'risk.cn.ciss'], ['World stress', 'risk.world.ofr_fsi'], ['US conditions', 'risk.us.nfci'], ['US corporate bonds', 'risk.us.cmdi'], ['Euro government bonds', 'risk.ea.ciss_gov'], ['Italy spread', 'it.y10@spread:de.y10'], ['Geopolitics', 'risk.world.gpr_daily'], ['Trade policy', 'risk.us.tpu_daily'], ['Policy uncertainty', 'risk.us.epu_daily'], ['Supply chains', 'risk.world.gscpi'], ['News mood US', 'risk.us.news_sentiment']]);

  /* ---------- geostrategy ---------- */
  start('geo', { domain: 'risk' });
  line('straits', 5, 'Ships per day in the straits', 'Straits', [['Suez', 'ship.suez'], ['Bab el-Mandeb|Bab', 'ship.bab_el_mandeb'], ['Hormuz|Horm', 'ship.hormuz'], ['Panama|Pan', 'ship.panama']]);
  line('straits_east', 4, 'Ships per day: other routes', 'Routes', [['Malacca|Mal', 'ship.malacca'], ['Taiwan|TW', 'ship.taiwan'], ['Good Hope|Cape', 'ship.good_hope'], ['Bosporus|Bosp', 'ship.bosporus']]);
  line('containers', 3, 'Container traffic at ports, % change since start', 'Port traffic', [['World', 'ship.world.containers'], ['North Europe|EU', 'ship.eu_north.containers'], ['Singapore|SG', 'ship.sg.containers']], { rebase: true });
  line('baltic_dry', 5, 'Baltic Dry Index and dry bulk freight, points', 'Baltic Dry|BDI', [['Baltic Dry|BDI', 'ship.rate.bdi'], ['Capesize|BCI', 'ship.rate.bci'], ['Panamax|BPI', 'ship.rate.bpi'], ['Supramax|BSI', 'ship.rate.bsi']]);
  line('container_freight', 5, 'Valencia container freight indices, Jan 2018 = 1000', 'Container freight|VCFI', [['All routes|VCFI', 'ship.rate.vcfi.all'], ['W. Mediterranean|Med', 'ship.rate.vcfi.med'], ['Far East|Asia', 'ship.rate.vcfi.asia']]);
  line('ru_oil', 3, 'Russian oil sales per day', 'RU oil', [['China|CN', 'strat.ru.oil_to.cn'], ['India|IN', 'strat.ru.oil_to.in'], ['Turkey|TR', 'strat.ru.oil_to.tr'], ['EU', 'strat.ru.oil_to.eu']]);
  line('conflict', 3, 'Deaths in conflicts per month', 'Conflicts', [['World', 'strat.world.conflict_deaths'], ['Ukraine|UA', 'strat.ua.conflict_deaths'], ['Gaza + West Bank|PS', 'strat.ps.conflict_deaths'], ['Sudan|SD', 'strat.sd.conflict_deaths']]);
  line('military', 3, 'Military spending, % of GDP', 'Military', byCountry('us ru cn il', 'strat.{}.military_gdp'));
  line('nato', 3, 'Defence spending, % of GDP (NATO)', 'NATO', byCountry('pl de fr hr', 'strat.{}.defence_gdp'));
  line('us_imports', 4, 'US imports by origin', 'US imports', [['China|CN', 'us.imports.cn', 'strat.us.imports_from.cn'], ['Mexico|MX', 'us.imports.mx', 'strat.us.imports_from.mx'], ['EU', 'us.imports.eu', 'strat.us.imports_from.eu'], ['Vietnam|VN', 'us.imports.vn', 'strat.us.imports_from.vn']]);
  line('cn_exports', 3, 'Chinese exports by destination', 'CN exports', [['US', 'strat.cn.exports_to.us'], ['EU', 'strat.cn.exports_to.eu'], ['Russia|RU', 'strat.cn.exports_to.ru']]);
  line('customs', 3, 'US customs duties collected, USD', 'US duties', [['Gross', 'strat.us.customs'], ['Net', 'strat.us.customs_net']]);
  line('chip_tools', 3, 'EU chip machines by destination', 'Chip tools', [['China|CN', 'strat.eu.chip_machines_to.cn', 'strat.nl.chip_machines_to.cn'], ['Taiwan|TW', 'strat.eu.chip_machines_to.tw', 'strat.nl.chip_machines_to.tw'], ['Korea|KR', 'strat.eu.chip_machines_to.kr', 'strat.nl.chip_machines_to.kr'], ['US', 'strat.eu.chip_machines_to.us', 'strat.nl.chip_machines_to.us']]);
  line('minerals', 3, 'Share of China in world output, %', 'CN minerals', [['Rare earths|Rare', 'strat.cn.mineral_share.rare_earths'], ['Gallium|Ga', 'strat.cn.mineral_share.gallium'], ['Graphite|C', 'strat.cn.mineral_share.graphite'], ['Tungsten|W', 'strat.cn.mineral_share.tungsten']]);
  line('gpr_lands', 4, 'Geopolitical risk by country', 'GPR', byCountry('ru il cn us', 'risk.{}.gpr'));

  /* ---------- Croatia and its region ---------- */
  start('region', { domain: 'activity' });
  table('region_table', 22, 'Croatia and wider region, inflation, yields, GDP, wages and debt', 'Regional data', lands(REGION), ['CPI', ...CPI, '{}.weo.inflation'], ['Policy|Rate', '{}.policy'], ['10y', '{}.y10'], ['GDP', ...GDP, '{}.weo.gdp_growth'], ['Jobless|Jobs', '{}.unemp', '{}.weo.unemp'], ['Wages|Wage', ...WAGES], ['Industry|IP', '{}.ip@yoy', '{}.ip_yoy'], ['Debt', '{}.gov_debt', '{}.weo.debt'], ['Balance|Bal', '{}.gov_balance', '{}.weo.balance'], ['C/A', '{}.weo.current_account']);
  line('hr_cpi', 5, 'Croatian consumer prices, y/y', 'HR CPI', [['Headline|All', 'hr.cpi@yoy'], ['Core', 'hr.cpi.core@yoy'], ['Services|Serv', 'hr.cpi.services@yoy'], ['Food', 'hr.cpi.food@yoy']], { domain: 'inflation', block: 'inflation' });
  line('hr_real', 4, 'Croatian output and demand, y/y', 'HR activity', [['GDP', 'hr.gdp@yoy'], ['Industry|IP', 'hr.ip@yoy'], ['Retail', 'hr.retail@yoy'], ['Construction|Build', 'hr.construction@yoy']]);
  line('hr_credit', 3, 'Croatian credit, y/y', 'HR credit', [['Firms', 'hr.loans_firms_yoy'], ['Households|Homes', 'hr.loans_hh_yoy']], { domain: 'rates', block: 'credit' });
  line('ex_yu_cpi', 5, 'Inflation, y/y: ex-Yugoslavia', 'CPI ex-YU', byCountry(EX_YU, ...CPI), { domain: 'inflation', block: 'inflation' });
  line('ring_cpi', 4, 'Countries bordering ex-Yugoslavia, CPI y/y', 'Regional CPI', byCountry(RING, ...CPI), { domain: 'inflation', block: 'inflation' });
  line('ex_yu_policy', 3, 'Regional policy rates, ECB and independent central banks', 'Region rates', byCountry('ea hu rs mk al ro', '{}.policy'), { domain: 'rates', block: 'cb', natural: '1m' });

  /* ---------- outlook ---------- */
  start('forecast', { domain: 'activity', annual: true });
  table('weo', 34, 'IMF annual real GDP growth, CPI, unemployment, debt and balances', 'IMF GDP & CPI', lands('world us ea cn in jp de gb fr it es br ca ru kr au mx id tr sa ar pl za ng eg hr'), ['Real GDP %|GDP %|GDP', '{}.weo.gdp_growth~1y'], ['Avg CPI %|CPI %|CPI', '{}.weo.inflation~1y'], ['Jobless %|Jobs', '{}.weo.unemp~1y'], ['Debt/GDP|Debt', '{}.weo.debt~1y'], ['Budget/GDP|Budget|Bal', '{}.weo.balance~1y'], ['Current a/c/GDP|C/A/GDP|C/A', '{}.weo.current_account~1y']);
  start('forecast', { domain: 'activity' });
  line('weo_growth', 5, 'IMF real GDP growth and forecast, annual %', 'IMF GDP %', byCountry('us ea cn in', '{}.weo.gdp_growth'));
  line('weo_inflation', 5, 'IMF average CPI inflation and forecast, annual %', 'IMF CPI %', byCountry(MAIN, '{}.weo.inflation'), { domain: 'inflation', block: 'inflation' });
  line('us_nowcast', 4, 'US real GDP growth nowcasts, annualised q/q', 'US GDP now', [['Atlanta Fed|ATL', 'now.us.gdpnow'], ['New York Fed|NY', 'now.us.gdp_nyfed']]);
  line('us_nowcast_cpi', 4, 'US CPI and PCE inflation nowcasts, y/y', 'US CPI now', [['CPI', 'now.us.cpi_yoy'], ['Core CPI|C-CPI', 'now.us.cpi_core_yoy'], ['PCE', 'now.us.pce_yoy'], ['Core PCE|C-PCE', 'now.us.pce_core_yoy']], { domain: 'inflation', block: 'inflation' });

  /* ---------- calendar and headlines ---------- */
  start('calendar');
  add('calendar', 'calendar', 10, 'Economic calendar', 'Calendar', {});
  add('events', 'events', 9, 'Next releases, each with its history', 'Next releases', {});
  add('events', 'released', 6, 'Latest releases, actual (expected)', 'Latest releases', { released: true });
  add('news', 'news', 4, 'Headlines of central banks and public bodies', 'Headlines', {});

  /* ---------- maps ---------- */
  start('maps');
  map('w_growth', 8, 'World real GDP growth, annual %', 'GDP growth', 'world', 'world', '{}.weo.gdp_growth');
  map('w_infl', 8, 'World average CPI inflation, annual %', 'CPI y/y', 'world', 'world', '{}.weo.inflation');
  map('w_debt', 4, 'World: government debt, % of GDP', 'Debt', 'world', 'world', '{}.weo.debt');
  map('w_ca', 3, 'World: current account, % of GDP', 'C/A', 'world', 'world', '{}.weo.current_account');
  map('w_unemp', 3, 'World unemployment rate, %', 'Jobless %', 'world', 'world', '{}.weo.unemp');
  for (const [v, name] of [['north_america', 'North America'], ['south_america', 'South America'], ['africa', 'Africa'], ['asia', 'Asia'], ['middle_east', 'Middle East'], ['east_asia', 'East Asia'], ['oceania', 'Oceania']]) map('g_' + v, 2.5, name + ': GDP growth', name.replace('America', 'Am.'), 'world', v, '{}.weo.gdp_growth');
  map('eu_infl', 7, 'Europe: inflation, y/y', 'EU CPI', 'europe', 'europe', '{}.cpi@yoy', '{}.weo.inflation');
  map('eu_unemp', 5, 'Europe: unemployment', 'EU jobless', 'europe', 'europe', '{}.unemp', '{}.weo.unemp');
  map('eu_growth', 5, 'Europe: GDP growth, y/y', 'EU growth', 'europe', 'europe', '{}.gdp@yoy', '{}.weo.gdp_growth');
  map('reg_infl', 4, 'Neighbourhood: inflation, y/y', 'CPI region', 'europe', 'region', '{}.cpi@yoy', '{}.weo.inflation');
  map('reg_growth', 4, 'Neighbourhood: GDP growth, y/y', 'GDP region', 'europe', 'region', '{}.gdp@yoy', '{}.weo.gdp_growth');
  map('n_gdp', 7, 'EU regions: GDP per person, EU = 100', 'EU GDP/p', 'nuts2', 'europe', '{}.gdp_pc');
  map('n_growth', 4, 'EU regions: real GDP growth', 'EU growth', 'nuts2', 'europe', '{}.gdp@chg');
  map('n_unemp', 4, 'EU regions: unemployment', 'EU jobless', 'nuts2', 'europe', '{}.unemp');
  map('r_gdp', 5, 'Neighbourhood: GDP per person, EU = 100', 'GDP/p', 'nuts2', 'region', '{}.gdp_pc');
  map('hr_gdp_pc', 6, 'Croatia: GDP per person, EU = 100', 'HR GDP/p', 'croatia', 'croatia', '{}.gdp_pc');
  map('hr_growth', 4, 'Croatia: nominal GDP growth', 'HR growth', 'croatia', 'croatia', '{}.gdp_eur@chg');
  map('hr_jobs', 4, 'Croatia: employment, y/y', 'HR jobs', 'croatia', 'croatia', '{}.employment@chg');
  return list;
})();
