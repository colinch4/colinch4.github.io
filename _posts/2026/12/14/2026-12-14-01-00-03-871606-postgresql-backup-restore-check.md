---
layout: post
title: "PostgreSQL 백업 복원 검증 — 새 DB에서 pg_restore 결과 확인"
description: "Pyramid와 Tornado 서비스가 사용하는 PostgreSQL의 백업을 별도 DB에 복원한다. 종료 코드 외에 스키마, 주요 레코드, 첨부 파일을 확인하는 기준을 다룬다."
date: 2026-12-14
permalink: /2026-12-14/postgresql-backup-restore-check/
tags: [postgresql, backup, pg_restore, python]
comments: true
share: true
---
![원본 DB에서 덤프 생성. 격리된 DB에 복원. 앱 쿼리·파일 표본 확인.](/assets/images/postgresql-backup-restore-check.png)
Pyramid나 Tornado 앱이 PostgreSQL을 사용한다면 데이터베이스는 `pg_dump`로 백업하고, 운영과 분리된 빈 데이터베이스에 `pg_restore`로 복원해 본다. 업로드 파일을 디스크나 객체 저장소에 두는 구성이라면 데이터베이스 덤프와 같은 시점에 맞춰 파일도 복원해야 한다.

덤프 파일과 앱이 읽는 데이터를 각각 확인해야 복원 여부를 판단할 수 있다.

| 검증 지점 | 확인할 내용 |
| --- | --- |
| 덤프 과정 | 종료 코드가 0인지, 파일이 비어 있지 않은지 |
| 복원 과정 | 복원 오류가 없는지, 필요한 확장·스키마가 준비됐는지 |
| 애플리케이션 | 주요 조회 쿼리와 연결된 첨부 파일을 각각 읽을 수 있는지 |

## 검증 전용 데이터베이스에 복원하기

아래 이름은 예시다. 운영과 다른 연결을 사용하고 복원 DB 이름은 실행마다 새로 지정한다. 데이터베이스를 연결하는 사용자에게 테스트 DB 생성 권한이 필요하다.

```bash
set -eu

pg_dump --format=custom --file=app-backup.dump app_prod
test -s app-backup.dump
pg_restore --list app-backup.dump
createdb app_restore_check_20261214
pg_restore --exit-on-error --no-owner \
  --dbname=app_restore_check_20261214 app-backup.dump
```

`--no-owner`는 원래 역할로 소유권을 복원하는 작업을 생략한다. 원본과 동일한 역할이나 권한이 필요한 검증에서는 역할과 권한도 별도로 준비한다. `pg_dump`는 지정한 데이터베이스를 덤프하므로 클러스터 공통 역할과 테이블스페이스가 복구 범위에 들어가는지도 확인한다.

## 앱이 읽을 수 있는지 확인하기

복원용 연결로 핵심 테이블 몇 개의 행 수와 최신 레코드의 시각을 기록한다. 첨부 파일이 있으면 실제 레코드에서 세 개 이상을 골라 파일 키가 존재하고 앱 권한으로 읽히는지 점검한다. 백업 시점과 검증 쿼리 시점이 다르면 이후에 추가된 행을 따로 기록한다.

위 명령은 검증 절차 예시다. 실제 환경에서 DB 연결, 확장, 역할, 복구 시점이 맞는지 확인한 결과를 남긴다.

[PostgreSQL pg_dump 문서](https://www.postgresql.org/docs/current/app-pgdump.html) · [PostgreSQL pg_restore 문서](https://www.postgresql.org/docs/current/app-pgrestore.html)
