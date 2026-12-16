---
layout: post
title: "개발 용어 RFID(Radio-Frequency Identification)"
description: "RFID(Radio-Frequency Identification)는 주파수를 이용해 ID를 식별하는 방식으로 일명 전자태그로 불린다. RFID 기술이란 전파를 이용해 먼 거리에서 정보를 인식하는 기술을 말한다."
date: 2021-09-16
tags: [개발]
comments: true
share: true
---

## RFID(Radio-Frequency Identification)

**RFID**(Radio-Frequency Identification)는 주파수를 이용해 ID를 식별하는 방식으로 일명 전자태그로 불린다. RFID 기술이란 [전파](https://ko.wikipedia.org/wiki/전파)를 이용해 먼 거리에서 정보를 인식하는 기술을 말한다. 여기에는 RFID 태그(이하 태그)와, RFID 판독기(이하 판독기)가 필요하다. 태그는 [안테나](https://ko.wikipedia.org/wiki/안테나)와 [집적 회로](https://ko.wikipedia.org/wiki/집적_회로)로 이루어지는데, 집적 회로 안에 정보를 기록하고 안테나를 통해 판독기에게 정보를 송신한다. 이 정보는 태그가 부착된 대상을 식별하는 데 이용된다. 쉽게 말해, [바코드](https://ko.wikipedia.org/wiki/바코드)와 비슷한 기능을 하는 것이다. RFID가 바코드 시스템과 다른 점은 빛을 이용해 판독하는 대신 전파를 이용한다는 것이다. 따라서 바코드 판독기처럼 짧은 거리에서만 작동하지 않고 먼 거리에서도 태그를 읽을 수 있으며, 심지어 사이에 있는 물체를 통과해서 정보를 수신할 수도 있다.

RFID는 사용하는 동력으로 분류할 수 있다. 오직 판독기의 동력만으로 칩의 정보를 읽고 통신하는 RFID를 수동형(Passive) RFID라 한다. 반수동형(Semi-passive) RFID란 태그에 건전지가 내장되어 있어 칩의 정보를 읽는 데는 그 동력을 사용하고, 통신에는 판독기의 동력을 사용하는 것을 말한다. 마지막으로 능동형(Active) RFID는 칩의 정보를 읽고 그 정보를 통신하는 데 모두 태그의 동력을 사용한다.

RFID를 동력 대신 통신에 사용하는 전파의 주파수로 구분하기도 한다. 낮은 주파수를 이용하는 RFID를 LFID(Low-Frequency IDentification)이라 하는데, 120~140 킬로헤르츠(kHz)의 전파를 쓴다. HFID(High-Frequency IDentification)는 13.56 메가헤르츠(MHz)를 사용하며, 그보다 한층 높은 주파수를 이용하는 장비인 UHFID(UltraHigh-Frequency IDentification)는 868 ~ 956 메가헤르츠 대역의 전파를 이용한다
