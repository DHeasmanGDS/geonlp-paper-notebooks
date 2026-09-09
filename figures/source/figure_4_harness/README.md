# Figure 4 render harness

Reproduces Figure 4 (porphyry co-occurrence network) at publication resolution from the
companion web application's PUBLIC API, using the same vis-network 9.1.9 build, options block,
colours and sizing formulas as geo_nlp_portal/static/js/network-graph.js.

    npm install puppeteer-core@23      # once; uses the installed Chrome, no Chromium download
    node render.js 3 Figure_4.png      # deviceScaleFactor 3 -> 3720 x 3390 px

fig4_graph.json was pulled 2026-09-03 from
https://app.terra-datasystems.com/api/network/expand (snapshot pin 2026-05-18) and replays the
exact sequence the original screenshot was made with: root porphyry at top_n=6 order=pmi, then
one click-expansion each of monzonite, epithermal, diorite, granodiorite, molybdenite and age at
top_n=10 order=count. That count/10 expansion was the JS default before commit 8108f4b
(2026-08-15); see the manifest for why that matters to the caption.

The root is rendered SELECTED (network.selectNodes), which is what makes it light blue: that is
vis-network's default selection highlight, not a configured colour. layout.randomSeed = 314159
was chosen from six candidates as the one that places the intrusive-lithology cluster to the
left, as the caption describes.
