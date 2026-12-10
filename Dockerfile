FROM eclipse-temurin:17-jdk-jammy AS builder
ENV ANDROID_HOME=/opt/android-sdk ANDROID_SDK_ROOT=/opt/android-sdk GRADLE_USER_HOME=/gradle-cache
RUN apt-get update && apt-get install -y --no-install-recommends curl unzip && rm -rf /var/lib/apt/lists/*
RUN mkdir -p /opt/android-sdk/cmdline-tools && curl -fsSL https://dl.google.com/android/repository/commandlinetools-linux-13114758_latest.zip -o /tmp/tools.zip && unzip -q /tmp/tools.zip -d /opt/android-sdk/cmdline-tools && mv /opt/android-sdk/cmdline-tools/cmdline-tools /opt/android-sdk/cmdline-tools/latest
ENV PATH="/opt/android-sdk/cmdline-tools/latest/bin:/opt/android-sdk/platform-tools:${PATH}"
RUN yes | sdkmanager --licenses >/dev/null
RUN sdkmanager 'platforms;android-36' 'build-tools;36.0.0' 'platform-tools' >/dev/null
WORKDIR /workspace
COPY gradle gradle
COPY gradle.properties settings.gradle.kts build.gradle.kts ./
COPY app app
RUN java -classpath gradle/wrapper/gradle-wrapper.jar org.gradle.wrapper.GradleWrapperMain --no-daemon --max-workers=2 assembleDebug testDebugUnitTest
CMD ["sh", "-c", "cp /workspace/app/build/outputs/apk/debug/app-debug.apk /artifacts/EmissionProbe-1.1.0-debug.apk"]
FROM scratch AS apk
COPY --from=builder /workspace/app/build/outputs/apk/debug/app-debug.apk /EmissionProbe-1.1.0-debug.apk
