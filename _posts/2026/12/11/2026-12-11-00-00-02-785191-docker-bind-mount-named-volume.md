---
layout: post
title: "Docker bind mount와 volume 차이 — 호스트 파일 공유와 데이터 보존"
description: "Docker 컨테이너에서 호스트 파일을 읽는 bind mount와 컨테이너 교체 뒤 데이터를 보존하는 named volume을 비교한다. CLI와 Python SDK 예제로 경로, 권한, 읽기 전용 설정을 확인한다."
date: 2026-12-11
permalink: /2026-12-11/docker-bind-mount-named-volume/
tags: [docker, python, storage, containers]
comments: true
share: true
---
![호스트 디렉터리와 Docker 관리 볼륨이 각각 컨테이너에 연결되는 구조](/assets/images/docker-bind-mount-named-volume.png)
호스트 파일을 직접 편집하려면 bind mount를, 앱이 관리하는 데이터를 컨테이너 교체 뒤에도 쓰려면 named volume을 고른다.

| 필요한 일 | 연결 방식 | 확인할 값 |
| --- | --- | --- |
| 로컬 설정 파일이나 소스 코드를 컨테이너에서 읽기 | Bind mount | Docker 데몬이 보는 절대 경로와 읽기 전용 여부 |
| 데이터베이스나 앱 파일을 새 컨테이너에서 다시 사용하기 | Named volume | 새 컨테이너에 지정한 볼륨 이름과 대상 경로 |
| 컨테이너에서 결과 파일 하나만 꺼내기 | `docker cp` | 복사 원본과 대상. 이후 변경은 서로 반영되지 않는다. |

bind mount는 호스트 경로를 컨테이너에 연결하고, named volume은 Docker가 이름으로 관리하는 저장소를 연결한다. 컨테이너를 교체할 때 전자는 원본 경로를, 후자는 볼륨 이름을 다시 지정한다.

## Bind mount로 호스트 파일 읽기

로컬 Docker 데몬과 Bash 계열 셸을 사용한다는 가정이다. 임시 폴더에 만든 파일을 컨테이너의 `/host-input`에서 읽는다.

```bash
sample_dir="$(mktemp -d)"
printf '%s\n' 'from host' > "$sample_dir/message.txt"
docker run --rm \
  --mount "type=bind,src=$sample_dir,dst=/host-input,readonly" \
  alpine:3 cat /host-input/message.txt
```

예상 출력은 `from host`다. `--mount`는 기본적으로 존재하지 않는 원본 경로를 오류로 알려 준다. 반면 `-v`는 없는 호스트 경로를 디렉터리로 만들 수 있어 오타가 빈 폴더처럼 보이기도 한다. 원격 데몬을 사용한다면 경로는 CLI를 실행하는 PC 기준이 아니라 **Docker 데몬이 실행되는 호스트 기준**이다. Docker Desktop에서 임시 폴더가 공유되지 않는다면 이미 공유한 프로젝트 아래에 테스트 폴더를 만들어 확인한다.

## Named volume에 기록하고 새 컨테이너에서 읽기

이 예제는 별도 이름의 테스트용 볼륨을 만든다. 첫 컨테이너는 데이터를 기록하고 종료한다. 두 번째 컨테이너는 같은 볼륨을 읽는다.

```bash
demo_volume="colin-mount-demo-$$"
docker volume create "$demo_volume"
docker run --rm --mount "type=volume,src=$demo_volume,dst=/data" \
  alpine:3 sh -c 'echo "kept in volume" > /data/message.txt'
docker run --rm --mount "type=volume,src=$demo_volume,dst=/data,readonly" \
  alpine:3 cat /data/message.txt
```

예상 출력은 `kept in volume`이다. `--rm`으로 컨테이너를 지워도 이 named volume은 남는다. 데이터베이스용 볼륨은 컨테이너와 별도로 백업해야 한다. 사용 중인 컨테이너에서 `docker inspect 컨테이너이름`의 `Mounts`를 보면 `Type`, `Source` 또는 `Name`, `Destination`, `RW`를 확인할 수 있다.

## Python 코드에서 같은 bind mount 전달하기

Python SDK의 `volumes`에서 키는 원본 경로, `bind`는 컨테이너 안의 경로, `mode`는 접근 모드다. 앞에서 만든 테스트 폴더를 환경 변수로 전달한다.

```python
import os
import docker

source = os.environ["DEMO_INPUT_DIR"]
client = docker.from_env()
try:
    result = client.containers.run(
        "alpine:3",
        ["cat", "/host-input/message.txt"],
        volumes={source: {"bind": "/host-input", "mode": "ro"}},
        remove=True,
    )
finally:
    client.close()
print(result.decode().strip())
```

예를 들어 위 코드를 `mount_demo.py`로 저장했다면 SDK가 설치된 환경에서 `DEMO_INPUT_DIR="$sample_dir" python mount_demo.py`를 실행한다. 쓰기가 실패하면 읽기 전용 설정부터 확인하고, 읽기·쓰기가 허용된 마운트라면 컨테이너 프로세스의 사용자와 호스트 디렉터리 권한을 비교한다. 마운트 직후 이미지에 있던 파일이 사라져 보인다면 대상 경로를 마운트가 가린 것인지 확인한다.

두 CLI 예제는 Bash 문법을 검사했고, 마운트 옵션과 예상 결과는 공식 문서와 대조했다. Docker 데몬에서 실행할 때는 예제의 출력과 `Mounts` 값을 확인한다.

[Docker bind mount 문서](https://docs.docker.com/engine/storage/bind-mounts/) · [Docker volume 문서](https://docs.docker.com/engine/storage/volumes/) · [Docker SDK for Python 문서](https://docker-py.readthedocs.io/en/stable/containers.html)
