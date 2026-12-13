---
layout: post
title: "Docker 컨테이너에서 localhost 접속이 안 될 때 — 호스트와 서비스 주소 구분"
description: "Docker Compose에서 호스트는 공개 포트, 컨테이너끼리는 서비스 이름과 내부 포트를 쓴다. localhost 연결 거부를 요청 방향과 리스닝 주소로 진단한다."
date: 2026-12-14
permalink: /2026-12-14/docker-container-localhost-port/
tags: [docker, compose, networking, python]
comments: true
share: true
---
![호스트에서 공개 포트로, 컨테이너끼리는 서비스 이름과 내부 포트로 연결하는 구조](/assets/images/docker-container-localhost-port.png)
접속을 시작한 위치에 따라 같은 웹 서버의 주소가 달라진다.

Docker 컨테이너에서 `localhost`로 접속하면 기본 브리지 환경에서는 **그 컨테이너 자신**을 가리킨다. 호스트 브라우저에서 컨테이너로 접근할 때는 공개 포트를 쓰고, 같은 Compose 네트워크의 다른 컨테이너로 접근할 때는 서비스 이름과 내부 포트를 쓴다.

| 요청 방향 | 확인할 주소 |
| --- | --- |
| 호스트 → 컨테이너 | `127.0.0.1:8080`. Compose가 호스트 8080을 컨테이너 8000에 매핑한다. |
| 같은 Compose 네트워크의 컨테이너 → 컨테이너 | `web:8000`. 서비스 이름 `web`과 컨테이너 내부 포트다. |
| 컨테이너 → 호스트에서 실행 중인 서버 | Docker Desktop은 `host.docker.internal`. Linux Docker Engine에서는 `host-gateway`를 별도로 매핑한다. |

## Compose에서 두 방향을 같은 Python 서버로 비교하기

아래 내용을 `compose.yaml`에 저장한다. Python 서버가 컨테이너 내부의 `0.0.0.0:8000`에서 수신하고, 호스트에는 8080을 공개한다. 호스트의 8080이 이미 사용 중이면 매핑 왼쪽 포트만 바꾼다.

```yaml
services:
  web:
    image: python:3.13-slim
    command: ["python", "-m", "http.server", "8000", "--bind", "0.0.0.0"]
    ports:
      - "127.0.0.1:8080:8000"
  client:
    image: python:3.13-slim
    profiles: ["probe"]
```

같은 디렉터리에서 서버를 띄운다. 서버가 시작되면 두 요청 모두 HTTP 200을 출력하는 것이 예상 결과다.

```bash
docker compose up -d web
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8080/
docker compose run --rm client python -c 'from urllib.request import urlopen; print(urlopen("http://web:8000/", timeout=3).status)'
```

- 호스트에서만 실패하면 `docker compose port web 8000`으로 매핑을 확인한다.
- 컨테이너끼리만 실패하면 `web`이라는 이름, 내부 포트, 두 컨테이너가 공유하는 네트워크를 확인한다.
- 둘 다 실패하면 `docker compose logs web`에서 서버가 시작됐고 `0.0.0.0:8000`에 바인딩됐는지 확인한다.

## 컨테이너에서 호스트로 역방향 연결하기

Linux Docker Engine의 브리지 환경이라면 클라이언트 서비스에 `extra_hosts: ["host.docker.internal:host-gateway"]`를 추가하고 호스트 서버의 포트를 사용한다. 그 서버는 컨테이너가 접근하는 호스트 인터페이스에서 요청을 받을 수 있어야 한다. Linux에서 호스트 서버가 `127.0.0.1`에만 리스닝하면 브리지 게이트웨이 주소로 보낸 연결은 도달하지 않는다. `network_mode: host`를 택한 환경에서는 `ports`로 포트를 다시 매핑할 수 없고, 컨테이너 IP를 고정할 필요도 없다.

Python Docker SDK에서 같은 호스트 포트를 지정하려면 `client.containers.run()`의 `ports={"8000/tcp": ("127.0.0.1", 8080)}`를 사용한다. 사용자 정의 브리지에 붙이는 경우에는 `network`에 네트워크 이름을 넣는다. [Docker SDK 컨테이너 API](https://docker-py.readthedocs.io/en/stable/containers.html)

예제의 셸 문법과 YAML 구조를 검사했다. HTTP 응답은 Docker 실행 환경에서 확인할 값이다.

[Docker Compose 네트워크](https://docs.docker.com/compose/how-tos/networking/) · [Docker 포트 공개](https://docs.docker.com/engine/network/port-publishing/) · [Docker 호스트 네트워크](https://docs.docker.com/engine/network/drivers/host/)
