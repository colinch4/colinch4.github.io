---
layout: post
title: "Swift JSONDecoder에서 키를 못 찾을 때 — CodingKeys와 옵셔널"
description: "Swift JSONDecoder의 keyNotFound, typeMismatch, valueNotFound를 구별한다. snake_case와 약어가 포함된 키는 CodingKeys를 사용해 명시적으로 매핑한다."
date: 2026-12-14
permalink: /2026-12-14/swift-jsondecoder-codingkeys/
tags: [swift, jsondecoder, codable, codingkeys]
comments: true
share: true
---
![JSON 키와 값 확인. CodingKeys로 키 연결. 실패 시 codingPath 확인.](/assets/images/swift-jsondecoder-codingkeys.png)
JSON의 `profile_url`을 Swift의 `profileURL`로 읽을 때는 `CodingKeys`에 서버 키를 직접 적는다. 일괄 변환인 `.convertFromSnakeCase`는 `profile_url`의 약어를 `URL`로 추론하지 못한다. 키가 생략되거나 `null`일 수 있다는 API 계약이 있는 필드에 옵셔널을 쓴다.

응답에 키가 있는데도 디코딩에 실패하면 이름, 누락 여부, 실제 타입을 순서대로 확인한다.

## snake_case 키와 선택 필드 분리하기

아래 예제는 응답 키 두 개를 명시하고, 화면 표시 이름이 생략된 응답을 읽는다.

```swift
import Foundation

struct Profile: Decodable {
    let profileURL: String
    let displayName: String?

    enum CodingKeys: String, CodingKey {
        case profileURL = "profile_url"
        case displayName = "display_name"
    }
}

let data = Data(#"{"profile_url":"https://example.com/me"}"#.utf8)
let profile = try JSONDecoder().decode(Profile.self, from: data)
precondition(profile.profileURL == "https://example.com/me")
precondition(profile.displayName == nil)
```

| 디코딩 오류 | 확인할 내용 |
| --- | --- |
| `keyNotFound` | 필수 키가 존재하는지, 대소문자나 변환 규칙이 맞는지 |
| `valueNotFound` | 옵셔널이 아닌 필드에 `null`이 왔는지 |
| `typeMismatch` | 문자열 대신 숫자·배열 등 다른 타입이 왔는지 |
| `dataCorrupted` | JSON 문법 또는 사용자 정의 디코딩 규칙을 충족하는지 |

중첩된 응답에서는 오류의 `context.codingPath`를 보면 실패한 객체나 배열 위치를 좁힐 수 있다. 운영 로그에는 경로와 오류 타입처럼 재현에 필요한 값만 남기고 사용자 응답 전체는 기록하지 않는다. 새 모델로 전환할 때는 필수 키 누락, 타입 변경, 옵셔널 키 생략을 각각 별도 사례로 확인한다.

Swift 6.4에서 URL 키와 생략된 선택 필드가 예상대로 디코딩되는 것을 확인했다.

[Apple JSONDecoder](https://developer.apple.com/documentation/foundation/jsondecoder) · [snake_case 변환 규칙](https://developer.apple.com/documentation/foundation/jsondecoder/keydecodingstrategy-swift.enum/convertfromsnakecase)
