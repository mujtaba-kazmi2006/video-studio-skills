// Windows/no-Chromium hook for the paper-reel tools: make Playwright launch the installed Microsoft Edge.
//   NODE_OPTIONS='--require "<repo>/tools/paper-reel-edge.cjs"' node skills/paper-reel/tools/still.mjs ...
const path = require('path');
const pw = require(path.join(__dirname, '..', 'skills', 'paper-reel', 'node_modules', 'playwright'));
const orig = pw.chromium.launch.bind(pw.chromium);
pw.chromium.launch = (o = {}) => orig({ channel: process.env.PW_CHANNEL || 'msedge', ...o });
