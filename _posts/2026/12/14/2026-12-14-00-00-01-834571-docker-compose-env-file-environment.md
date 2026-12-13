---
layout: post
title: "Docker Compose 환경 변수가 비는 이유 — .env와 env_file 차이"
description: "Compose의 .env와 --env-file은 값 치환에, 서비스의 env_file과 environment는 컨테이너 변수 설정에 쓰인다. Python에서 누락과 빈 문자열을 구별하는 예제를 제공한다."
date: 2026-12-14
permalink: /2026-12-14/docker-compose-env-file-environment/
tags: [docker, compose, environment, python]
comments: true
share: true
---
![Compose 파일에서 값을 치환하는 단계와 컨테이너에 변수를 넣는 단계](/assets/images/docker-compose-env-file-environment.png)
설정에 쓸 값과 컨테이너에 전달할 값은 각각 다른 명령으로 확인한다.

Docker Compose에서 프로젝트 `.env`에 값을 적어도 컨테이너의 `os.getenv()`에서 그 값을 바로 읽을 수는 없다. `.env`는 Compose 설정의 `${APP_MODE}`에 넣을 값을 제공한다. 컨테이너에 변수를 전달하려면 서비스의 `environment`에서 참조하거나, 서비스의 `env_file`에 변수가 담긴 파일을 지정한다.

| 설정 | 값이 쓰이는 곳 |
| --- | --- |
| 프로젝트 `.env` 또는 `docker compose --env-file …` | Compose 설정 파일의 변수 치환 |
| 서비스의 `env_file` 또는 `environment` | 컨테이너 프로세스의 환경 변수 |
| `docker run -e APP_MODE` | Docker CLI를 실행한 셸에서 내보낸 값을 컨테이너에 전달 |
| Dockerfile의 `ENV` | 이미지의 기본 환경 변수. 실행 시 재정의 가능 |

## 같은 변수에 값이 두 개면 무엇이 들어가나

가상의 개발 설정에서 프로젝트 `.env`에는 `APP_MODE=preview`를, `app.env`에는 `APP_MODE=from-file`을 적는다. 아래처럼 `environment`와 `env_file`이 같은 키를 설정하면 `environment`가 우선한다.

```yaml
services:
  app:
    image: python:3.13-slim
    env_file:
      - ./app.env
    environment:
      APP_MODE: "${APP_MODE:-local}"
```

다음 명령에서 첫 줄은 **치환에 쓰인 값**, 두 번째 줄은 **컨테이너에서 읽은 값**을 확인한다. 셸에 `APP_MODE`를 따로 내보내지 않았다면 두 번째 명령의 예상 출력은 `'preview'`다. 세 번째 명령은 Compose를 거치지 않고 셸의 값을 직접 전달한다.

```bash
docker compose config --environment | grep '^APP_MODE='
docker compose run --rm app python -c 'import os; print(repr(os.getenv("APP_MODE")))'
APP_MODE=local docker run --rm -e APP_MODE python:3.13-slim python -c 'import os; print(repr(os.getenv("APP_MODE")))'
```

## Python에서 아직 None이 나오는 경우

`None`은 프로세스 환경에 키가 없다는 뜻이다. `''`는 키가 있지만 값이 빈 문자열이라는 뜻이다. 실행에 꼭 필요한 값은 두 경우를 구분해 빠르게 오류를 내도록 구성한다.

```python
import os

mode = os.getenv("APP_MODE")
if mode is None:
    raise SystemExit("APP_MODE is missing")
if mode == "":
    raise SystemExit("APP_MODE is empty")
print(mode)
```

로컬 Python에서 누락, 빈 문자열, 정상 값의 세 경로를 확인했다. Compose 예제는 셸 문법과 YAML 구조를 검사했다. 위 진단 명령은 예제처럼 공개해도 되는 설정값에만 사용한다.

[Docker Compose 변수 치환](https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/) · [Compose 환경 변수 우선순위](https://docs.docker.com/compose/how-tos/environment-variables/envvars-precedence/) · [Docker run 환경 변수](https://docs.docker.com/reference/cli/docker/container/run/#set-environment-variables--e---env---env-file)
