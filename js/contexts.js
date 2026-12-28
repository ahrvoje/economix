'use strict';
/* A context gives each group of cards a share of the wall, in percent, and single cards a factor for their size.
   It cannot add or hide a card. A group without a share gets 1. */
economix.contexts = [
  { key: '1', name: 'macro', cards: {}, groups: { trio: 17, commodities: 8, inflation: 13.5, cb: 13.5, rates: 10.5, activity: 10, fx: 6, calendar: 6, credit: 3, forecast: 4.5, region: 4, supply: 4, risk: 2.7, public: 1.4, geo: 1.4, equity: 2.2, maps: 1.3 } },
  { key: '2', name: 'equities', cards: {}, groups: { equity: 52, risk: 7, trio: 7, commodities: 5, rates: 6, fx: 5, cb: 3.5, calendar: 3, inflation: 3, activity: 2.5, credit: 2, supply: 1.5, geo: 2, region: 1, forecast: 1.5, public: 0.7, maps: 1 } },
  { key: '3', name: 'calendar', cards: { events: 1.6 }, groups: { calendar: 58, trio: 8, commodities: 4, cb: 7, inflation: 5, rates: 5, activity: 4, fx: 2, forecast: 2, risk: 1.5, credit: 1, region: 1.5, supply: 0.8, public: 0.6, geo: 0.6, equity: 1.5, maps: 0.8 } },
  { key: '4', name: 'maps', cards: {}, groups: { maps: 60, trio: 8, region: 4, forecast: 4, commodities: 4, cb: 3, activity: 4, inflation: 3, rates: 3, geo: 2, risk: 1.5, fx: 1.5, public: 1, calendar: 1.5, credit: 0.8, supply: 0.8, equity: 1.2 } },
  ...[...'567890'].map(key => ({ key, name: '–' })),
];
