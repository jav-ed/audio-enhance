#!/bin/bash
# Compare local dist with the active production release, or with a local previous artifact, without submission.
# With no argument it reads the host: a site with no bootstrap report (a first launch, before any release is
# active) compares against an empty sitemap, so the host needs no active release yet. With --previous-root PATH
# it stays offline and compares against a folder on disk (an older build, a downloaded release).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
source "$SCRIPT_DIR/../Lib/runtime.sh"
source "$SCRIPT_DIR/../Lib/colors.sh"
source "$SCRIPT_DIR/../Lib/indexnow.sh"

ci_indexnow_require_local_config
ci_indexnow_require_command jq

SCRATCH_DIR="$CI_PROJECT_DIR/Scratch/IndexNow"
REPORT_PATH="$SCRATCH_DIR/dry_Run_Report.json"
mkdir -p "$SCRATCH_DIR"

if [[ ! -d "$CI_PROJECT_DIR/dist" ]]; then
  echo "Refusing IndexNow dry run: local dist/ is missing. Run the build and compress steps first." >&2
  exit 1
fi

ci_indexnow_verify_local_key "$CI_PROJECT_DIR/dist"

ci_header "IndexNow Dry Run"
ci_info "Current:  $CI_PROJECT_DIR/dist"
ci_info "Report:   $REPORT_PATH"

if [[ $# == 2 && "$1" == "--previous-root" ]]; then
  PREVIOUS_FIXTURE="$2"
  [[ -f "$PREVIOUS_FIXTURE/$CI_INDEXNOW_SITEMAP_PATH" ]] || {
    echo "Refusing IndexNow dry run: no $CI_INDEXNOW_SITEMAP_PATH in $PREVIOUS_FIXTURE. The previous root must hold the same sitemap file name as dist/." >&2
    exit 1
  }
  ci_info "Previous: local artifact $PREVIOUS_FIXTURE"
elif [[ $# == 0 ]]; then
  ci_require_value CI_DEPLOY_HOST
  ci_require_value CI_DEPLOYMENT_ROOT
  ci_require_value CI_DEPLOY_DOMAIN
  ci_indexnow_require_command rsync
  ci_indexnow_require_command ssh

  LANE_DIR="${CI_DEPLOYMENT_ROOT%/}/$CI_DEPLOY_DOMAIN/main"
  PREVIOUS_FIXTURE="$SCRATCH_DIR/Previous_Release"
  SSH=(ssh -o ClearAllForwardings=yes)
  INDEXNOW_MODE="$(ci_indexnow_remote_mode "$CI_DEPLOY_HOST" "$LANE_DIR")"
  ci_info "Mode:     $INDEXNOW_MODE"

  rm -rf "$PREVIOUS_FIXTURE"
  mkdir -p "$PREVIOUS_FIXTURE"
  if [[ "$INDEXNOW_MODE" == "bootstrap" ]]; then
    ci_info "Previous: empty sitemap (no valid bootstrap report exists)"
    ci_indexnow_create_empty_release "$PREVIOUS_FIXTURE" "$CI_INDEXNOW_SITEMAP_PATH"
  else
    # Only an initialized site has an active release to compare with.
    ACTIVE_TARGET="$("${SSH[@]}" "$CI_DEPLOY_HOST" "readlink '$LANE_DIR/dist'")"
    PREVIOUS_ROOT="$(ci_indexnow_release_root "$LANE_DIR" "$ACTIVE_TARGET")"
    ci_info "Previous: $CI_DEPLOY_HOST:$PREVIOUS_ROOT"
    RSYNC_RSH="ssh -o ClearAllForwardings=yes" rsync -az --delete --prune-empty-dirs \
      --include='*/' \
      --include='*.html' \
      --include='*.xml' \
      --exclude='*' \
      "$CI_DEPLOY_HOST:$PREVIOUS_ROOT/" \
      "$PREVIOUS_FIXTURE/"
  fi
else
  echo "Usage: $0 [--previous-root PATH]" >&2
  exit 1
fi

page_url_flags=()
if [[ "${CI_INDEXNOW_EXTENSIONLESS_URLS:-false}" == "true" ]]; then
  page_url_flags=(--extensionless-page-urls)
fi

"$CI_INDEXNOW_LOCAL_BIN" compare-releases \
  --site-url "$CI_INDEXNOW_SITE_URL" \
  --sitemap "$CI_INDEXNOW_SITEMAP_PATH" \
  --previous-root "$PREVIOUS_FIXTURE" \
  --current-root "$CI_PROJECT_DIR/dist" \
  ${page_url_flags[@]+"${page_url_flags[@]}"} \
  --report "$REPORT_PATH"

jq '{
  added,
  changed,
  removed,
  unchanged,
  submission_count: (.submission_urls | length),
  submission_urls
}' "$REPORT_PATH"

ci_success "IndexNow dry run completed without contacting IndexNow"
