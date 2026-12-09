#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILDER_IMAGE=${UBUNTU_TWEAK_TEST_BUILDER_IMAGE:-ut-build:14.04}
TEST_IMAGE=${UBUNTU_TWEAK_TEST_IMAGE:-ubuntu-tweak-tests:14.04}
SMOKE_IMAGE=${UBUNTU_TWEAK_TEST_SMOKE_IMAGE:-ubuntu:24.04}
ARTIFACTS=$(mktemp -d "${TMPDIR:-/tmp}/ubuntu-tweak-docker-tests.XXXXXX")
cleanup() {
  chmod -R u+w -- "$ARTIFACTS" 2>/dev/null || true
  rm -rf -- "$ARTIFACTS"
}
trap cleanup EXIT

if [[ ${UBUNTU_TWEAK_TEST_SKIP_BUILDER_BUILD:-0} != 1 ]]; then
  docker build \
    -f "$ROOT/build/docker/Dockerfile.trusty" \
    -t "$BUILDER_IMAGE" \
    "$ROOT"
fi

docker build \
  --build-arg "BUILDER_IMAGE=$BUILDER_IMAGE" \
  -f "$ROOT/tests/Dockerfile" \
  -t "$TEST_IMAGE" \
  "$ROOT"

docker run --rm --ulimit nofile=1024:1024 "$TEST_IMAGE"

docker run --rm --user "$(id -u):$(id -g)" --ulimit nofile=1024:1024 \
  -v "$ARTIFACTS:/out" \
  "$BUILDER_IMAGE" \
  bash -lc 'bash /src/build/docker/build-bundle.sh /out'

bash "$ROOT/build/docker/smoke-test.sh" \
  "$ARTIFACTS/ubuntu-tweak.run" "$SMOKE_IMAGE"
