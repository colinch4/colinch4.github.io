---
layout: post
title: "Python re.findall과 re.finditer 차이 — 문자열, 튜플, 위치"
description: "파이썬 re에서 첫 매치, 전체 문자열 목록, 캡처 그룹과 위치 중 무엇이 필요한지에 따라 search·match·fullmatch·findall·finditer를 고른다."
date: 2026-12-11
permalink: /2026-12-11/python-regex-findall-finditer/
tags: [python, regex, findall, finditer]
comments: true
share: true
---
![첫 일치, 모든 일치 문자열, 일치 위치에 대응하는 Python re 함수](/assets/images/python-regex-findall-finditer.png)
찾은 값과 위치가 모두 필요하면 `finditer()`로 매치 객체를 받는다.

`re.findall()` 결과가 문자열 목록에서 튜플 목록으로 바뀌었다면 패턴의 캡처 괄호를 세어 본다. 캡처 그룹이 0개면 전체 일치 문자열, 1개면 그 그룹의 문자열, 2개 이상이면 그룹별 문자열을 담은 튜플이 나온다. 그룹 개수와 관계없이 전체 일치와 위치가 필요하면 `finditer()`에 `group(0)`과 `span()`을 쓴다.

| 필요한 결과 | 함수 | 일치가 없을 때 |
| --- | --- | --- |
| 아무 위치에서 첫 일치 | `re.search()` | `None` |
| 문자열 시작 위치에서 일치 | `re.match()` | `None` |
| 문자열 전체가 패턴에 맞는지 확인 | `re.fullmatch()` | `None` |
| 모든 일치 값 | `re.findall()` | 빈 리스트 |
| 모든 일치 값과 위치 | `re.finditer()` | 항목이 없는 반복자 |

## findall이 문자열 대신 튜플을 반환하는 조건

아래 예제는 공백으로 구분된 `키=숫자` 항목을 찾는다. 값만 모으거나 키와 값을 나눌 때는 캡처 수를 조정할 수 있다.

```python
import re

text = "width=20 height=10"

assert re.findall(r"[a-z]+=[0-9]+", text) == ["width=20", "height=10"]
assert re.findall(r"[a-z]+=([0-9]+)", text) == ["20", "10"]
assert re.findall(r"([a-z]+)=([0-9]+)", text) == [
    ("width", "20"),
    ("height", "10"),
]
```

패턴을 묶기 위한 괄호라면 `(?:…)`로 쓰면 된다. 예를 들어 `r"(?:width|height)=[0-9]+"`는 두 키 중 하나를 찾으면서도 `findall()`이 전체 항목을 반환하게 한다. 대소문자 차이를 무시하려면 필요한 호출에 `flags=re.IGNORECASE`를 건다.

## 추출한 값의 위치까지 남기기

이름을 붙인 그룹으로 키와 숫자를 꺼내고, 원문에서 각 항목이 차지하는 범위를 확인한다. 이 코드는 앞 예제의 `text`에 이어 실행한다.

```python
pattern = r"(?P<key>[a-z]+)=(?P<value>[0-9]+)"
items = [
    (m.group("key"), int(m.group("value")), m.span())
    for m in re.finditer(pattern, text)
]

assert items == [("width", 20, (0, 8)), ("height", 10, (9, 18))]
first = re.search(pattern, text)
assert first is not None and first.group(0) == "width=20"
assert re.fullmatch(pattern, text) is None
```

`span()`의 끝 인덱스는 포함하지 않는다. 첫 항목의 범위가 `(0, 8)`이면 `text[0:8]`이 그 항목이다. 입력 한 칸 전체를 검증할 때는 우연히 부분 문자열이 일치하는 경우를 걸러낼 수 있도록 `fullmatch()`를 쓴다. 기본적으로 전체 검색은 서로 겹치지 않는 일치를 반환한다.

두 코드 블록을 Python 3.9.6에서 이어서 실행해 문자열 목록, 튜플 목록, 두 일치 범위가 `assert`의 예상값과 일치하는 것을 확인했다.

[Python 정규식 공식 문서](https://docs.python.org/3/library/re.html)
