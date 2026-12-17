---
layout: post
title: "python-pptx 한글 폰트 깨짐·표 셀 병합·템플릿 플레이스홀더 실전 정리"
description: "python-pptx에서 font.name만으로 한글 폰트가 바뀌지 않는 a:ea 원인과 해결 함수, 템플릿 플레이스홀더 idx 조회, 표 cell.merge() 시 is_spanned 처리 기준을 정리한다."
date: 2026-12-18
permalink: /2026-12-18/python-pptx-korean-font-table-placeholder/
tags: [python, python-pptx, pptx, automation]
comments: true
share: true
---
![python-pptx 템플릿 플레이스홀더 idx 조회, 표 셀 병합, a:ea 한글 폰트 적용 순서](/assets/images/python-pptx-korean-font-table-placeholder.svg)

`python-pptx`에서 한글 폰트가 안 바뀌는 이유는 `run.font.name`이 영문(`a:latin`) 태그만 설정하고 동아시아(`a:ea`) 폰트 태그를 비워 두기 때문이다. 표를 다룰 때는 템플릿 레이아웃의 실제 `idx`로 플레이스홀더를 찾고, `cell.merge()` 이후에는 `cell.is_spanned`를 건너뛴 뒤 텍스트 대입 다음에 폰트를 적용해야 서식이 초기화되지 않는다.

그림은 템플릿 레이아웃 조회부터 병합 표 서식 지정, 한글 폰트 태그 추가까지 꼬이지 않는 작업 순서를 보여준다. 아래 표는 실무에서 가장 자주 깨지는 네 가지 증상과 원인이다.

| 자주 겪는 증상 | 실제 원인 | 해결 기준 |
| --- | --- | --- |
| `font.name` 지정 후 영문만 바뀌고 한글은 기본 글꼴 유지 | `<a:latin>`만 기록되고 `<a:ea>`(East Asian) 누락 | `rPr`에 `<a:ea typeface="..."/>` 요소 함께 설정 |
| `run.font` 설정 후 `cell.text = "..."` 실행 시 글꼴 초기화 | `.text` 재대입이 기존 `paragraph`와 `run`을 전부 교체 | 텍스트를 먼저 채운 뒤 `paragraph.runs`에 폰트 적용 |
| `slide.placeholders[1]` 호출 시 `KeyError` 발생 | 사내/디자인 템플릿은 기본 레이아웃과 `idx` 번호가 다름 | `placeholder_format.idx`, `type`, `name`을 먼저 출력해 고정 |
| 병합된 표에 테두리·폰트 일괄 적용 시 예외 또는 중복 처리 | 병합에 흡수된 셀(`is_spanned`)까지 동일하게 접근 | 순회 시 `if cell.is_spanned: continue` 가드 추가 |

아직 패키지 설치와 가상환경 확인이 끝나지 않았다면 [python-pptx 설치 방법](/2023-11-22/10-04-40-826849-python-pptx-설치-방법/)을 먼저 확인한다. 아래 예제는 `python-pptx` 1.0.x 공식 API와 OpenXML 명세 기준으로 작성했으며, 로컬 환경에서는 구문 검증까지 확인했다.

## 템플릿 플레이스홀더 idx 확인과 표 삽입

사내 `.pptx` 템플릿을 열었을 때는 레이아웃 인덱스만 믿지 말고 `slide.placeholders`를 한 번 순회해 실제 `idx`와 타입을 찍어봐야 한다. PowerPoint에서 슬라이드 마스터를 복사·수정하면 제목(`idx=0`) 외 본문이나 표 영역 `idx`가 `10`, `12` 같은 번호로 바뀌는 경우가 흔하다.

템플릿 내 플레이스홀더 번호와 이름을 점검하고 `insert_table()`로 표를 삽입하는 예제는 다음과 같다.

```python
from pptx import Presentation

prs = Presentation("company_template.pptx")
layout = prs.slide_layouts[1]

for ph in layout.placeholders:
    print(ph.placeholder_format.idx, ph.placeholder_format.type, ph.name)

slide = prs.slides.add_slide(layout)
content_ph = slide.placeholders[1]  # 출력으로 확인한 실제 idx 사용
graphic_frame = content_ph.insert_table(rows=4, cols=3)
table = graphic_frame.table
```

좌표와 크기를 직접 계산해 넣는 `slide.shapes.add_table()`과 비교하면 선택 기준이 분명해진다.

| 방식 | 위치·폭 결정 주체 | 적합한 상황 | 주의할 점 |
| --- | --- | --- | --- |
| `placeholder.insert_table(rows, cols)` | 템플릿 마스터의 플레이스홀더 영역 | 사내 보고서처럼 규격 위치가 고정된 슬라이드 | 대상이 Content/Table 플레이스홀더여야 동작 (`Text` 전용이면 실패) |
| `slide.shapes.add_table(rows, cols, x, y, w, h)` | 코드에서 넘긴 `Inches`/`Cm` 좌표 | 빈 슬라이드(`Blank`)에 표 2개 이상을 나란히 배치할 때 | 템플릿 여백 변경 시 좌표를 코드에서 직접 수정해야 함 |

## 표 셀 병합과 is_spanned 처리

셀 병합은 왼쪽 위 시작 셀에서 대각선 반대편 끝 셀을 인자로 넘겨 `cell_a.merge(cell_b)`를 호출한다. 한 번 병합된 영역에는 시작 셀(`is_merge_origin == True`)과 흡수된 셀(`is_spanned == True`)이 함께 존재하므로, 이후 표 전체에 폰트나 배경색을 입힐 때는 `is_spanned` 셀을 반드시 건너뛰어야 한다.

첫 행 3열을 헤더로 합치고 `is_spanned` 가드로 병합 대상이 아닌 셀만 텍스트·폰트를 적용하는 예제는 다음과 같다.

```python
from pptx import Presentation
from pptx.util import Inches

prs = Presentation()
slide = prs.slides.add_slide(prs.slide_layouts[6])
table = slide.shapes.add_table(3, 3, Inches(0.8), Inches(1.2), Inches(8.0), Inches(2.4)).table

# 첫 행(0행 0열 ~ 0행 2열) 가로 병합
table.cell(0, 0).merge(table.cell(0, 2))
table.cell(0, 0).text = "2026년 4분기 배포 점검"
table.cell(1, 0).text = "항목"
table.cell(1, 1).text = "상태"
table.cell(1, 2).text = "비고"

for row in table.rows:
    for cell in row.cells:
        if cell.is_spanned:
            continue
        # cell.is_merge_origin 이 True인 대표 셀과 일반 셀만 여기 도달
        print(cell.text, cell.span_height, cell.span_width)
```

만약 `0행 1열`처럼 이미 병합된 셀에 값을 다시 넣으면 PowerPoint에서 파일 복구 경고가 뜨거나 화면에 보이지 않는다. 병합을 해제해야 한다면 `origin_cell.split()`을 호출하고, 행 높이와 열 너비(`row.height`, `col.width`)는 셀 단위가 아니라 `table.rows[i]`·`table.columns[j]` 객체에서 조절한다.

## 한글 폰트가 안 바뀔 때 a:ea 함께 지정하기

`run.font.name = "Malgun Gothic"`만 실행하면 OpenXML 내부 `<a:rPr>` 안에 `<a:latin typeface="Malgun Gothic"/>`만 들어가고 한글 글꼴을 담당하는 `<a:ea>`가 빠져 테마 기본 폰트(예: 맑은 고딕/굴림/Segoe UI)로 되돌아간다. `OxmlElement`로 `a:ea` 요소를 직접 생성하거나 갱신하면 영문과 한글 글꼴을 한 번에 통일할 수 있다.

한 번에 영문(`a:latin`)과 동아시아(`a:ea`) 글꼴을 함께 지정하는 헬퍼 함수는 다음과 같다.

```python
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Pt


def set_korean_font(run, font_name="Malgun Gothic", size_pt=11, bold=False):
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.font.bold = bold

    rpr = run._r.get_or_add_rPr()
    ea = rpr.find(qn("a:ea"))
    if ea is None:
        ea = OxmlElement("a:ea")
        rpr.append(ea)
    ea.set("typeface", font_name)
```

이 함수를 표 셀에 적용할 때는 **반드시 `cell.text = "..."`로 텍스트를 먼저 넣고** 그다음 `cell.text_frame.paragraphs`와 `paragraph.runs`를 순회해야 한다. `font.name`을 먼저 바꾼 뒤 `cell.text`를 덮어쓰면 기존 `run` 객체가 삭제되면서 `a:ea` 태그도 같이 사라진다.

또한 macOS나 Linux 서버에서 `.pptx`를 생성해 Windows PowerPoint로 열어보는 환경이라면, 수신 PC에 설치되지 않은 글꼴(`Apple SD Gothic Neo` 등)을 넣으면 대체 폰트로 렌더링된다. 사내 배포 문서라면 `"Malgun Gothic"` 또는 배포 대상 PC에 공통 설치된 `"Noto Sans KR"` 같은 글꼴 이름을 사용하는 편이 안전하며, 별도 XML 조작 대신 `pptx-ea-font` 같은 보조 패키지를 쓰는 방법도 있다.

## 적용 전 확인 체크리스트

- `slide.placeholders`를 출력해 템플릿의 실제 `idx`와 `Content`/`Table` 플레이스홀더 타입을 먼저 확인했다.
- `cell.merge()` 호출 후 전체 셀 순회 루프에 `if cell.is_spanned: continue` 조건을 넣었다.
- `cell.text` 또는 `paragraph.text`를 모두 채운 **다음에** `run` 단위로 `set_korean_font()`를 호출했다.
- 생성된 파일을 열 OS(Windows/macOS) 기준으로 실제 설치된 한글 글꼴 이름을 `typeface`에 지정했다.

다른 Python 자동화 노트는 [Python 주제 모아보기](/topics/python/)에서 확인할 수 있다.

[python-pptx Working with placeholders](https://python-pptx.readthedocs.io/en/latest/user/placeholders-using.html) · [python-pptx Working with tables](https://python-pptx.readthedocs.io/en/latest/user/tables.html) · [python-pptx Text API](https://python-pptx.readthedocs.io/en/latest/api/text.html)
