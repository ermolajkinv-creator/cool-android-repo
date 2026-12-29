#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Build the isolated Google Play adapter and runtime. Output is classes2.dex and up.
set -euo pipefail
out="${1:?Provide the APK staging directory}"
mkdir -p "$out"
out="$(cd "$out" && pwd)"
cd "$(dirname "$0")/.."
cache=build/play
sdk="${ANDROID_HOME:?Set ANDROID_HOME}/platforms/android-35/android.jar"
bridge=app/src/main/java/dev/terra/store/PlayBridge.java
mkdir -p "$cache"/{build,runtime,compiler}
compile=()
deps=()
while read -r scope sha artifact; do
    file="$cache/$scope/${artifact##*/}"
    base=https://repo.maven.apache.org/maven2
    case "$scope" in
      compiler) base=https://dl.google.com/dl/android/maven2; d8="$file" ;;
      build) compile+=("$file") ;;
      runtime) [[ $file != *.jar ]] || deps+=("$file") ;;
      *) exit 1 ;;
    esac
    if ! test -f "$file"; then
        curl --fail --silent --show-error --retry 2 --max-time 180 \
             "$base/$artifact" -o "$file.part"
        echo "$sha  $file.part" | sha256sum --check --status
        mv "$file.part" "$file"
    fi
    echo "$sha  $file" | sha256sum --check --status || { echo "Invalid checksum $file" >&2; exit 1; }
done < play/maven.lock
hash=$(sha256sum play/*.kt play/build.sh play/maven.lock "$bridge" | sha256sum | cut -d' ' -f1)
cached="$cache/$hash"
if [[ ! -f "$cached/complete" ]];then
    work="$(mktemp -d "$cache/work-XXXXXX")"
    trap 'rm -rf "$work"' EXIT
    mkdir -p "$work"/{classes,dex}
    # We implement Aurora's HttpEngine SPI with Android HTTPS.
    # Exclude the optional OkHttp adapter, which is not on our classpath.
    python3 - "$cache" "$work" <<'PY'
import sys, zipfile, io
with zipfile.ZipFile(sys.argv[1]+'/runtime/gplayapi-4.0.1.aar') as aar:
    with zipfile.ZipFile(io.BytesIO(aar.read('classes.jar'))) as src, \
         zipfile.ZipFile(sys.argv[2]+'/play.jar','w') as dst:
        for path in src.namelist():
            if not path.startswith('com/aurora/gplayapi/engine/'):
                dst.writestr(path,src.read(path))
PY
    javac --release 8 -Xlint:-options -cp "$sdk" -d "$work/classes" "$bridge"
    deps+=("$work/play.jar")
    compiler="$(IFS=:;echo "${compile[*]}")"
    cp="$(IFS=:;echo "${deps[*]}")"
    java -Xmx1500m -cp "$compiler:$cp" org.jetbrains.kotlin.cli.jvm.K2JVMCompiler \
        -jvm-target 1.8 -no-stdlib -no-reflect -cp "$cp:$sdk:$work/classes" \
        -d "$work/adapter.jar" play/*.kt
    java -Xmx2000m -cp "$d8" com.android.tools.r8.D8 --min-api 26 --release --lib "$sdk" \
        --classpath "$work/classes" --output "$work/dex" "$work/adapter.jar" "${deps[@]}"
    mkdir -p "$cached"
    n=2
    for entry in "$work"/dex/classes*.dex; do
        cp "$entry" "$cached/classes${n}.dex"
        ((n+=1))
    done
    touch "$cached/complete"
fi
cp "$cached"/classes*.dex "$out/"
