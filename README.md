# SupplyDesk

A university supply office prototype based on Group 8’s supply request and inventory design. Departments request supplies, a supervisor reviews each request, and supply staff record the physical handover.

[Open the private demo](https://supplydesk-group-eight-uni.luckyacorn32.chatgpt.site/)

## Run locally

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

## Demo data and limits

Use synthetic data only. The role selector simulates permissions, and the requester represents the Registrar. There is no authentication, shared database, camera scanner or email service. Records stay in the current browser profile and origin. The audit trail is editable through browser storage, and CSV reports are not backups.

To reset the demo, remove only the `supplydesk1` local storage entry for the app in browser developer tools and reload. This permanently discards local changes and restores the sample records.
