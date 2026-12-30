# economix

economix is a macroeconomic and markets dashboard: one dense wall of live plots, in the manner of a Bloomberg terminal.
It covers macroeconomic data, money markets, bonds, credit, equities, currencies, commodities, energy, trends, forecasts, risks and the economic calendar.
Its purpose is a fast, trained sense of the world economy: what moves, where pressure builds, what central banks worry about, and what comes next.
It is a daily macroeconomic overview. It is not a real-time or day-trading system.

**Status, 2026-12-28.** The dashboard, collector and snapshot history are in place. Open [index.html](index.html) from disk. Run `update.cmd` once a day for a new snapshot. The open page checks for updates each minute. [SOURCE.md](SOURCE.md) lists the checked sources and gaps.

How to read this file:

- Text with no mark is a requirement from the owner. Do not change it without the owner's agreement.
- **[A]** marks an assumption by an agent. Use it as the default. Replace it if the owner decides differently.
- Section 10 lists what is still open. Do not decide it silently in code.

## 1. First design principle: morphable

**Data and layout can each change without a change to the other.** Cards can be added, removed or changed in form, and all stored data stays in use with no reformatting and no migration.

Three parts make this possible:

| Part | Knows | Never contains |
|---|---|---|
| **Data** (snapshot files) | Series, their values and their meaning | Cards, contexts, sizes, colours, plot forms |
| **Controller** | Both sides, and how to map one to the other | Data values, drawing code |
| **Layout** (cards, contexts, plot forms) | Which series it needs, and how to show them | File names, file structure, field names |

The controller is the only code that reads snapshot files. It gives each card the same standard form of data, whatever the format of the file.

| Files | Part | Content |
|---|---|---|
| `collector/catalogue/` | Data | The list of all collected series, forecasts and calendar links |
| `collector/sources/` | Data | One adapter for each source. The file name is the source ID in SOURCE.md |
| `collector/collect.py`, `snapshot.py`, `periods.py` | Data | The daily run, the snapshot files, the time scales |
| `data/` | Data | Snapshots and their list |
| `js/controller.js` | Controller | Reads snapshots; calculates changes, spreads and estimates |
| `js/rules.js` | Controller | What is good and bad for each series |
| `js/cards.js` | Layout | The registry of cards |
| `js/contexts.js` | Layout | Weights for each context |
| `js/forms.js` | Layout | Plot forms: line, bar, curve, table, quotes, range, map, calendar, events, news |
| `js/layout.js`, `js/wall.js`, `js/bar.js` | Layout | Division of the area; zoom, dates, tooltip, blink; status bar and shortcuts |
| `js/sources.js`, `tools/sources.py` | Layout and export | The source register for each element. Both use the same references from the forms and controller |
| `js/shapes.js` | Layout | Map outlines, made by `tools/shapes.py` |
| `css/style.css` | Layout | All colours |
| `tests/` | All | One test for each contract in section 7 and each check in section 9 |

A card names what it shows with a short text, for example `us.cpi@yoy`, `it.y10@spread:de.y10` or `eq.us.sp500@move~1w`. The part before `@` is the series ID. The part after it tells the controller what to calculate. `~1w` fixes the interval between points. The table `SHOW` in `js/controller.js` lists all calculations.

**[A]** Rules that follow from this principle:

- **Store values as published. Calculate in the controller.** Year-on-year change, spreads, ratios and rebased indices are not stored. A card can then change its form with no new data.
- **A series ID is permanent.** Never use it again for a different series. If the definition, base year or unit changes, create a new ID.
- **Data describes itself.** Each snapshot contains the name, unit, frequency, region and source of each series, so an old file is readable without the current code.
- **The format only grows.** Add fields, but never rename them, remove them or change their meaning. The controller ignores unknown fields and accepts missing ones.
- **Each snapshot has a format number.** Increase it only if a break is unavoidable. The controller then keeps a reader for each old format. Never rewrite old snapshots.
- **The list of collected series is independent of the cards.** If a card is removed, its data collection continues.
- **A card without data stays in place** and shows "no data". This occurs when a new card shows a date before its series was collected.

This principle has limits. It cannot show data that was not collected, or detail that was not stored. Do not build a general framework for imagined cases: three clear parts and these rules are enough.

## 2. Product character

The reader is a finance professional who looks at the wall many times each day. Design for that reader.

- **Density is a feature.** Fill the full page area with an overwhelming amount of data. This is intended, so do not make the page calmer. Do not add hero numbers, decorative space, onboarding text or explanations of basic terms.
- **Glance first, detail second.** The reader must see the state of the world in seconds, then zoom in for exact values.
- **Breadth matters.** A small plot of a minor series has value because it is always there. Do not remove cards to make the page cleaner.
- **Recognition comes from habit.** A card keeps its identity (title, colours, plot form) at each size and in each context. The same context and viewport always give the same layout.
- **Show motives, not only numbers.** Put related signals together: inflation with its drivers, policy rates with market-implied paths, forecasts with outcomes.
- **Group, do not scatter.** Plots come in groups with a clear meaning, see section 3.

## 3. Page and layout

- Use pure HTML and JavaScript, with CSS. **[A]** No framework, chart library or build step.
- The page works without an HTTP server. The reader opens the HTML file directly from disk.
- Use only classic scripts, loaded with `<script src>`. Chrome and Edge block JavaScript modules (`type="module"`, `import`) and `fetch` of local files on a page opened from disk.
- Draw plots in a vector format. **[A]** Use inline SVG.
- Show tens of cards with plots and data. The number of cards, plots and series is not fixed. It can go up or down at any time, so no code or layout may depend on a specific number.
- Make the layout dynamic and fully interactive. Cards change size and position by context.
- Cards must work at very different sizes. At the smallest size, the reader judges a card by colour alone.
- Desktop and tablet share one layout. Mobile has its own layout.

### Groups of plots

- The top bar reads **Economics**. The tab icon reads **2%**. The horizontal key and area borders share the same colours. Keep inflation in red, commodities in yellow, equities in blue and rates and credit in magenta.
- Keep each economic area together. Put the commodity table, energy, precious metals and world food indices in one area. Keep yield curves in one row with yield histories directly below. Align the same economies in both rows.
- Name the measure in the card title. Show the unit and basis. Keep the sources of each element accessible from **Sources** and reproducible from [SOURCE.md](SOURCE.md).
- Read calendars down each column. Put the latest completed release first and the next upcoming release first.

- A plot usually shows four related series. Use more lines when the comparison needs a complete group. Do not show series one by one. This is true for all subjects, also for currencies.
- The first four lines are red, blue, yellow and magenta, in this order. Use contrasting colours for additional lines. **[A]** Lines five to seven are white, green and cyan.
- Inflation, yield and policy rate form a trio: three plots side by side for the same economies. The trios are next to each other. The reader can thus compare quickly in both directions: the three subjects of one group of economies, and one subject between the groups.
- Commodities cover three regions (US, EU, Asia) and three categories (food, raw materials, energy). Energy means oil, electricity and gas.
- **[A]** A plot has fewer than four series only if no fourth one belongs to the group. The small plots of the calendar show one event each.
- **[A]** The same economy has the same colour in all plots of a trio, and in all plots with the same group of economies.
- **[A]** The trios and the commodities each form a block with fixed columns, so that the plots of one subject are exactly above each other. All other groups divide their area freely.
- **[A]** If the series have different units, as currencies do, the lines show the change in % since the start of the plot. The real values stand at the ends of the lines.
- **[A]** A plot has no legend. The name, the last value, the next estimate and the change of each line stand at its end, with as much detail as fits. The full details are in the tooltip and at level 3.
- Include all values in the vertical range of a plot, including extreme observations and visible estimates.
- Align the time axis down each column of plots. The same date has the same horizontal position in every row.

### Visual style

- The background is black.
- Green, red and yellow elements dominate.
- Text is eggshell.
- Cards have clearly different sizes in each context. Do not use a uniform grid.

**[A]** Colours and their meaning:

| Colour | Value | Meaning |
|---|---|---|
| Black | `#000000` | Background |
| Eggshell | `#F0EAD6` | Text and neutral lines |
| Green | `#00C853` | Favourable. For a series with no good or bad direction, such as a currency pair: rise. In a plot: line 6 |
| Red | `#FF3B30` | Unfavourable. For a series with no good or bad direction: fall. In a plot: line 1 |
| Blue | `#3D7DFF` | In a plot: line 2. Frame of a card that shows a past date |
| Yellow | `#FFD600` | Neutral, near a limit, or needs attention. In a plot: line 3 |
| Magenta | `#FF70E0` | In a plot: line 4 |
| White | `#FFFFFF` | Pointer and line 5 |
| Cyan | `#00E5FF` | Line 7 |
| Grey | `#808080` | Stale or missing data, grid lines |

- The line colours identify series. They do not mean good or bad.
- **[A]** The colours of good and bad stay in tables, lists, maps, the smallest cards, and in the change at the end of each line.
- **[A]** A thin green line in a plot is the target, for example 2% inflation. A thin eggshell line is zero.
- **[A]** Define all colours once, in `css/style.css`. Use no other colours without the owner's agreement.
- A dashed series is an estimate. A thin vertical white dashed line marks the observation under the pointer. Give its period and value in the hover label, including on small plots in tables.

### Values in tables

In a table by category, such as country or sector, show the last known value as normal text, then the best estimate of the next value in brackets: `3.5% (4.2%)`. The estimate comes from a poll or another method.

- **[A]** Both values have the same basis, for example year on year. The estimate is for the next release of the same series.
- **[A]** If there are several estimates, use the first that exists: poll or consensus, official projection, market-implied value, own calculation. Level 3 shows the method and its date.
- **[A]** If there is no estimate, show only the last value. When the actual value is published, it replaces the last value, and the brackets show the estimate for the next release.
- **[A]** Brackets always mean an estimate. Show a negative value with a minus sign, never with brackets as in accounting: `-0.3% (-0.1%)`.
- **[A]** One function in the controller makes this text, so all tables use the same form.

### Estimates in plots

A plot shows the next estimate with a dashed line from the last known point to the estimate, at the correct position on the time axis.

- **[A]** The correct position is the period that the value describes, not its release date. An estimate of November inflation is at November, although it is published in December.
- **[A]** The plot and the table use the same estimate, from the same controller function. If there are estimates for more periods, the dashed line continues through them.
- **[A]** The time axis extends to the right as far as the estimates need. For fixed history windows, limit the extension to one quarter. Keep the full set of estimates in the source register.
- **[A]** A series that uses the last value, such as a policy rate, can also continue with estimates for longer periods. Each one stands at the end of its period. A series that uses an average or a sum shows only estimates for periods of its own length.
- **[A]** The dashed line is visible from level 1.

### Zoom, time and updates

The wall works like a large map viewer:

- When zoomed out, all cards fit on the screen and the page is static. It does not scroll or pan. This is also true on mobile.
- The mouse wheel zooms the entire wall at the pointer position. On touch screens, a pinch does the same.
- Keep the area under the pointer in view while it fits, then its group and card. Reposition it smoothly, even when the fingers move to start a new gesture.
- On touch screens, slide one finger to track plot values. Put the label above and to the left of the finger when space permits. Use two fingers to pan and pinch. Double-tap to reset the zoom.
- Panning is possible only when the wall is zoomed in.
- `Esc` resets the zoom.
- **[A]** The status bar stays fixed and does not zoom.
- Let a pinch zoom past the width and height of the screen so tables can show their plots and charts can show full detail.
- **[A]** On desktop, wheel and keyboard zoom stop when the card fits the wall. A map can grow six times more, because it has its own small parts.

Each plot uses the natural time scale of its data. One plot point is the natural interval of the data, but never less than one day: one day for daily data, one month for monthly data.

- The reader cannot change the time scale for now. Do not add keys or controls for it.
- **[A]** Each plot shows the interval of its points, for example `1m`.
- **[A]** The lines of one plot share one interval: the longest natural interval of its series. An exception is quarterly data beside monthly data: the plot is then monthly.
- Show two years of commodity prices and four years of government yields. **[A]** Use monthly points for both. Industrial electricity and gas tariffs use the latest published half of each year. Keep all three plots of each inflation, yield and policy trio on the same four-year history. A yield curve still uses maturities and actual observation dates.
- When a central bank watchlist has enough space, show recent data and the next available estimate on the left and published history on the right. **[A]** Use one year and up to eight years.
- **[A]** Shortcut keys do nothing while the reader types in an input field, for example the date.

The reader can go back in time:

- The reader can select a date, and the wall shows the data of that date.
- The reader can also select a date for one card. That card then differs from the rest of the wall.
- If a day has several updates, the reader can select one of them.
- **[A]** The default is the latest update. A date without a time means the last update of that day. If that day has no update, use the last one before it and show its true date.
- **[A]** A card date stays when the wall date changes. One action returns the wall and all cards to the latest update.
- **[A]** The status bar has one date control. A click on a card selects the card, and the control then belongs to it. Without a selected card, the control belongs to the wall. `Esc` ends the selection.
- **[A]** A past date changes the data, not the layout. The page uses the current cards and the current contexts.

The open page updates itself:

- The page checks for a new update. If there is one, it changes only the elements with new data. It does not reload the page or draw unchanged cards again.
- A changed element blinks, as on a Bloomberg terminal.
- **[A]** The check loads `index.js` again each minute, with a new `<script>` element that is removed after it loads. If the list has a new snapshot, the page loads that file.
- **[A]** The controller compares the old and new data of each card. The card draws again only if they differ.
- **[A]** The blink is one short flash of the changed value, or of the full tile at level 0. Its colour comes from the controller and has the same meaning as all other colours.
- **[A]** Only a changed value blinks. A new retrieval time or source status changes the card without a blink.
- **[A]** If the browser tab is hidden, the blink waits until the reader returns.
- **[A]** An update does not change zoom, context or selected dates. A wall or card on a past date stays there, and the status bar shows that a new update exists.

### Level of detail

**[A]** The pixel size of a card on the screen, after zoom, selects its level of detail. The context never selects it directly.

| Level | Content |
|---|---|
| 0 | Colour tile, thin black history line where data and space permit, short label if it fits |
| 1 | Sparkline, last value, change |
| 2 | Plot with axes, several series, next event |
| 3 | Full detail: history, forecast, events, sources, data age |

**[A]** Level 0 is below 60 × 32 pixels, level 1 below 156 × 86, level 2 below 560 × 300. One function in `js/forms.js` decides it.

### Status bar

A bar at the bottom of the page shows:

- `Copyright Hrvoje Abraham, ahrvoje@gmail.com`
- The context shortcuts `1 2 3 4 5 6 7 8 9 0`. Each one works as a key and as a clickable element.
- **[A]** `Esc`, to reset the zoom. It is also clickable.
- **[A]** The wall date and its control, and a sign when a new update exists.

Hide the shortcut row on phones at any screen width. Use its space for the wall. **[A]** Use touch input without hover or a fine pointer as the signal to hide the row. Otherwise list all shortcuts with short labels, for example `1 macro`, and highlight the active context. If space is limited, show only the keys.

## 4. Contexts

**All contexts show the same cards.** A context changes only their size and position, to make its subject easy to see and judge.

| Key | Context | Large cards |
|---|---|---|
| 1 | Macroeconomics | Trios of inflation, yield and policy rate; inflationary pressure, central banks, rate estimates, yield curves, forward rates, commodities |
| 2 | Equities | By geography and by industry: AI; CPU, GPU and memory; games and graphics; enterprise data and software (SAP, IBM); automotive; aerospace, mobility and engines; energy; food |
| 3 | Economic calendar | Events, each with its plot |
| 4 | Maps | Main economic drivers at several scales: globe, continental regions, EU, Croatia |
| 5–9, 0 | Placeholder | None yet |

The owner is still planning contexts 5–9 and 0. Show them in the status bar as placeholders and do not invent content for them. **[A]** A placeholder looks inactive, and its key or click does nothing.

## 5. Coverage

### Topics

The wall covers all these topics. **[A]** The examples are a start, not a full list. The topics "Economic activity" and "Public finance" are additions by an agent.

| Topic | Examples |
|---|---|
| Inflation | Headline, core, services and food inflation, producer prices, wages, inflation expectations |
| Central banks | Policy rates, expected rate path, balance sheets, own projections, meetings and statements |
| Money markets | €STR, SOFR, EURIBOR, treasury bills, repo rates, forward rates, bank liquidity |
| Bonds | Government yields and curves, real yields, break-even inflation, spreads to Germany, auctions |
| Credit | Corporate bond spreads, bank lending and loan rates, lending surveys, credit ratings |
| Equities | See context 4 in section 4; also valuation and volatility |
| Currencies | Major pairs, currencies of the region, trade-weighted and real rates, interest rate differences, foreign reserves |
| Commodities | Food and raw materials for the US, the EU and Asia: agriculture, industrial and precious metals, fertilisers; also freight rates |
| Energy | Oil, gas and electricity for the US, the EU and Asia; also coal, carbon permits, storage levels |
| Forecasts | IMF, European Commission, OECD and central bank projections, nowcasts, market-implied values, past forecasts against outcomes |
| Risks | Volatility and financial stress indices, recession signals, geopolitical and policy uncertainty, supply chain pressure, market positioning |
| Economic activity | GDP, industrial output, retail sales, business and consumer surveys, jobs, housing, trade, tourism |
| Public finance | Deficit, debt, interest cost, bond issuance |
| Geostrategy | Conflicts, sanctions and export controls, tariffs, traffic through straits and canals, military spending, critical minerals, chips, energy dependence, foreign holders of US debt, gold reserves, elections |

- A topic is not a context. Topics without a context of their own are on the wall in all contexts, with their default size.
- **[A]** Free data can be limited for some items, for example credit default swaps, purchasing manager indices (PMI), EURIBOR and the consensus for calendar events. Look for a free substitute, such as a survey by the European Commission in place of a PMI. If there is none, record the gap.

### Regions

- North America: US, Canada, Mexico. The US gets the most depth.
- EU
- Non-EU Europe
- Asia, including the Middle East
- Australia and Oceania
- South America
- Africa
- Croatia
- Croatia and its neighbours include Croatia, Slovenia, Hungary, Italy, Serbia, Bosnia and Herzegovina and Montenegro.
- Ex-Yugoslavia includes all six former republics. Keep Kosovo separate in the wider regional table.
- **[A]** For Central Europe, compare the Visegrád Four and Romania. Use the same country order across subjects. Omit a country only if there is no comparable instrument or series.
- The ring around ex-Yugoslavia: Italy, Austria, Hungary and others. **[A]** The others are Romania, Bulgaria, Greece and Albania.

Croatia and its neighbourhood get more depth than their share of the world economy would suggest.
Do not show details about Croatia that do not support a strategic overview, such as net migration, population change or tourist nights.

Regions overlap: Croatia is in the EU, the euro area and ex-Yugoslavia. A country can belong to many regions, and membership can change with time.

## 6. Data

The page and daily update work locally. GitHub Actions also supports a weekly update on Sunday afternoon. Keep the data private until the owner approves redistribution.

**[A]** Data is stored in `data/` in this repo folder, and the page reads it with relative paths. The full folder can then move to another location without a change.

Requirements:

- **Many reliable, redundant sources.** This is a central aspect of the project, not a later improvement.
- **Constant daily update.** An agent retrieves or scrapes the data once a day, at times when new data is expected. Few series, if any, need more than one update a day.
- **Static files only.** All data, with its full history of updates, is static files in the data folder.
- **Few files.** One file for each update.
- **Small data.** 100 points for each of the scales 1d, 1w, 1m, 1q and 1y. Do not store long daily histories.
- **Free public sources only.** Do not use paid data. Do not add real-time or high-frequency feeds.
- **Continuous discovery of new sources.**
- **Effective selection.** Coverage is very wide, so choose series that support a strategic overview.
- **[A]** The file has all five scales, although a plot shows only the natural one. The tables of price changes need the others, and the page can change again without new data.

Defaults:

- **[A]** The daily agent runs a collector, written in Python, that gets the data and writes the files. The page reads only those files and never calls a source.
- **[A]** The data files are JavaScript files that the page loads with `<script>`. This works on a page opened from disk (see section 3). A test in Chrome, Edge and Firefox on 2026-12-27 also showed that such a page sees a changed file when it loads the script again.
- **[A]** The release calendar sets the retrieval times. If expected data is not there, record that and try again at the next run.
- **[A]** Each important series has at least two independent sources. Two sites that republish one agency's number protect against an outage, but they do not confirm the number.
- **[A]** If sources disagree beyond a tolerance, keep both values and show the conflict. Do not average them.
- **[A]** If one source fails, the others continue. The new snapshot copies the last good data of the failed series, with its original retrieval time, and the page shows its age.
- **[A]** Store times in UTC. Show them in Europe/Zagreb time.
- **[A]** Write a temporary file, then rename it, so that the page never sees half a file.
- Do not put API keys in this repo, in the data folder or in the page.

### Snapshots

The dashboard must be able to show any past update, and more than one update a day is possible.

The first successful update in each calendar quarter writes a complete snapshot. Later updates store changes from that full snapshot. **[A]** Use Europe/Zagreb to determine the quarter.

| File | Content | Rule |
|---|---|---|
| `data/snapshots/2026-12-27T170000Z.js` | Full snapshot or changes from a named quarterly base (UTC filenames) | Written once, never changed or deleted |
| `data/index.js` | List of snapshots, for the date control and the update check | Built from the file names, written last |

To show a date, the controller loads at most two files. No update depends on an earlier differential. Damage to a full snapshot affects every update that uses it. Keep the original full files. A reconstructed snapshot holds only what was known at that time.

**[A]** A snapshot contains:

- **Header:** format number, time of the update, result of each source.
- **Time axes:** one list of 100 dates for each scale. All series share them, so values align and dates are not repeated.
- **Series:** by ID, each with its description and its values for each scale. An empty value (`null`) means that no value exists for that date.
- **Forecasts:** by ID, each with its author, the date on which it was made, and its target dates and values. They are separate because they can lie after the end of the time axes.
- **Events:** the economic calendar, past and future.
- **News:** official headlines, for example of central banks: time, source, title and address.
- **Geo:** the names of the countries and regions in the snapshot.

**The scales** are the distance between points, not the length of a window:

| Scale | 100 points cover approximately |
|---|---|
| 1d | 5 months (weekdays only) |
| 1w | 2 years |
| 1m | 8 years |
| 1q | 25 years |
| 1y | 100 years, or as far as data exists |

- **[A]** A series has no scale finer than its own frequency. Monthly inflation has only 1m, 1q and 1y.
- **[A]** The description of each series states how to make a coarser point: last value, average or sum. A price uses the last value, and a flow such as a trade balance uses the sum.
- **[A]** The current, incomplete period is stored only for series that use the last value. An incomplete sum or average misleads. An average can miss up to a third of its parts, because some months are never published (US consumer prices, October 2025). A sum cannot.
- A year-on-year change uses the first points as its base. On the 1m scale, 88 of 100 points remain.
- A yield curve is a set of series, one for each maturity. A map is a set of series, one for each region. The controller assembles both.

Snapshots start with the first update. **[A]** The page offers no earlier dates. The scales still show the history before that date, in the form known at the update.

### Sources

[SOURCE.md](SOURCE.md) is the maintained list of data sources and one of the most important parts of the project. The data is a reflection of it. Read it before any work on data, and keep it correct. Do not list sources in other files.

## 7. Contracts

These rules join separate parts of the system. Enforce them by structure, so that a local change cannot break them. A comment or a convention is not enough. The tests in `tests/` check each rule.

1. **One registry defines the cards.** Layout, contexts, search and tests derive from it. No other file contains a list of cards.
2. **A context contains only weights for size and position.** It cannot add or hide a card. A card with no weight gets a default weight and stays visible.
3. **One table defines all shortcuts:** contexts and `Esc`. Key handling and the status bar both derive from it, so a shortcut cannot exist without its entry in the status bar.
4. **One catalogue defines the series for the collector:** ID, unit, frequency, region, sources and aggregation. The collector copies this description into each snapshot. The page reads the snapshot, never the catalogue.
   The catalogue names a source only by its ID in SOURCE.md. The collector stops with an error if an ID is not there or is not `active` or `failed`.
5. **The collector validates a snapshot before it writes it.** Bad data for a series never replaces good data.
6. **One function in the controller maps a value to a colour.** The polarity of each series is defined there once. Cards do not choose their own status colours.
7. **Cards get data only from the controller, bound to one snapshot.** A card thus cannot mix dates or read a file directly.
8. **A snapshot cannot be overwritten.** The rename operation fails if the file exists.
9. **A test loads the oldest snapshot of each format with the current page.** This proves that old data still works after each change.

## 8. Honest data

- Never put invented numbers in the dashboard. If a test needs synthetic data, keep it out of the data folder and label it on the screen.
- Make forecasts, estimates and market-implied values look different from published data.
- Make stale, missing and conflicting data visible at all sizes, also at level 0. A dead feed must not look like a calm market.
- Colour shows meaning, not only direction. Higher inflation and a higher equity index are not the same kind of "up". Some readers cannot separate red from green, so also show a sign, an arrow or the value where the size permits.
- State the basis of each number: year on year or month on month, seasonally adjusted or not, nominal or real, currency, price index or total return.
- A card that shows a past date must look different from a current card at all sizes. Calculate its data age, colours and next events from the selected time, not from now.
- For calendar events, keep actual, consensus, previous and revised values. The surprise is actual minus consensus.
- Croatia uses the euro from 2023-01-01, at 7.53450 HRK for 1 EUR. It has no separate policy rate after that date. Bulgaria uses the euro from 2026-01-01.

## 9. How to work here

- State your assumptions. If a request has more than one meaning, show the meanings and ask.
- Write the minimum code that solves the problem. Add no speculative options or abstractions.
- Change only what the task needs. Report unrelated problems, but do not fix them.
- Run Python as `py`, the latest installed version.
- Give each process, network call and wait a hard time limit.
- Write text in Simplified Technical English: short sentences, active voice, one meaning for each word.
- Other AI models will verify your work independently. Say what you tested and what you did not test.

| Command | Result |
|---|---|
| `py -m collector.collect` or `update.cmd` | One update: a new snapshot in `data/` |
| `py -m collector.collect --out <folder>` | The same, in another folder. Use this for experiments |
| `py -m collector.check <module> [--only <id>]` | Fetches one catalogue module, compares its sources, writes nothing |
| `py -m collector.check --events <source>` | Shows the calendar and the headlines of one source |
| `py -m tests.run [part of a name]` | All tests in parallel, in real browsers |
| `py tools/shapes.py <folder>` | Makes `js/shapes.js` again from the original map files |

The collector uses `requests`, `openpyxl`, `xlrd`, `pandas` and `pypdf`. On Windows it also uses `tzdata` for time zones. The tests use `playwright`, Chrome and Edge.

Before you say that a page change is complete, open it from disk (`file://`) in a real browser and check it:

- All contexts show the same set of cards.
- The shortcut row stays hidden on touch-only devices and visible in a narrow desktop window. A key and a click on its entry give the same result.
- Each plot uses the natural interval of its data: daily, weekly, monthly, quarterly and yearly data all work.
- Cards fill the area, with no overlap and no clipped text, at desktop, tablet and mobile sizes.
- When zoomed out, all cards are on the screen and the page does not scroll or pan.
- Zoom keeps the point below the pointer in place, and `Esc` restores the full wall.
- A past wall date and a past card date show the data of the selected snapshot.
- A card that asks for an unknown series shows "no data" and does not break the page.
- When a new snapshot arrives, only the changed cards draw again and blink. Zoom, context and selected dates stay the same.
- The smallest cards are readable by colour.
- The console shows no errors.

Before you say that a source works, follow the maintenance rules in SOURCE.md.

## 10. Open questions for the owner

There are no open questions now. Add new ones here. When the owner answers a question, move the answer to the correct section and delete the question.
