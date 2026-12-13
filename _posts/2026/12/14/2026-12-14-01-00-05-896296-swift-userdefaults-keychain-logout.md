---
layout: post
title: "Swift 로그아웃 후 자동 로그인 문제 — UserDefaults와 Keychain 구분"
description: "Swift 앱에서 로그아웃할 때 UserDefaults의 표시 설정, Keychain의 계정별 토큰, 메모리 세션을 어떤 순서로 정리하고 재실행으로 확인하는지 설명한다."
date: 2026-12-14
permalink: /2026-12-14/swift-userdefaults-keychain-logout/
tags: [swift, ios, userdefaults, keychain]
comments: true
share: true
---
![로그아웃 요청. 토큰과 메모리 세션 정리. 앱 재실행 후 로그인 화면 확인.](/assets/images/swift-userdefaults-keychain-logout.png)
Swift 앱의 토큰은 Keychain에서 계정과 서비스 범위로 찾아 지우고, 메모리의 인증 상태와 갱신 요청도 정리한다. UserDefaults에는 화면 설정처럼 비밀이 아닌 값을 두고, 로그아웃 뒤 사라져야 하는 키만 `removeObject(forKey:)`로 지운다. 서버가 세션 폐기 API를 제공하면 해당 기기에서의 삭제와 서버 세션 폐기를 각각 처리한다.

로그아웃 후에도 남는 데이터가 설정인지, 비밀 값인지, 실행 중인 세션인지 확인한다.

| 저장 위치 | 예 | 로그아웃 때 확인할 일 |
| --- | --- | --- |
| UserDefaults | 테마, 마지막 표시 탭, 활성 계정 식별자 | 계정 상태 키만 삭제하고 앱 전체 설정 유지 |
| Keychain | 리프레시 토큰 | 현재 서비스·계정의 항목 삭제 |
| 메모리 | 액세스 토큰, 갱신 요청 | 남은 요청을 취소하고 새 세션 생성 차단 |

## 기본값과 저장값 구분하기

아래 Swift 예제는 별도 테스트 도메인에서 키 하나의 삭제가 다른 설정을 건드리지 않는지 확인한다.

```swift
import Foundation

let name = "example.logout-test." + UUID().uuidString
let defaults = UserDefaults(suiteName: name)!
defaults.register(defaults: ["compactList": false])
defaults.set(true, forKey: "compactList")
defaults.set("local-test-account", forKey: "activeAccount")

defaults.removeObject(forKey: "activeAccount")
precondition(defaults.string(forKey: "activeAccount") == nil)
precondition(defaults.bool(forKey: "compactList"))

defaults.removeObject(forKey: "compactList")
precondition(defaults.bool(forKey: "compactList") == false)
defaults.removePersistentDomain(forName: name)
```

등록 기본값이 있는 키를 앱 도메인에서 지우면 읽을 때 등록값이 나타날 수 있다. 이 동작을 자동 로그인 상태 복원과 혼동하지 않도록 로그인 여부는 검증된 세션에서 결정한다.

## 재실행으로 확인할 항목

로그아웃 직후와 앱 강제 종료 후 각각 로그인 화면이 표시되는지, 같은 토큰으로 갱신 요청이 다시 발생하지 않는지 확인한다. 계정이 두 개면 로그아웃한 계정만 정리됐는지도 확인한다. 예제의 검증 범위는 UserDefaults이며, 실제 Keychain 동작과 서버 세션 폐기는 앱에서 확인한다.

Swift 6.4에서 테스트 도메인의 계정 키가 지워지고 등록 기본값이 읽히는 것을 확인했다.

[Apple UserDefaults](https://developer.apple.com/documentation/foundation/userdefaults) · [Apple Keychain Services](https://developer.apple.com/documentation/security/keychain-services)
