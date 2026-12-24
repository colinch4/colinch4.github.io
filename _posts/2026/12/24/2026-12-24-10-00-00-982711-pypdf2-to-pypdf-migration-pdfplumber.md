---
layout: post
title: "PyPDF2 → pypdf 전환 시 깨지는 API 정리 & 표 추출에 pdfplumber를 써야 하는 기준"
description: "PyPDF2에서 pypdf 7.4.2로 전환할 때 깨지는 PdfFileReader·PdfMerger·numPages API 변경점과 Python 3.10 요구 조건, 표 추출 시 pdfplumber 0.11.11을 써야 하는 기준을 정리한다."
date: 2026-12-24
permalink: /2026-12-24/pypdf2-to-pypdf-migration-pdfplumber/
tags: [python, pypdf, pdfplumber, migration]
comments: true
share: true
---
![PyPDF2에서 pypdf 7.x로 전환하는 단계와 표 추출 시 pdfplumber로 분기하는 기준](/assets/images/pypdf2-to-pypdf-migration-pdfplumber.svg)

`PyPDF2`(`3.0.1` 이후 개발 중단)를 `pypdf`(최신 안정 버전 `7.4.2`, Python 3.10 이상 필요)로 옮기면 `PdfFileReader`·`numPages`·`extractText()` 같은 구식 camelCase API와 `5.0.0`에서 삭제된 `PdfMerger`가 바로 `ImportError`나 `AttributeError`를 낸다. 병합·분할·단순 텍스트 추출은 `pypdf`의 `PdfReader`와 `PdfWriter.append()`로 처리하면 충분하지만, CSV나 DataFrame으로 옮길 **표 데이터**는 `pypdf`가 셀 경계를 2차원 구조로 돌려주지 않으므로 `pdfplumber`(`0.11.11`)로 분리해야 한다. 단, 텍스트 레이어가 없는 스캔 이미지 기반 PDF는 두 라이브러리 모두 빈 문자열이나 빈 리스트를 반환하므로 OCR 전처리가 필요하다.

위 그림은 `PyPDF2` 코드를 `pypdf 7.x`로 교체하는 절차와 표 파싱 작업에서 `pdfplumber`로 분기하는 지점을 한눈에 보여준다. 아래 표는 전환 직후 실제로 깨지는 대표 API와 환경 요구 조건을 비교한 매핑이다.

| 구버전 `PyPDF2` (`3.0.1` 이하) | `pypdf` (`7.4.2` 기준) | 비고 / 깨지는 조건 |
| --- | --- | --- |
| `PdfFileReader(f)` | `PdfReader(f)` | `PyPDF2.pdf` 같은 내부 모듈 경로도 제거됨 |
| `reader.numPages` / `reader.getPage(i)` | `len(reader.pages)` / `reader.pages[i]` | `pages`는 시퀀스처럼 인덱싱·슬라이싱 |
| `page.extractText()` | `page.extract_text()` | 시각 배치가 필요하면 `extraction_mode="layout"` |
| `PdfFileMerger()` / `PdfMerger()` | `PdfWriter()` + `.append()` | `pypdf 5.0.0`에서 `PdfMerger` 완전 제거 |
| `addPage()` / `mergePage()` / `rotateClockwise(90)` | `add_page()` / `merge_page()` / `rotate(90)` | camelCase 메서드 제거, snake_case 통일 |
| `reader.isEncrypted` / `getDocumentInfo()` | `reader.is_encrypted` / `reader.metadata` | 속성명·메타데이터 접근 방식 변경 |
| Python 3.8~3.9 지원 (`PyPDF2 3.0.1`) | Python `>= 3.10` (`pypdf 7.0.0+`) | AES 암호화 PDF는 `pypdf[crypto]`와 `cryptography >= 43` 필요 |

패키지 설치와 신규·레거시 선택 기준만 필요하다면 [PyPDF2 설치 방법과 pypdf 이전 기준](/2023-11-30/12-21-02-706757-pypdf2-설치-방법/)에서 확인한다. 본문 코드는 `pypdf 7.4.2`와 `pdfplumber 0.11.11` 공식 문서 기준으로 작성했으며, 로컬 환경에서는 Python `ast.parse` 구문 검증까지 확인했다.

## PyPDF2에서 pypdf 7.x로 바꿀 때 바로 깨지는 코드

`PyPDF2`와 `pypdf`를 같은 가상환경에 함께 남기지 말고 기존 패키지를 제거한 뒤 `pypdf`를 설치한다. `pypdf 7.0.0`(2026-11-06 릴리스)부터 Python 3.9 지원이 중단되었으므로, 실행 환경이 Python 3.10 이상인지와 AES 암호화 문서를 다룰 때 `cryptography >= 43`이 맞는지 확인해야 한다.

```bash
python3 -m pip uninstall -y PyPDF2
python3 -m pip install "pypdf[crypto]"
```

이관 과정에서 가장 많이 터지는 오류는 `from pypdf import PdfMerger` 구문이다. `5.0.0`부터 `PdfMerger` 클래스가 사라졌기 때문에 파일 병합과 페이지 범위 추출을 모두 `PdfWriter.append()`로 통합해야 한다. 아래 코드는 `PdfReader`로 페이지 수와 텍스트를 읽고 `PdfWriter.append()`로 두 파일을 병합해 저장하는 예시다.

```python
from pypdf import PdfReader, PdfWriter

reader = PdfReader("report.pdf")
print("pages:", len(reader.pages))
print(reader.pages[0].extract_text())

# 시각 배치에 가깝게 뽑고 싶을 때 (셀 배열이 아니라 고정폭 문자열 반환)
layout_text = reader.pages[0].extract_text(extraction_mode="layout")

writer = PdfWriter()
try:
    writer.append("cover.pdf")
    writer.append("report.pdf", pages=(0, 3))  # 0~2번 인덱스(앞 3페이지)
    with open("merged.pdf", "wb") as out:
        writer.write(out)
finally:
    writer.close()
```

여기서 헷갈리기 쉬운 지점은 `extraction_mode="layout"` 옵션이다. 이 옵션을 켜면 `pypdf`가 좌표를 반영해 공백을 채운 고정폭 텍스트를 돌려주지만, 병합 셀·빈 셀·다중 행 헤더를 구분하는 2차원 리스트(`list[list[str | None]]`)는 만들지 않는다. 단순 미리보기나 로그 출력에는 쓸 만해도, 정형 데이터 적재용 파서로 쓰면 공백 개수가 달라질 때마다 열이 밀린다. 또한 `7.0.0`부터는 `/A85` 같은 축약 필터 이름 등 오래된 deprecated 사용처가 경고 대신 `DeprecationError`를 발생시키므로, 구형 PDF 생성 도구가 만든 파일을 처리한다면 7.x 업그레이드 테스트를 반드시 거쳐야 한다.

## 표 추출에 pypdf 대신 pdfplumber를 써야 하는 기준

`pdfplumber`는 `pdfminer.six`·`Pillow`·`pypdfium2` 위에서 동작하며 모든 문자와 선·사각형의 기하 좌표를 계산한다. 그만큼 행과 열 경계를 복원하는 데 유리하지만, 순수 Python 기반인 `pypdf`보다 CPU 연산과 메모리 비용이 크다. 아래 표는 작업 유형에 따라 어느 도구를 선택할지 가르는 기준이다.

| 작업 유형 | 권장 도구 | 선택 근거 / 주의사항 |
| --- | --- | --- |
| PDF 병합·분할·회전·암호화 | `pypdf` | `PdfWriter.append()`로 빠르게 처리 가능 |
| 일반 본문 텍스트·키워드 검색 색인 | `pypdf` | 의존성이 가볍고 스트림 순서 추출이 빠름 |
| 테두리가 명확한 격자 표 | `pdfplumber` | 기본 `"lines"` 전략으로 셀 경계를 2차원 리스트로 반환 |
| 세로선이 없는 보고서·재무제표 표 | `pdfplumber` | `vertical_strategy="text"` 또는 `"explicit"` 좌표 지정 필요 |
| 텍스트 레이어가 없는 스캔 이미지 PDF | OCR 도구 별도 필요 | `pypdf`·`pdfplumber` 모두 텍스트 추출 불가 |

`pdfplumber`에서 표가 잘리거나 열이 한 칸으로 합쳐진다면 `table_settings`의 `vertical_strategy`와 `horizontal_strategy`를 바꿔야 한다. 세로 테두리가 있는 문서면 기본값 `"lines"`(또는 사각형 외곽을 엄격히 보는 `"lines_strict"`)가 맞고, 재무제표처럼 공백 정렬만으로 열이 나뉜 무테두리 표라면 `"text"` 전략을 쓴다. 그마저도 어긋나는 고정 양식 문서는 `"explicit"` 전략과 `explicit_vertical_lines`에 실제 x좌표 목록을 넘기는 편이 안정적이다.

아래 예시는 테두리가 없는 표를 `"text"` 전략으로 추출하고, 경계가 잘못 잡힐 때 `debug_tablefinder()`로 검출 결과를 이미지 파일로 저장해 확인하는 흐름이다.

```python
import pdfplumber

table_settings = {
    "vertical_strategy": "text",
    "horizontal_strategy": "text",
    "snap_tolerance": 3,
    "join_tolerance": 3,
    "intersection_tolerance": 3,
}

with pdfplumber.open("statement.pdf") as pdf:
    page = pdf.pages[0]
    tables = page.extract_tables(table_settings=table_settings)

    for table in tables:
        for row in table:
            print(row)

    # 경계가 어긋날 때만 활성화해 시각적으로 좌표 확인
    if not tables:
        im = page.to_image(resolution=150)
        im.debug_tablefinder(table_settings)
        im.save("debug_table.png")
```

수백 페이지짜리 문서 전체를 `pdfplumber.open()`으로 한 번에 순회하면 페이지마다 기하 좌표 계산이 누적되어 처리 시간이 급격히 늘어난다. 이 경우엔 `pypdf`의 `PdfReader`로 필요한 키워드가 들어간 페이지 번호만 추려 낸 뒤, 해당 페이지에만 `pdfplumber`의 `extract_tables()`를 적용하는 2단계 파이프라인이 속도와 정확도를 모두 지키기 쉽다.

## 전환 및 표 추출 점검 체크리스트

- 실행 환경이 Python `3.10` 이상인지 확인하고, AES 암호화 PDF가 포함되면 `"pypdf[crypto]"`(`cryptography >= 43`)를 설치했다.
- 코드베이스에서 `PyPDF2`, `PdfFileReader`, `PdfFileWriter`, `PdfMerger` import와 camelCase 메서드를 전부 검색해 교체했다.
- `PdfMerger` 호출을 `PdfWriter.append()`와 `with open(..., "wb")` 저장 구조로 옮기고 `close()`를 보장했다.
- 정형 데이터로 저장할 표는 `pypdf` `extract_text()` 대신 `pdfplumber` `extract_tables()`로 분리하고, 무테두리 표라면 `"text"` 전략과 `debug_tablefinder()` 결과 이미지를 확인했다.
- 스캔 PDF가 섞여 들어올 수 있다면 `extract_text()` 결과가 비어 있는 페이지를 감지해 OCR 경로로 분기하도록 처리했다.

다른 Python 자동화·데이터 처리 글은 [Python 주제 모아보기](/topics/python/)에서 확인할 수 있다.

[pypdf Migration Guide (PyPDF2 → pypdf)](https://pypdf.readthedocs.io/en/stable/user/migration-1-to-2.html) · [pypdf Extract Text 공식 문서](https://pypdf.readthedocs.io/en/stable/user/extract-text.html) · [pypdf GitHub Releases (7.4.2)](https://github.com/py-pdf/pypdf/releases) · [pdfplumber GitHub 공식 문서 (0.11.11)](https://github.com/jsvine/pdfplumber)
