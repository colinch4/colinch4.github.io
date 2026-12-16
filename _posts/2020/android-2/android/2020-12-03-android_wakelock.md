---
layout: post
title: "Android WakeLock 사용법 — WAKE_LOCK 권한, 타임아웃 acquire, 배터리 누수 방지"
description: "Android에서 절전 중 CPU 작업을 유지하는 PARTIAL_WAKE_LOCK 사용법과 권한 선언, 타임아웃 acquire·finally release 패턴, FLAG_KEEP_SCREEN_ON 차이를 정리한다."
date: 2020-12-03
lastmod: 2026-12-16
tags: [android, java, kotlin]
comments: true
share: true
---

Android에서 기기가 절전(Sleep) 상태로 들어가려 할 때 CPU가 작업을 마칠 수 있게 붙잡아 두려면 `PowerManager`의 **`PARTIAL_WAKE_LOCK`**을 사용한다. 반대로 화면만 꺼지지 않게 유지하는 목적이라면 `WakeLock` 대신 권한이 필요 없는 **`WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON`**을 쓰는 것이 공식 권장 방식이다.

## 1. 매니페스트 권한 선언

`WAKE_LOCK`은 런타임 요청이 필요한 위험 권한은 아니므로 `AndroidManifest.xml`에 한 줄만 추가하면 된다.

```xml
<uses-permission android:name="android.permission.WAKE_LOCK" />
```

## 2. PARTIAL_WAKE_LOCK 획득과 해제 패턴

예외가 발생해 `release()`를 건너뛰면 기기가 잠들지 못해 배터리가 급격히 소모된다. 그래서 **`acquire(timeoutMs)`에 반드시 상한 시간을 지정**하고, 작업은 `try / finally`로 감싸 `isHeld()`를 확인한 뒤 해제한다. 또한 태그 문자열은 Android Lint 권장 규칙에 따라 `앱이름:태그` 형태(`:` 포함)로 적는다.

```java
PowerManager powerManager =
        (PowerManager) context.getSystemService(Context.POWER_SERVICE);
PowerManager.WakeLock wakeLock = powerManager.newWakeLock(
        PowerManager.PARTIAL_WAKE_LOCK,
        "MyApp:SyncWakeLock"
);

// 최대 10초까지만 유지되도록 타임아웃 지정
wakeLock.acquire(10 * 1000L);
try {
    // 절전 중에도 마무리해야 하는 짧은 CPU 작업 수행
} finally {
    if (wakeLock.isHeld()) {
        wakeLock.release();
    }
}
```

## 3. 목적별 대안 비교

`FULL_WAKE_LOCK`, `SCREEN_BRIGHT_WAKE_LOCK`, `SCREEN_DIM_WAKE_LOCK`은 모두 오래전에 deprecated되었다. 실제 요구사항에 맞춰 아래 API를 고른다.

| 필요한 동작 | 권장 API | 비고 |
| --- | --- | --- |
| 동영상 재생·내비게이션 등 화면 켜짐 유지 | `window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)` | 권한 불필요, 앱을 떠나면 시스템이 자동 해제 |
| 백그라운드 동기화·예약 작업 | `WorkManager` | 내부적으로 WakeLock과 Doze 제약을 대신 관리 |
| 즉시 완료해야 하는 짧은 CPU 연산 | `PARTIAL_WAKE_LOCK` + `acquire(timeout)` | 반드시 `finally`에서 `release()` 호출 |

참고: [Android Developers — Keep the device awake](https://developer.android.com/develop/background-work/background-tasks/awake/wakelock)
