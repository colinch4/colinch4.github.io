---
layout: post
title: "Java8 null 대신 Optional"
description: "null 대신 Optional 형식 시스템에 구멍을 만든다. null이 아닌 값으로 Optional 만들기 null값으로 Optional 만들기 위 코드는 컴파일되지 않는다. map 연산의 결과는 Optional > 형식의 객체다. 다음과 같이 구현해야 한다."
date: 2021-06-09
tags: [java]
comments: true
share: true
---

null 대신 Optional
------------------

## 값이 없는 상황을 어떻게 처리할까?

## null 때문에 발생하는 문제

-	에러의 근원이다.
-	코드를 어지럽힌다.
-	아무 의미가 없다.
-	자바 철학에 위배된다.
-	형식 시스템에 구멍을 만든다.

## Optional 클래스 소개

![Optional 클래스 소개](http://drive.google.com/uc?export=view&id=0ByLqiEM75qEzamtQLUltekcwems)

## Optional 적용 패턴

## Optional 객체 만들기

-	빈 Optional

```java
Optional<Car> optCar = Optional.empty();
```

-	null이 아닌 값으로 Optional 만들기

```java
Optional<Car> optCar = Optional.of(car);
```

-	null값으로 Optional 만들기

```java
Optional<Car> optCar = Optional.ofNullable(car);
```

## 맵으로 Optional의 값을 추출하고 변환하기

```java
// 기존 코드
String name = null;
if(insurance != null) {
  name = insurance.getName();
}

// Optional 사용 코드
Optional<Insurance> optlnsurance = Optional .ofNullable(insurance);
Optional<String> name = optlnsurance.map(Insurance::getName);
```

## flatMap으로 Optional 객체 연결

```java
Optional<Person> optPerson = Optional.of(person);
Optional<String> name =
    optPerson.map(Person::getCar)
        .map(Car::getlnsurance)
        .map(Insurance::getName);
```

-	위 코드는 컴파일되지 않는다. map 연산의 결과는 Optional<Optional<Car>> 형식의 객체다.

-	다음과 같이 구현해야 한다.

```java
public String getCarlnsuranceName(Optional<Person> person) {
  return person.flatMap(Person::getCar)
               .flatMap(Car::getlnsurance)
               .map(Insurance::getName)
               .orElse("Unknown");
}
```

-	따라서 flatMap 연산으로 Optional을 평준화한다. 평준화 과정이란 이론적으로 두 Optional을 합치는 기능을 수행하면서 둘 중 하나라도 null이면 빈 Optional을 생성하는 연산이다.

![Optional](http://drive.google.com/uc?export=view&id=0ByLqiEM75qEzNHBNNWFHbWotRGM)

## Optional 클래스의 메서드

![Optional 클래스의 메서드](http://drive.google.com/uc?export=view&id=0ByLqiEM75qEzaW1HZlJEblRoVmc)
