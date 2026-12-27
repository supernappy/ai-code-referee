#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -x venv/bin/eri ]; then
  python3 -m venv venv
  venv/bin/pip download --no-deps eri-lang==2.9.3 -d .
  echo '69cbb394073c61e67dd3e047d698229cb3099ee93cf47d93d89e100deb1edc00  eri_lang-2.9.3-py3-none-any.whl' | sha256sum -c -
  venv/bin/pip install --no-deps eri_lang-2.9.3-py3-none-any.whl
fi
if [ ! -x lean-4.8.0-linux/bin/lean ]; then
  curl -fsSL --retry 2 https://github.com/leanprover/lean4/releases/download/v4.8.0/lean-4.8.0-linux.tar.zst -o lean.tar.zst
  echo 'c1c6b8c431e0358de4ee75be3a1ced682fb6cedcef63c153adf268d267711a20  lean.tar.zst' | sha256sum -c -
  tar --zstd -xf lean.tar.zst
fi
if [ ! -d strata ]; then
  git clone https://github.com/supernappy/strata-db.git strata
  git -C strata checkout 1e556493f42e58c2194ec3f7dfe8e534afbcb468
fi
test "$(git -C strata rev-parse HEAD)" = 1e556493f42e58c2194ec3f7dfe8e534afbcb468
test "$(node --version)" = v24.24.0
cp "$(command -v node)" node
