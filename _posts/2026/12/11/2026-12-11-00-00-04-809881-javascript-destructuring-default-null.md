---
layout: post
title: "JavaScript 구조 분해 할당 — 기본값이 null에서 동작하지 않는 이유"
description: "JavaScript 객체·배열 구조 분해에서 별칭, 기본값, 나머지 값을 사용한다. 함수 인자가 생략되거나 API 필드에 null이 올 때의 차이를 예제로 확인한다."
date: 2026-12-11
permalink: /2026-12-11/javascript-destructuring-default-null/
tags: [javascript, destructuring, arrays, objects]
comments: true
share: true
---
![JavaScript 구조 분해에서 누락 값은 기본값으로 바뀌고 null과 0은 유지되는 예](/assets/images/javascript-destructuring-default-null.png)
구조 분해의 기본값은 값이 `undefined`일 때 쓰인다.

객체 구조 분해에서 `const { retries = 3 } = config`라고 하면 속성이 없거나 `undefined`일 때 3이 들어간다. API가 `null`을 보내면 `retries`는 그대로 `null`이다. 두 값 모두 기본값으로 처리하려면 값을 꺼낸 뒤 `??`를 쓴다.

| 입력 | `const { retries = 3 } = config`의 결과 |
| --- | --- |
| `{}` 또는 `{ retries: undefined }` | `3` |
| `{ retries: null }` | `null` |
| `{ retries: 0 }` | `0` |

## 객체에서 별칭과 나머지 속성 가져오기

아래 예제는 API의 `user_id`를 코드 안에서 `userId`로 부르고, 나머지 속성을 별도 객체에 담는다.

```js
const response = { user_id: "u-42", retries: null, mode: "preview" };
const { user_id: userId, retries = 3, ...options } = response;
const resolvedRetries = retries ?? 3;

console.log(userId, retries, resolvedRetries, options.mode);
// u-42 null 3 preview
console.log(({ retries: 0 }).retries ?? 3);
// 0
```

`??`는 0을 그대로 두므로, 재시도를 비활성화하는 0이 유효한 설정이라면 `||`보다 의도를 정확히 표현한다. `...options`는 이미 꺼낸 키를 제외한 속성으로 새 객체를 만들며, 중첩 객체까지 복제하지는 않는다.

## 함수 인자가 생략되거나 null이면 어떻게 되나

인자를 생략하는 호출을 지원하려면 매개변수에 `= {}`를 붙인다. 호출자가 실제로 `null`을 넘길 수 있다면 먼저 `input ?? {}`로 맞춘 뒤 구조 분해한다.

```js
function readMode(input) {
  const { mode = "preview" } = input ?? {};
  return mode;
}

const [first, , third = "missing", ...remaining] = ["a", "b"];
console.log(readMode(), readMode(null), readMode({ mode: "live" }));
// preview preview live
console.log(first, third, remaining);
// a missing []
```

객체는 키 이름으로, 배열은 위치 순서로 값을 고른다. 위 예제에서 빈 쉼표 자리는 두 번째 요소를 건너뛴다. 이미 선언된 변수에 객체 구조 분해로 다시 대입할 때는 `({ mode } = config)`처럼 괄호로 감싸 블록으로 해석되지 않게 한다.

두 예제를 Node.js 24에서 실행했다. `null`은 구조 분해 기본값으로 바뀌지 않았고, 이어서 `??`로 처리한 값은 3이었다. 0은 그대로 유지됐다.

[MDN JavaScript 구조 분해 문서](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Operators/Destructuring)
