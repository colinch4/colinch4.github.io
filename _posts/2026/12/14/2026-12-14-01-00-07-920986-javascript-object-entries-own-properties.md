---
layout: post
title: "JavaScript 객체 순회에서 상속 키가 섞일 때 — Object.entries와 for...in"
description: "JavaScript에서 상속된 키를 제외하고 JSON 필드와 같은 객체 자체의 열거 가능한 키·값만 순회한다. Object.entries와 Object.hasOwn의 결과를 비교한다."
date: 2026-12-14
permalink: /2026-12-14/javascript-object-entries-own-properties/
tags: [javascript, object, entries, prototype]
comments: true
share: true
---
![객체에서 키·값 읽기. 자체 키 → Object.entries. 상속 키 포함 → for...in.](/assets/images/javascript-object-entries-own-properties.png)
JavaScript 객체에 실제로 저장된 열거 가능한 문자열 키와 값만 처리하려면 `Object.entries()`를 사용한다. `for...in`은 조건에 맞는 상속 키도 순회한다. 기존 `for...in` 루프를 유지해야 한다면 `Object.hasOwn(obj, key)`로 자체 키를 확인한다.

키가 데이터에 직접 속하는지, 프로토타입에서 상속됐는지 확인한다.

## 상속된 기본값이 왜 섞이나

프로토타입에 공통 기본값이 있고, 저장할 사용자 설정에는 변경값만 있는 상황을 재현했다. 마지막 두 출력이 같으면 상속 키를 걸러낸 것이다.

```javascript
const settings = Object.create({ theme: "light" });
settings.zoom = 125;

const all = [];
const own = [];
for (const key in settings) {
  all.push(key);
  if (Object.hasOwn(settings, key)) own.push(key);
}

console.log(all);                       // ["zoom", "theme"]
console.log(own);                       // ["zoom"]
console.log(Object.entries(settings));  // [["zoom", 125]]
```

| 필요한 결과 | 사용할 방법 |
| --- | --- |
| 자체 열거 가능 문자열 키 | `Object.keys(obj)` |
| 해당 키와 값 | `Object.entries(obj)` |
| 프로토타입을 포함한 열거 가능 문자열 키 | `for...in` |
| 심볼과 열거 불가능한 자체 키도 포함 | `Reflect.ownKeys(obj)` |

키가 존재하는지만 확인하는 경우에는 `Object.hasOwn(obj, key)`를 직접 쓴다. `value === undefined`를 검사하면 값으로 `undefined`를 저장한 키와 없는 키를 구별할 수 없다. 배열을 순서대로 순회해 요소 값만 읽으려면 `for...of`를 쓴다.

Node.js 24에서 세 출력이 주석의 값과 일치하는 것을 확인했다.

[MDN 객체 속성의 열거 가능성과 소유권](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Enumerability_and_ownership_of_properties) · [MDN Object.hasOwn](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Object/hasOwn)
