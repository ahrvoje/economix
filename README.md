# economix
Economy overview dashboard

[![Economix macro view with inflation, yields, policy rates, commodities and global markets](docs/dashboard.png)](docs/dashboard.png)

## Browse the wall

Open `index.html` from disk. Press **Ctrl+F** to search chart titles, series labels and table entries. Use **↑** and **↓** to choose a result. Press **Enter** or tap the result to fit that card on screen. **Esc** clears a focused search. Outside search, **Esc** restores the whole wall.

Use the wheel or pinch with two fingers to zoom. The wall keeps the area under the pointer in view while it fits, then its group and card. Drag with the mouse or move two fingers together to pan. You can pan and pinch at the same time.

Slide one finger across a plot to track its values with the white line. The label appears above and to the left of your finger where space permits. Keep pinching out after a card fills the screen to see plots inside tables and full chart details. Double-tap to restore the full wall. On touch-only devices the wall uses the space of the shortcut row. The shortcuts still work with a keyboard.

**Page Up** and **Page Down** zoom in and out at the centre. The arrows pan by 15% of the view. Hold **Ctrl** to move by 75%.

## Sunday update

Push the project, including `data/` and `.github/workflows/weekly.yml`, to the default branch of a private GitHub repository. Check the data use limits in [SOURCE.md](SOURCE.md) before uploading. The workflow does not publish a website.

Enable GitHub Actions and allow the workflow to push data commits to the default branch. Branch protection can block the push. In **Actions → Weekly Economix update**, choose **Run workflow** to test it. The schedule requests Sunday at 15:17 Europe/Zagreb, including summer time. GitHub can delay the start.

The Python job checks out the latest update and its base, runs the collector, verifies the result and commits only the new file and date index. It does not need an API key. The collector still contacts publishers. Pull the data commits before you run local updates on the same branch.

For optional read-only Codex review, add `OPENAI_API_KEY` under **Settings → Secrets and variables → Actions**. When a source's failed request count increases, the run summary lists the counts. With the key, Codex can inspect collector code and report likely causes. Its checkout excludes the snapshots. API usage is billed separately.

## Snapshot history

The first successful update of January–March, April–June, July–September and October–December stores all dashboard data. Other updates refer directly to a full file from that quarter. New files contain gzip-compressed JSON encoded as Base64 so the page can load them from disk. Keep each base with its dependent updates. Git records changes to the dashboard code separately.
