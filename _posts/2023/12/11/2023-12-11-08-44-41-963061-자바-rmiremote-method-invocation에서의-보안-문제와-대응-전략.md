---
layout: post
title: "자바 RMI(Remote Method Invocation)에서의 보안 문제와 대응 전략"
description: "자바 RMI(Remote Method Invocation)은 분산 시스템에서 객체 간 상호 작용을 허용하는 자바 기술이다. 하지만 RMI 시스템에서 보안 문제가 발생할 수 있으며, 이에 대한 적절한 대응이 필요하다."
date: 2023-12-11
tags: [java]
comments: true
share: true
noindex: true
---

자바 RMI(Remote Method Invocation)은 분산 시스템에서 객체 간 상호 작용을 허용하는 자바 기술이다. 하지만 RMI 시스템에서 보안 문제가 발생할 수 있으며, 이에 대한 적절한 대응이 필요하다. 

## 1. 보안 취약점

### 1.1 객체 간 통신의 미인증성

RMI는 객체 간 통신을 위해 Java의 직렬화를 사용하며, 이로 인해 악의적인 객체가 전달될 수 있는 위험이 있다.

### 1.2 악성 코드의 실행

RMI를 통해 전달되는 객체가 악의적인 코드를 포함할 수 있어, 악성 코드의 실행이 가능하다.

### 1.3 자원 노출

RMI 레지스트리에 노출된 객체들은 악의적인 공격자의 공격 대상이 될 수 있다.

## 2. 대응 전략

### 2.1 SSL을 이용한 통신 보안

RMI 통신에 SSL(보안 소켓 계층)을 적용하여 통신 구간 보안을 강화한다.

### 2.2 RMI Registry의 액세스 제어

RMI Registry에 대한 악의적인 액세스를 막기 위해 액세스 제어 목록을 설정한다.

### 2.3 객체 직렬화 필터링

객체 직렬화 필터를 사용하여 악의적인 객체 전송을 방지한다.

### 2.4 클래스 로딩 제어

RMI 서버에서 클래스 로딩을 제어하여 보안 문제를 예방한다.

## 참고 자료

- Oracle. "Remote Method Invocation (RMI)." [링크](https://docs.oracle.com/javase/tutorial/rmi/index.html)
