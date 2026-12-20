import { build } from "esbuild";
import { createRequire } from "node:module";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import test from "node:test";
import assert from "node:assert/strict";

test("Start targets the workspace and the footer provides expandable FAQs", async () => {
  const bundle = await build({
    entryPoints:["src/App.jsx"], bundle:true, platform:"node", format:"cjs", write:false,
    packages:"external",
    plugins:[{name:"skip-fonts", setup(b) {
      b.onResolve({filter:/^@fontsource-variable/},args=>({path:args.path,namespace:"empty"}));
      b.onLoad({filter:/.*/,namespace:"empty"},()=>({contents:""}));
    }}]
  });
  const mod = {exports:{}};
  new Function("module","require","localStorage",bundle.outputFiles[0].text)(
    mod,createRequire(import.meta.url),{getItem:()=>null});
  const html = renderToStaticMarkup(React.createElement(mod.exports.default));
  assert.match(html, /class="start" href="#workspace">Start/);
  assert.match(html, /<form id="workspace"/);
  assert.equal(html.split("<footer>")[1].match(/<summary>/g).length,4);
  assert.match(html, /Developed by <strong>Taimoor<\/strong>, <strong>Meerab<\/strong>, and <strong>Adeenah<\/strong> with ❤️ for 🌍/);
});
