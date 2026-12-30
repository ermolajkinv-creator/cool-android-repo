#!/usr/bin/env bash
# Android SDK Platform 35, Build Tools 35.0.0, JDK 21, zip, python3
set -euo pipefail
cd "$(dirname "$0")"
sdk="${ANDROID_HOME:?Set ANDROID_HOME}"
tools="$sdk/build-tools/35.0.0"
jar="$sdk/platforms/android-35/android.jar"
src=app/src/main
out=build
mkdir -p "$out"
tmp="$(mktemp -d "$out/tmp.XXXXXXXX")"
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"/{classes,assets}
cp -R "$src/assets/." "$tmp/assets/"
cp LICENSE play/NOTICE.txt catalog/ICONS.md catalog/PLAY.md catalog/plus/terra.json.gz "$tmp/assets/"
"$tools/aapt2" compile --dir "$src/res" -o "$tmp/res.zip"
"$tools/aapt2" link -I "$jar" --manifest "$src/AndroidManifest.xml" -A "$tmp/assets" -R "$tmp/res.zip" --auto-add-overlay -o "$tmp/raw.apk" -0 gz
find "$src/java" -name '*.java' -print >"$tmp/sources"
javac --release 8 -encoding UTF-8 -cp "$jar" -d "$tmp/classes" @"$tmp/sources"
jar cf "$tmp/compiled.jar" -C "$tmp/classes" .
"$tools/d8" --release --lib "$jar" --min-api 26 --output "$tmp" "$tmp/compiled.jar"
bash play/build.sh "$tmp"
(cd "$tmp";zip -q -0 raw.apk classes*.dex)
"$tools/zipalign" -f -p 4 "$tmp/raw.apk" "$out/unsigned.apk"
if [[ -n "${TERRA_KEYSTORE:-}" ]];then
  apk="$out/TerraStore-Plus-1.2.0.apk"
  "$tools/apksigner" sign --ks "$TERRA_KEYSTORE" --ks-pass "file:${TERRA_PASSWORD_FILE:?Specify private password file}" --out "$apk" "$out/unsigned.apk"
  "$tools/apksigner" verify --verbose --print-certs "$apk"
  "$tools/zipalign" -c 4 "$apk"
  sha256sum "$apk"
else
  echo "Unsigned APK at build/unsigned.apk"
fi
