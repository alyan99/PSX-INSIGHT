# Using the research dashboard

Open the workspace at http://127.0.0.1:3000. The header identifies the current database on every route. Use the Theme control to follow your system or select light or dark. The selection is saved in this browser. Keyboard users can tab to Skip to content, open disclosures with Enter and inspect chart dates with the arrow keys.

## Check coverage

Inventory shows the latest stored trading session and the last import completion in Pakistan time. A successful replay can update the import time while retaining the same trading date. The private OGDC quote has a separate provider timestamp and is fetched on request.

## Screen a budget

In Screener, enter the budget and minimum shares, then choose a lookback, risk preference and fee assumptions. Each displayed company receives the full hypothetical budget independently. Read the session date and the reason for an empty result. Expand a result for its chart, fees and risk evidence. Shared-sector warnings refer to displayed companies with known classifications. News items show their publisher and update date when evidence exists; news coverage currently has no approved provider.

## Review performance

Performance lists the simulated period and metrics after fees. Expand weekly trades to see decision and execution dates and realized ranks. On a narrow screen, scroll the trade or scenario table horizontally within its frame. Forecast versions show pending, scored and unevaluable outcomes when available. The private retrospective report updates when regenerated.

## Verification

From frontend, run npm run build and npm run e2e with the seeded demo API active on port 8000. Playwright starts an isolated demo frontend on port 3108. Edge tests exercise the four routes at 360, 768 and 1440 pixels in light and dark modes. Automated axe checks cover WCAG 2 A/AA and 2.1 A/AA rules in these states. Additional workflows compare fee-adjusted scenario cells with API results and exercise filters, empty results, sector warnings, chart keyboard input and detail navigation.
