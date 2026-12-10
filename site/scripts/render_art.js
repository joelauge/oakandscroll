#!/usr/bin/env node
/* Render the generated preview art for many items at once.
   Usage: node scripts/render_art.js items.json > art.json
   items.json: [{slug,name,archetype,region,sheets,v?,cats?}, ...]  ->  {slug: "<svg…>"} */
const fs = require("fs");
const path = require("path");
const Art = require(path.join(__dirname, "..", "assets", "js", "art.js"));
const items = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const out = {};
for (const it of items) out[it.slug] = Art.svg(it, { label: "Illustrated dashboard sheet of the " + it.name + " template, filled with example figures" });
process.stdout.write(JSON.stringify(out));
