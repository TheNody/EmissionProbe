#!/usr/bin/env bash
set -euo pipefail
export ANDROID_HOME=/opt/android-sdk-emissionprobe
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export GRADLE_USER_HOME=/root/.gradle-emissionprobe
export PATH="$ANDROID_HOME/platform-tools:$JAVA_HOME/bin:$PATH"
java -classpath gradle/wrapper/gradle-wrapper.jar org.gradle.wrapper.GradleWrapperMain --no-daemon --max-workers=4 --console=plain "${@:-assembleDebug}"
