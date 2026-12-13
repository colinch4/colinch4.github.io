---
layout: post
title: "Python에서 첫 조건 일치를 찾는 법 — 리스트, 제너레이터, for-else"
description: "Python에서 첫 항목만 찾을 때 next와 제너레이터를 사용한다. 모든 결과를 다시 쓰는 경우와 실패 시 처리해야 하는 경우를 실행 가능한 예제로 비교한다."
date: 2026-12-14
permalink: /2026-12-14/python-generator-for-else/
tags: [python, generator, list-comprehension, for-else]
comments: true
share: true
---
![필요한 반복 결과. 첫 값만 → next(). 전체 재사용 → 리스트.](/assets/images/python-generator-for-else.png)
첫 번째 조건 일치만 필요하면 `next(제너레이터, 기본값)`을 쓴다. 결과를 여러 번 순회하거나 인덱스로 꺼낼 때는 리스트로 만든다. 검사 중에 처리할 일이 있고 끝까지 일치가 없었을 때만 별도 작업을 해야 한다면 `for ... else`가 적합하다.

리스트는 결과를 모아 여러 번 쓸 때, 제너레이터는 항목을 하나씩 소비할 때 선택한다.

| 상황 | 사용할 표현 | 결과가 없을 때 |
| --- | --- | --- |
| 성공한 첫 작업 번호 | `next((...), None)` | `None` |
| 완료된 작업 번호를 여러 번 사용 | `[...]` | 빈 리스트 |
| 결과를 고정된 순서로 전달 | `tuple(...)` | 빈 튜플 |
| 일치하는 항목을 직접 검사·처리 | `for ... else` | `else` 실행 |

## 처음 일치한 항목만 읽기

같은 작업 목록에서 성공 번호 전체와 첫 번호를 각각 구한다. 이 예제에서 작업 번호는 정수이므로 `None`이 실제 작업 번호와 충돌하지 않는다.

```python
jobs = [(14, "failed"), (18, "ok"), (27, "ok")]

done = [job_id for job_id, state in jobs if state == "ok"]
stream = (job_id for job_id, state in jobs if state == "ok")

assert done == [18, 27]
assert next(stream, None) == 18
assert tuple(stream) == (27,)
assert next(stream, None) is None
```

`next()`로 소비한 18은 같은 제너레이터에서 다시 나오지 않는다. 첫 항목 뒤의 결과가 필요하면 같은 반복자를 이어 읽고, 전체를 처음부터 다시 사용하려면 원본에서 새 반복자를 만들거나 리스트를 보관한다.

## for-else 블록은 언제 실행되나

아래 함수의 `else`는 `for`와 같은 깊이에 있다. 목록을 다 돌아도 실패가 없으면 실행한다. 빈 목록도 순회가 정상 종료되므로 같은 처리를 한다.

```python
def first_failure(jobs):
    for job_id, state in jobs:
        if state == "failed":
            break
    else:
        return None
    return job_id

assert first_failure(jobs) == 14
assert first_failure([(18, "ok")]) is None
assert first_failure([]) is None
```

에러나 조기 `return`이 발생하면 반복문의 `else`에 도달하지 않는다. 값 하나만 꺼내는 작업에는 `next`가 짧고, 항목마다 결과 확인이나 기록이 필요한 작업에는 명시적인 루프가 읽기 쉽다.

Python 3.9.6에서 코드 블록을 이어 실행해 첫 일치, 남은 값, 빈 입력의 결과를 확인했다.

[Python 반복문의 else 절](https://docs.python.org/3/tutorial/controlflow.html#else-clauses-on-loops) · [Python 제너레이터 표현식](https://docs.python.org/3/howto/functional.html#generator-expressions-and-list-comprehensions)
