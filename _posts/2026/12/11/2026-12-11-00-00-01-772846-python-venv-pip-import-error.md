---
layout: post
title: "pip 설치 후 ModuleNotFoundError — Python 가상환경과 실행 경로 확인"
description: "Python venv에서 패키지 설치 뒤 ModuleNotFoundError가 발생하면 sys.executable과 pip 경로를 비교한다. Windows와 macOS·Linux에서 같은 인터프리터로 패키지를 설치하고 requirements.txt를 복원하는 방법을 설명한다."
date: 2026-12-11
permalink: /2026-12-11/python-venv-pip-import-error/
tags: [python, venv, pip, dependency-management]
comments: true
share: true
---
![같은 가상환경의 Python으로 설치·실행·의존성 확인을 하는 흐름](/assets/images/python-venv-pip-import-error.png)
설치 명령과 실행 명령이 같은 가상환경의 Python을 가리키는지 확인한다.

`pip install`은 성공했는데 앱에서 `ModuleNotFoundError`가 난다면, 두 명령이 사용하는 Python 경로부터 비교한다. 가상환경을 켰더라도 IDE의 실행 버튼은 별도 인터프리터로 앱을 띄울 수 있다. 설치와 실행 모두 `.venv`의 Python 경로를 명시하면 이 원인을 빠르게 좁힐 수 있다.

## 패키지를 설치한 Python과 실행하는 Python이 같은지 확인하기

프로젝트 폴더에서 macOS·Linux는 `python3 -m venv .venv`, Windows PowerShell은 `py -3 -m venv .venv`를 실행한다. 프로젝트에 지정된 Python 버전이 있다면 그 버전으로 환경을 만든다. 기존 프로젝트가 `virtualenv`를 요구한다면 `python -m virtualenv .venv`로 만든 뒤 같은 방식으로 경로를 확인한다.

| 확인할 항목 | macOS·Linux | Windows PowerShell |
| --- | --- | --- |
| 앱을 실행할 Python | `./.venv/bin/python -c "import sys; print(sys.executable)"` | `& .\.venv\Scripts\python.exe -c "import sys; print(sys.executable)"` |
| 설치에 쓰일 pip | `./.venv/bin/python -m pip --version` | `& .\.venv\Scripts\python.exe -m pip --version` |
| 의존성 복원 | `./.venv/bin/python -m pip install -r requirements.txt` | `& .\.venv\Scripts\python.exe -m pip install -r requirements.txt` |

예를 들어 실행 경로는 프로젝트의 `.venv`인데 기존 `pip --version`에는 시스템 경로가 나온다면, 그 `pip`가 설치한 패키지는 가상환경에서 보이지 않을 수 있다. 위 표처럼 **가상환경 Python의 `-m pip`**로 설치한 뒤 동일한 Python으로 앱을 실행한다. IDE도 첫 행에 출력된 경로로 바꾼다. 활성화 스크립트를 실행하기 어려운 PowerShell에서도 이 방식은 쓸 수 있다.

로컬 macOS의 Python 3.9.6에서는 활성화 없이 `.venv/bin/python`을 실행해 Python과 pip가 같은 `.venv` 경로를 쓰는지 확인했다. PowerShell 명령은 Windows 실행 파일 경로에 맞춘 별도 예시다.

## 환경이 맞는데도 import가 실패할 때

패키지를 설치하는 이름과 코드에서 가져오는 이름을 비교한다. 예를 들어 설치 이름은 `beautifulsoup4`고 가져오는 이름은 `bs4`다. 아래 명령은 이미 이 의존성을 설치한 환경에서 실제 모듈 경로를 출력한다.

```bash
./.venv/bin/python -c "import bs4; print(bs4.__file__)"
./.venv/bin/python -m pip check
```

Windows에서는 앞의 실행 경로만 표의 PowerShell 형식으로 바꾼다. `pip check`는 설치된 패키지의 의존성 충돌을 확인한다. 패키지가 설치됐는지는 같은 Python에서 `-m pip show beautifulsoup4`로 확인하고, 실제 모듈 경로는 앞의 `import bs4` 명령으로 확인한다. 프로젝트 폴더에 `bs4.py`처럼 모듈과 이름이 같은 파일이 있으면 출력 경로가 가상환경 밖을 가리킬 수 있다.

## 의존성 기록과 복원

기존 `requirements.txt`가 있다면 그 파일에서 복원한다. 파일이 없고 현재 환경을 기록해야 한다면 `./.venv/bin/python -m pip freeze > requirements.snapshot.txt`로 스냅샷을 만든다. `freeze`는 설치된 간접 의존성도 기록하므로, 이미 관리 중인 의존성 파일을 덮어쓰기 전에 차이를 확인한다. 운영체제나 Python 버전이 바뀌면 먼저 새 가상환경을 만들고 의존성을 다시 설치한다.

[Python venv 공식 문서](https://docs.python.org/3/library/venv.html) · [Python Packaging 패키지 설치 가이드](https://packaging.python.org/en/latest/tutorials/installing-packages/)
