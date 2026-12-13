---
layout: post
title: "Python 정규식 검색 범위 지정 — search의 pos와 endpos"
description: "Python 정규식에서 원본의 인덱스를 유지한 채 특정 범위를 검색한다. pos와 endpos, 문자열 슬라이스, 시작 앵커 ^의 차이를 예제로 확인한다."
date: 2026-12-14
permalink: /2026-12-14/python-regex-search-pos-endpos/
tags: [python, regex, search, pos]
comments: true
share: true
---
![검색 범위의 기준. 원문 위치 유지 → pos, endpos. 앵커 기준 변경 → 슬라이스.](/assets/images/python-regex-search-pos-endpos.png)
Python에서 원문 인덱스를 보존하며 일부 구간을 검색하려면 `re.compile()`로 정규식 객체를 만들고 `pattern.search(text, pos, endpos)`를 쓴다. `pos`부터 검색을 시작하고 `endpos` 직전까지 찾는다. 일치 위치는 원문 기준이다. 범위를 잘라 만든 문자열을 전달하면 일치 위치도 잘린 문자열 기준으로 바뀐다.

원본 좌표가 필요하면 정규식 객체에 검색 시작점과 끝점을 전달한다.

## pos와 endpos를 적용해 위치 비교하기

로그 한 줄에서 앞쪽 ID는 건너뛰고 두 번째 ID를 찾는다. 슬라이스와 정규식 객체의 인덱스 기준을 비교한다.

```python
import re

text = "old=8 new=23"
number = re.compile(r"[0-9]+")
match = number.search(text, 6, len(text))
assert match is not None
assert match.group() == "23"
assert match.span() == (10, 12)

sliced = number.search(text[6:])
assert sliced is not None and sliced.span() == (4, 6)
assert number.search(text, 6, 10) is None
```

## 범위 시작에서 ^가 매치되지 않는 이유

`pos`가 문자열의 물리적 시작을 바꾸지는 않는다. `^`는 문자열 시작과, `re.MULTILINE`이 켜지면 줄 시작에서 동작한다. 선택 구간 자체를 새로운 문자열로 보고 시작 앵커를 적용할 때는 슬라이스를 사용한다.

```python
start = re.compile(r"^new")
assert start.search(text, 6) is None
assert start.search(text[6:]) is not None
```

| 기준 | 선택 |
| --- | --- |
| 결과를 원문에 하이라이트 | `pattern.search(text, pos, endpos)` |
| 잘라낸 구간에서 줄 시작이나 전체 일치 판단 | `text[pos:endpos]`를 정규식에 전달 |
| 범위에서 여러 일치와 위치 추출 | `pattern.finditer(text, pos, endpos)` |

Python 3.9.6에서 원문과 구간의 매치 위치, 범위 밖 매치, 시작 앵커 동작을 확인했다.

[Python Pattern.search와 Pattern.finditer](https://docs.python.org/3/library/re.html#regular-expression-objects)
