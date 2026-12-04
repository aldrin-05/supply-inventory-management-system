# Inventory Management Supply

A university supply office prototype based on Group 8’s supply request and inventory design. Departments request supplies, a supervisor reviews each request, and supply staff record the physical handover.

[Open the private demo](https://supplydesk-group-eight-uni.luckyacorn32.chatgpt.site/)

## Local PostgreSQL on Windows

Use Python 3.12 (64-bit) on Windows. From the repository root in PowerShell, run the following once.

```powershell
py -3.12 -m venv ..\.venv
..\.venv\Scripts\python -m pip install -r server/requirements.txt
```

Double-click **Start SupplyDesk.cmd** and open [the local app](http://127.0.0.1:8080). Look for **PostgreSQL · Refresh**. Use this button to load changes from another browser. Both services listen only on this computer. If the app is already running, just open the link.

The launcher starts PostgreSQL on port 55432 and a Flask API served by Waitress on port 8080. It creates a dedicated cluster and random password in the sibling folder `../supplydesk-data/`. Keep this folder private and outside Git. The API seeds synthetic records once and stores the workspace in one versioned JSONB row in the `supplydesk` table. Each write locks the row and checks the revision and business rules before committing. This simple design serializes writes and is intended for small demos.

Close the launcher or press Ctrl+C to stop the web app. To stop the database too, run `..\.venv\Scripts\python server/local.py --stop-db`. Restarting preserves records. To test transactions while PostgreSQL is running, run `..\.venv\Scripts\python server/test_db.py`. The test creates and removes an isolated schema.

This mode has no user authentication or automatic backups. Anyone on the machine who can access the app can switch roles. Use synthetic data only. Browser records are never imported or overwritten. The hosted demo and standalone file use separate browser storage.

## Standalone browser demo

Download the repository ZIP and extract it, or clone the repository. Open `dist/index.html` in a modern browser with local storage enabled. The file includes all styles and scripts. No package installation is required.

If your browser blocks storage for local files, run the following from the repository root with Python 3, then open [localhost](http://localhost:8000).

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

## Try a request

1. Choose **Requester** under **Demo role**. Select **New request**, request one ream of Bond paper A4, and enter a reason. Note the request ID.
2. Switch to **Supervisor**, open that ID in **Requests**, and approve it with a reason. The stock balance stays unchanged.
3. Switch to **Supply staff**, open the approved request, type `SUP-001` or use a scanner that enters text, and confirm handover. Every code and balance must pass before the release is saved.
4. Check **Stock movements** for the issue and **Audit trail** for the decision and release. In **Inventory**, use **Manage** to post receipts or adjustments and change minimum stock levels.
5. Switch to **Management** to review alerts and export **Reports** as CSV. Forecasts use simple exponential smoothing over four completed weeks of issues. Weeks without issues count as zero.

## Repository layout

| Path | Purpose |
| --- | --- |
| `server/` | Local PostgreSQL launcher, API, seed data, dependencies and integration test |
| `src/index.html` | Page layout, navigation and form dialog |
| `src/styles.css` | Desktop and mobile styling |
| `src/app.js` | Sample data, screens, transactions, storage and reports |
| `scripts/build.mjs` | Combines the three source files into one HTML file |
| `dist/index.html` | Generated standalone app for distribution and hosting |
| `tests/workflow.test.mjs` | Workflow tests using simulated browser controls |
| `.openai/hosting.json` | Sites configuration pointing to `dist` |

## Change and verify the app

Edit the files in `src`. To preview changes directly, serve `src` instead of `dist` in the Python command above. With Node.js 22 or later, run the following from the repository root.

```sh
node scripts/build.mjs
node scripts/build.mjs --check
node --test
```

Commit the regenerated `dist/index.html` alongside the source changes. Publishing to Sites is a separate step from pushing to GitHub.

## Browser-only demo data and limits

Use synthetic data only. The role selector simulates permissions, and the requester represents the Registrar. There is no authentication, shared database, camera scanner or email service. Records stay in the current browser profile and origin. The audit trail is editable through browser storage, and CSV reports are not backups.

To reset the demo, remove only the `supplydesk1` local storage entry for the app in browser developer tools and reload. This permanently discards local changes and restores the sample records.
