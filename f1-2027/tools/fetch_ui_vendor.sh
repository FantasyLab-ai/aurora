#!/bin/bash
# Fetch three.js (MIT) for the 3D viewer in the engineering console. Not committed.
set -e
cd "$(dirname "$0")/.."
dst=f1car/ui/static/vendor; mkdir -p "$dst"; tmp=$(mktemp -d)
(cd "$tmp" && npm pack three@0.160.0 --silent && tar xzf three-0.160.0.tgz)
cp "$tmp/package/build/three.module.js" "$dst/"
cp "$tmp/package/examples/jsm/controls/OrbitControls.js" "$dst/"
sed -i "s#from 'three'#from './three.module.js'#" "$dst/OrbitControls.js"
rm -rf "$tmp"; echo "three.js -> $dst"
