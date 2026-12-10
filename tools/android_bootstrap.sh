#!/usr/bin/env bash
set -euo pipefail
export ANDROID_HOME=/opt/android-sdk-emissionprobe
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$JAVA_HOME/bin:$PATH"
mkdir -p "$ANDROID_HOME/cmdline-tools" /tmp/emissionprobe-sdk
if [ ! -x "$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager" ]; then
  curl -fL --retry 3 https://dl.google.com/android/repository/commandlinetools-linux-17093898_latest.zip -o /tmp/emissionprobe-sdk/tools.zip
  unzip -q /tmp/emissionprobe-sdk/tools.zip -d /tmp/emissionprobe-sdk/extract
  mv /tmp/emissionprobe-sdk/extract/cmdline-tools "$ANDROID_HOME/cmdline-tools/latest"
fi
yes | sdkmanager --licenses >/tmp/emissionprobe-sdk/licenses.log 2>&1 || true
sdkmanager 'platform-tools' 'platforms;android-36' 'build-tools;36.0.0' 'emulator' 'system-images;android-35;google_apis;x86_64' > /tmp/emissionprobe-sdk/install.log 2>&1
tail -5 /tmp/emissionprobe-sdk/install.log
echo 'Android SDK and emulator installed.'
