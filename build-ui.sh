#!/bin/bash
set -eu
npm ci
./node_modules/.bin/esbuild ui.jsx --bundle --minify --outfile=ui.js
