---
layout: post
title: "Kafka Schema Registry BACKWARD vs BACKWARD_TRANSITIVE — Avro 필드 추가"
description: "Avro 이벤트에 필드를 추가할 때 기본값, BACKWARD와 BACKWARD_TRANSITIVE의 차이, 소비자와 생산자의 배포 순서를 예제로 확인한다."
date: 2021-01-15
lastmod: 2026-12-11
tags: [kafka, avro, schema-registry]
comments: true
share: true
---

Kafka에 저장된 기존 Avro 이벤트를 새 소비자가 읽어야 한다면, 새 필드를 추가하기 전에 읽기 스키마의 기본값을 확인한다. `BACKWARD`는 새 읽기 스키마를 직전 버전과 비교한다. `BACKWARD_TRANSITIVE`는 모든 이전 버전과 비교한다. 예전 주문 이벤트에 할인 코드가 없었다면 새 읽기 스키마에서 기본값을 지정한다.

| 호환성 설정 | 확인할 방향 |
| --- | --- |
| `BACKWARD` | 새 스키마로 직전 버전의 데이터를 읽을 수 있는지 확인한다. |
| `BACKWARD_TRANSITIVE` | 새 스키마로 등록된 모든 이전 버전의 데이터를 읽을 수 있는지 확인한다. |
| `FORWARD` | 직전 스키마로 새 버전의 데이터를 읽을 수 있는지 확인한다. |
| `FULL` | 직전 버전과 양쪽 방향으로 호환되는지 확인한다. |

아래는 기존 Avro 레코드 스키마의 `fields` 배열에 넣을 필드 정의다. 옛 레코드에 이 필드가 없으면 새 읽기 스키마가 `null`을 사용한다.

```json
{
  "name": "couponCode",
  "type": ["null", "string"],
  "default": null
}
```

오래된 데이터를 다시 읽는 소비자라면 직전 스키마뿐 아니라 실제로 재처리할 가장 오래된 버전으로도 역직렬화를 확인한다. `BACKWARD`만 요구하는 경우에는 새 소비자를 먼저 배포하고, 이전 소비자가 모두 교체된 뒤 새 생산자를 배포하는 순서를 고려한다. 호환성 검사에 통과해도 소비자의 비즈니스 로직이 `null`을 허용하는지 별도로 확인한다.

[Confluent Schema Registry 스키마 변경과 호환성](https://docs.confluent.io/platform/current/schema-registry/fundamentals/schema-evolution.html)
