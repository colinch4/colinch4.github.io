---
layout: post
title: "Flutter DateFormat으로 시간 표시하기 — HH:mm과 UTC 시간대"
description: "Flutter에서 서버의 ISO 8601 시간을 기기 시간대로 표시한다. DateTime.parse와 toLocal의 역할, HH:mm과 hh:mm a의 차이를 실행 예제로 확인한다."
date: 2026-12-14
permalink: /2026-12-14/flutter-dateformat-local-utc/
tags: [flutter, dart, intl, datetime]
comments: true
share: true
---
![ISO 8601 문자열을 DateTime으로 읽고 기기 시간대로 바꾼 뒤 DateFormat으로 표시하는 순서](/assets/images/flutter-dateformat-local-utc.png)

서버 시간이 화면에서 9시간 다르면 `DateTime.parse()`로 읽은 값에 `toLocal()`을 적용한 후 `DateFormat`으로 표시한다. `toLocal()`은 기기 시간대로 변환하고, `DateFormat`은 화면에 보일 문자열을 만든다. 값이 기기 설정과 관계없이 한국 시간으로 표시되어야 한다면, 기기 시간대 대신 서비스의 시간대 규칙을 적용해야 한다.

그림의 세 단계 중 시간대가 바뀌는 곳은 `toLocal()`이다.

| 필요한 결과 | 선택 | 표시 예시 |
| --- | --- | --- |
| 24시간제와 고정 자리수 | `DateFormat('HH:mm')` | `09:05` |
| 12시간제와 오전·오후 | `DateFormat('hh:mm a', 'en_US')` | `09:05 AM` |
| 로케일의 관례에 맞는 시간 | `DateFormat.jm(locale)` | 로케일에 따라 다름 |
| 날짜와 24시간제 시각 | `DateFormat('yyyy-MM-dd HH:mm:ss')` | `2026-12-14 09:05:07` |

## 서버 응답을 기기 시간으로 표시하기

프로젝트에 `intl`을 추가한다. 아래 코드는 `intl 0.20.3`을 사용하며 로케일을 `en_US`로 고정했다. `ko_KR`처럼 다른 로케일을 직접 지정할 때는 앱의 지역화 설정에서 해당 데이터를 로드했는지 확인한다.

```dart
import 'package:intl/intl.dart';

void main() {
  final utc = DateTime.parse('2026-12-14T09:05:07+09:00');
  final display = DateFormat('HH:mm:ss', 'en_US');

  print(utc.toIso8601String());
  print(display.format(utc));
  print(display.format(utc.toLocal()));
}
```

서울 시간대에서는 순서대로 `2026-12-14T00:05:07.000Z`, `00:05:07`, `09:05:07`이 나온다. 같은 예제를 UTC 환경에서 실행했을 때 마지막 줄도 `00:05:07`이었다. `toLocal()`로 표시하면 기기가 여행지 시간대로 바뀔 때 화면의 값도 달라질 수 있다.

## 월과 분이 바뀌어 보일 때

`MM`은 월, `mm`은 분이다. `HH`는 24시간제, `hh`는 12시간제이므로 오전·오후 판단이 필요하면 `a`를 함께 표시한다. 서버와 데이터를 교환할 때는 ISO 8601 값을 유지하고 사용자에게 보여주는 시점에만 형식을 적용한다. 서버 응답에 `Z`나 숫자 오프셋이 없다면 어느 시간대인지 먼저 API 계약에서 확인한다.

[Dart DateTime.parse](https://api.dart.dev/dart-core/DateTime/parse.html) · [intl DateFormat](https://pub.dev/documentation/intl/latest/intl/DateFormat-class.html)
