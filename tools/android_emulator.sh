#!/usr/bin/env bash
set -euo pipefail
export ANDROID_HOME=/opt/android-sdk-emissionprobe
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$JAVA_HOME/bin:$PATH"
if [ ! -f /root/.android/avd/EmissionProbe_API35.avd/config.ini ]; then
  echo no | avdmanager create avd --name EmissionProbe_API35 --package 'system-images;android-35;google_apis;x86_64' --device pixel_7 --force
fi
exec emulator -avd EmissionProbe_API35 -no-window -no-audio -no-snapshot -no-boot-anim -gpu swiftshader -memory 2048 -cores 4 -port 5554 -feature -Vulkan
