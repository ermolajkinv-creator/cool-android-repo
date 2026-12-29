#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
cd "$(dirname "$0")/../.."
cache=build/play
temp="$(mktemp -d)"
trap 'rm -rf "$temp"' EXIT
bash play/build.sh "$temp"
sdk="$ANDROID_HOME/platforms/android-35/android.jar"
cat > "$temp/AndroidManifest.xml" <<'XML'
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="dev.terra.testcluster" android:versionCode="91" split="config.arm64_v8a">
  <uses-sdk android:minSdkVersion="26" android:targetSdkVersion="35"/>
  <application android:hasCode="false"/>
</manifest>
XML
"$ANDROID_HOME/build-tools/35.0.0/aapt2" link -I "$sdk" --manifest "$temp/AndroidManifest.xml" -o "$temp/split.apk"
javac --release 8 -Xlint:-options -cp "$sdk" -d "$temp/classes" app/src/main/java/dev/terra/store/PlayBridge.java
unzip -p "$cache/runtime/gplayapi-4.0.1.aar" classes.jar > "$temp/gplayapi.jar"
deps=("$cache"/runtime/*.jar "$temp/gplayapi.jar")
cp="$(IFS=:;echo "${deps[*]}"):$sdk:$temp/classes"
java -Xmx1g -cp "$cache/build/*:$cp" org.jetbrains.kotlin.cli.jvm.K2JVMCompiler \
     -jvm-target 1.8 -no-stdlib -no-reflect -cp "$cp" -d "$temp/tests.jar" \
     play/{SplitIdentity,Delivery,GoogleTransport}.kt play/tests/Check.kt
java -cp "$temp/tests.jar:$cp" dev.terra.store.CheckKt "$temp/split.apk" "$@"
