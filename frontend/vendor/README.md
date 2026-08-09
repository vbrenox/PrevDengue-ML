# Vendored third-party libraries

These files are bundled locally so the dashboard works **fully offline** (no CDN,
no external requests — friendly to air-gapped demos and strict CSPs).

| File | Library | Version | License |
|------|---------|---------|---------|
| `chart.umd.js` | [Chart.js](https://www.chartjs.org/) | 4.5.1 | MIT |
| `jspdf.umd.min.js` | [jsPDF](https://github.com/parallax/jsPDF) | 2.5.2 | MIT |

Both are MIT-licensed; their copyright and license notices are retained inside
each file. To update, replace the file with the corresponding UMD build from the
library's npm package (`node_modules/<lib>/dist/...`).
