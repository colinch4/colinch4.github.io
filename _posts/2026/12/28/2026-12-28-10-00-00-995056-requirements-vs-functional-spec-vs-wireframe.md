---
layout: post
title: "요구사항 정의서 vs 기능명세서 vs 화면설계서 차이 — 실무 작성 항목 비교"
description: "요구사항 정의서, 기능명세서, 화면설계서의 핵심 질문과 작성 단위 차이, ISO/IEC/IEEE 29148 기준 필수 작성 항목 비교, 팀 규모별 문서 통합 기준을 정리한다."
date: 2026-12-28
permalink: /2026-12-28/requirements-vs-functional-spec-vs-wireframe/
tags: [기획, 개발, 용어정리, specification]
comments: true
share: true
---
![요구사항 정의서, 화면 설계서, 기능 명세서 역할 구분과 ID 추적 흐름](/assets/images/requirements-vs-functional-spec-vs-wireframe.svg)

요구사항 정의서·화면설계서·기능명세서는 작성 목적과 쪼개는 단위가 다르다. **요구사항 정의서(PRD/SRS)**는 "무엇을 왜 만드는가"를 요구사항 단위로 못 박아 프로젝트 범위를 확정하고, **화면설계서(Wireframe/스토리보드)**는 "사용자가 무엇을 보고 어떻게 조작하는가"를 화면 단위로 배치하며, **기능명세서(Functional Spec)**는 "어떤 입력과 조건에서 어떤 결과·예외가 나오는가"를 기능 단위로 정의한다. 5인 이하 소규모 팀이나 초기 MVP에서는 화면설계서 주석에 기능명세를 합쳐 2종으로 줄여도 되지만, 계약 범위 검증이나 QA 테스트 케이스(TC) 추적이 필요한 프로젝트라면 3종을 분리해 고유 ID(`REQ`·`SCR`·`FUNC`)로 엮어야 구현 누락과 추가 개발 분쟁을 막는다.

위 다이어그램은 세 산출물이 답하는 핵심 질문과 고유 ID 추적 연결을 보여준다. 아래 표는 실무에서 가장 자주 헷갈리는 목적·작성 단위·주 독자·누락 시 리스크를 비교한 기준이다.

| 비교 항목 | 요구사항 정의서 (PRD / SRS) | 화면설계서 (Wireframe / 스토리보드) | 기능명세서 (Functional Spec) |
| --- | --- | --- | --- |
| 답하는 핵심 질문 | 무엇을 왜 만들어야 하는가 | 사용자에게 어떻게 보이고 이동하는가 | 어떤 조건·규칙·예외로 동작하는가 |
| 작성 기준 단위 | 요구사항 ID (`REQ-001`) | 화면 ID (`SCR-010`) | 기능·API ID (`FUNC-010`) |
| 주 독자 | 발주처, PM, 기획자, 아키텍트 | UI/UX 디자이너, 프론트엔드 | 백엔드, 프론트엔드, QA 엔지니어 |
| 다루는 핵심 내용 | 범위(In/Out), 비기능 조건(NFR), 우선순위 | 정보 구조, 컴포넌트 배치, 화면 이동, UI 상태 | 입력 유효성, 처리 분기, 출력 포맷, 에러 코드 |
| 빠졌을 때 생기는 문제 | 범위 확장(Scope Creep)·견적 분쟁 | 레이아웃·동선 불일치로 재작업 증가 | 예외 처리 누락으로 QA 단계 수정 폭증 |

요구사항을 뽑기 전 현행 시스템과 목표 상태를 정리하는 단계가 필요하다면 [As-Is와 To-Be 뜻과 차이 — Gap 분석 절차와 업무 적용 기준](/2021-09-16/As-is-,-To-be/)에서 Gap 분석 순서를 선행해 확인한다.

## 문서별 필수 작성 항목과 표준 기준

요구사항 엔지니어링 국제 표준인 **ISO/IEC/IEEE 29148:2018**(구 IEEE 830-1998 대체)은 요구사항이 모호하지 않고 검증 가능(verifiable)해야 하며, 의무 사항(`shall`)과 권고(`should`)·허용(`may`)을 구분해 적도록 규정한다. 반면 화면설계서는 Nielsen Norman Group(NN/g) 기준에 따라 색상·타이포그래피보다 정보 계층과 동선(wireflow)을 우선 고정하는 저충실도(low-fidelity) 구조로 시작해 UI 설계 오류를 조기에 걸러낸다.

같은 **이메일 회원가입** 기능이라도 세 문서에 적히는 항목과 문장 형태는 완전히 달라진다.

| 문서 구분 | 필수 작성 항목 | 이메일 회원가입 작성 예시 |
| --- | --- | --- |
| 요구사항 정의서 | 요구사항 ID, 분류(대/중/소), 유형(FR/NFR), 상세 기술, 우선순위, 수용 기준 | `REQ-MEM-001` (FR/상): 사용자는 이메일과 비밀번호로 계정을 생성할 수 있어야 한다(`shall`). (NFR: 응답 500ms 이내) |
| 화면설계서 | 화면 ID, 와이어프레임 배치, 번호 주석(`A-1`), 화면 이동(Flow), UI 4상태 | `SCR-MEM-010`: 이메일·비밀번호 입력창과 `[인증번호 발송]` 버튼 배치. `Default`/`Focus`/`Error`/`Disabled` 4상태 정의 |
| 기능명세서 | 기능 ID, 입력 스펙(타입·길이·필수), 처리 로직, 출력, 예외·에러 코드, 권한 | `FUNC-MEM-010`: 비밀번호 8~64자 검증, 인증번호 유효시간 `180초`, 중복 이메일 요청 시 `409 Conflict` 및 안내 문구 반환 |

실무에서 가장 많이 빠뜨리는 영역은 두 가지다. 첫째, 화면설계서에 정상 화면(`Default`)만 그리고 입력 오류(`Error`)·로딩 중 중복 클릭 방지(`Disabled`)·빈 데이터(`Empty`) 상태를 빼먹는 경우다. 둘째, 기능명세서에 성공 경로만 적고 타임아웃·중복 요청·권한 불일치 같은 **예외 분기와 HTTP/비즈니스 에러 코드**를 비워 두는 경우다.

## ID 추적성 연결과 소규모 팀 통합 기준

세 문서를 따로 작성해 두고 서로 연결하지 않으면 요구사항이 바뀌었을 때 어느 화면과 API를 고쳐야 하는지 찾을 수 없다. 아래 YAML 구조처럼 요구사항·화면·기능 ID를 한 줄로 매핑하는 추적성 매트릭스(RTM)를 유지하면 변경 영향 범위를 바로 파악할 수 있다.

```yaml
requirement_id: REQ-MEM-001
type: FR
priority: Must
screen_refs:
  - screen_id: SCR-MEM-010
    states: [Default, Focus, Error, Disabled]
    flow_next: SCR-MEM-011
function_refs:
  - func_id: FUNC-MEM-010
    input_rules:
      email: rfc5322_format
      password_length: [8, 64]
      otp_ttl_seconds: 180
    exceptions:
      duplicate_email: 409_EMAIL_EXISTS
      otp_expired: 400_OTP_EXPIRED
```

항상 3종 문서를 물리적으로 쪼개야 하는 것은 아니다. 팀 규모와 계약 구조에 따라 아래 기준으로 분리 또는 통합을 결정한다.

- **3종 분리 필수**: SI·외주 용역 계약, 다수 팀(기획·디자인·백엔드·QA) 협업, 금융·의료 등 규제 감사 대상 프로젝트처럼 검수와 변경 관리 근거가 필요한 경우.
- **2종 통합 허용 (PRD + 스토리보드/기능명세 통합)**: 5인 이하 스타트업이나 내부 어드민 MVP처럼 동일 담당자가 기획과 화면을 맡을 때. 단, 통합하더라도 화면 주석 안에 입력 제약·권한·예외 케이스 표는 반드시 남겨야 개발 추측을 줄일 수 있다.
- **기능명세서·화면설계서로 대체 불가**: 요구사항 정의서(특히 비기능 요구사항인 동시 접속량·보안·백업 기준과 `Out of Scope` 범위)는 화면 주석만으로 대신할 수 없으므로 짧더라도 별도 섹션으로 유지한다.

## 발행 전 실무 점검 체크리스트

- 요구사항 정의서에 기능 요구사항(FR)뿐 아니라 응답 시간·권한·제외 범위(Out of Scope)까지 적혔는지 확인했다.
- 화면설계서 각 UI 요소 번호에 `Default` 외에 `Error`·`Disabled`·`Empty` 상태 정의가 포함됐는지 점검했다.
- 기능명세서에 정상 흐름과 함께 입력 경계값(최소/최대 길이, 유효시간) 및 실패 시 에러 코드·문구가 빠짐없이 들어갔는지 확인했다.
- 모든 화면 ID(`SCR`)와 기능 ID(`FUNC`)가 최소 1개 이상의 요구사항 ID(`REQ`)와 연결돼 범위 밖 기능(Over-engineering)이 없는지 대조했다.

시스템 설계·개발 용어와 인프라 문서는 [인프라·개발 기초 주제 모아보기](/topics/infra/)에서 이어서 확인할 수 있다.

[ISO/IEC/IEEE 29148:2018 Requirements Engineering 표준](https://www.iso.org/standard/72089.html) · [Nielsen Norman Group — Wireflows: A UX Deliverable for Workflows and Apps](https://www.nngroup.com/articles/wireflows/) · [Nielsen Norman Group — UX Prototypes: Low Fidelity vs. High Fidelity](https://www.nngroup.com/articles/ux-prototype-hi-lo-fidelity/)
