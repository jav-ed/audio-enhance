#!/bin/sh
# Install or update audio-enhance for the current user (Linux):
#   1. build the release binary from this checkout;
#   2. copy it into $DATA/audio-enhance/versions/<version>-<commit>/ and point
#      ~/.local/bin/audio-enhance at it (the 3 newest versions stay, for rollback);
#   3. download each DPDFNet model once and check its SHA-256;
#   4. write the man pages and the zsh completion.
# Run it again after `git pull` to update. Docs: Project_Manag/Docs/Setup/local_Setup.md.
set -eu

script_dir=$(dirname -- "$(readlink -f -- "$0")")
rust_dir=$(dirname -- "$script_dir")
data_dir="${XDG_DATA_HOME:-$HOME/.local/share}/audio-enhance"
bin_dir="$HOME/.local/bin"
keep_versions=3

fail() {
    printf 'install.sh: %s\n' "$1" >&2
    exit 1
}

for tool in cargo curl sha256sum git; do
    command -v "$tool" >/dev/null 2>&1 || fail "'$tool' is missing from PATH."
done

# 1. Build. ONNX Runtime is linked statically (ort's download-binaries).
cargo build --release --locked --manifest-path "$rust_dir/Cargo.toml" -p audio_enhance
built="$rust_dir/target/release/audio-enhance"

# 2. Versioned copy and the symlink to the latest. Uncommitted changes get a
#    timestamp, so they never overwrite the build of a clean commit.
version=$("$built" --version | cut -d' ' -f2)
commit=$(git -C "$rust_dir" describe --always --dirty)
case "$commit" in
    *-dirty) commit="$commit-$(date +%Y%m%d%H%M%S)" ;;
esac
target_dir="$data_dir/versions/$version-$commit"
mkdir -p "$target_dir" "$bin_dir"
cp "$built" "$target_dir/audio-enhance.new"
mv "$target_dir/audio-enhance.new" "$target_dir/audio-enhance"
ln -sfn "$target_dir/audio-enhance" "$bin_dir/audio-enhance"
ls -1dt "$data_dir"/versions/*/ | tail -n +$((keep_versions + 1)) | while read -r old; do
    rm -rf -- "$old"
done

# 3. Models: the binary lists file, SHA-256 and URL, so the checksums live in one place.
mkdir -p "$data_dir/models"
"$built" models | while IFS="$(printf '\t')" read -r file sha url; do
    path="$data_dir/models/$file"
    if [ -f "$path" ]; then
        echo "$sha  $path" | sha256sum --check --quiet \
            || fail "$path exists but its SHA-256 is not $sha. Delete it and run install.sh again."
        continue
    fi
    curl --fail --location --retry 3 --output "$path.part" "$url"
    echo "$sha  $path.part" | sha256sum --check --quiet \
        || { rm -f "$path.part"; fail "The download of $file has the wrong SHA-256; nothing was installed."; }
    mv "$path.part" "$path"
done

# 4. Man pages (~/.local/share/man is on man's default path) and zsh completion.
man_dir="${XDG_DATA_HOME:-$HOME/.local/share}/man/man1"
"$built" man --out "$man_dir"
if [ -d "${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}" ]; then
    completion_dir="${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/completions"
else
    completion_dir="${XDG_DATA_HOME:-$HOME/.local/share}/zsh/site-functions"
    echo "note: add 'fpath=($completion_dir \$fpath)' before compinit in ~/.zshrc"
fi
mkdir -p "$completion_dir"
# rm first: an older install left a symlink to the Python launcher's completion here.
rm -f "$completion_dir/_audio-enhance"
"$built" completions zsh > "$completion_dir/_audio-enhance"

echo "installed: $bin_dir/audio-enhance -> $target_dir/audio-enhance"
echo "models:    $data_dir/models"
echo "man:       man audio-enhance"
echo "Open a new terminal (or run 'exec zsh') for the completion."
