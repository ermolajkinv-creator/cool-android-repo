#!/usr/bin/env bash
# Test only. The sample is transferred to the emulator, never installed.
set -eu
cd "$(dirname "$0")/.."
tmp="$(mktemp -d build/test-XXXXXX)"
trap 'rm -rf "$tmp"; adb uninstall dev.terra.store.qa >/dev/null 2>&1 || true' EXIT
sdk="$ANDROID_HOME/platforms/android-35/android.jar"
tools="$ANDROID_HOME/build-tools/35.0.0"
mkdir "$tmp/assets" "$tmp/obj"
cp "$1" "$tmp/assets/sample.bin"
cat > "$tmp/AndroidManifest.xml" <<'XML'
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="dev.terra.store.qa">
  <uses-sdk android:minSdkVersion="26" android:targetSdkVersion="35"/>
  <instrumentation android:name=".ArchiveCheck" android:targetPackage="dev.terra.store.plus"/>
  <application android:allowBackup="false" android:label="Terra Store QA"/>
</manifest>
XML
"$tools/aapt2" link -I "$sdk" --manifest "$tmp/AndroidManifest.xml" -A "$tmp/assets" -0 bin -o "$tmp/base.apk"
javac --release 8 -Xlint:-options -cp "$sdk" -d "$tmp/obj" tests/ArchiveCheck.java
"$tools/d8" --min-api 26 --lib "$sdk" --output "$tmp" "$tmp/obj/dev/terra/store/qa/ArchiveCheck.class"
(cd "$tmp";zip -q -0 base.apk classes.dex)
"$tools/zipalign" 4 "$tmp/base.apk" "$tmp/inst.apk"
"$tools/apksigner" sign --ks "$TERRA_KEYSTORE" --ks-pass "file:$TERRA_PASSWORD_FILE" "$tmp/inst.apk"
adb install --no-incremental -r "$tmp/inst.apk"
adb shell am instrument -w dev.terra.store.qa/.ArchiveCheck | tee "$tmp/status.txt"
grep -q 'verified=com.aurora.store' "$tmp/status.txt"
grep -q 'INSTRUMENTATION_CODE: -1' "$tmp/status.txt"
