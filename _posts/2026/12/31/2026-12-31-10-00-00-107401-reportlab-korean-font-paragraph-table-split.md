---
layout: post
title: "ReportLab 한글 TTF 폰트 깨짐·Paragraph 줄바꿈·긴 표 페이지 분할 실전 정리"
description: "ReportLab 5.2.0에서 TTFont와 registerFontFamily로 한글 네모 깨짐과 bold 무시를 막고, wordWrap='CJK'와 LongTable repeatRows로 긴 표를 분할하는 기준을 정리한다."
date: 2026-12-31
permalink: /2026-12-31/reportlab-korean-font-paragraph-table-split/
tags: [python, reportlab, pdf, platypus]
comments: true
share: true
---
![ReportLab에서 TTFont 한글 폰트 등록, Paragraph CJK 줄바꿈, LongTable 페이지 분할 순서](/assets/images/reportlab-korean-font-paragraph-table-split.svg)

`ReportLab`(`5.2.0` 기준, Python `3.10` 이상 필요)에서 한글이 네모(`■`)로 깨지는 이유는 기본 Type 1 글꼴(`Helvetica`, `Times-Roman`)에 한글 글리프가 없기 때문이다. 실무 보고서 PDF를 안정적으로 만들려면 `TTFont`와 `registerFontFamily()`로 일반·볼드 한글 글꼴을 함께 묶고, 표 셀에는 문자열 대신 `wordWrap="CJK"`를 켠 `Paragraph`를 넣은 뒤 `LongTable(..., repeatRows=1, splitByRow=1)`로 페이지 분할을 처리해야 한다. 단, 정적 `.ttf`/`.ttc` 대신 가변 폰트(Variable Font)나 일부 `.otf`를 넘기면 `TTFError`가 날 수 있고, 한 행 높이가 페이지 프레임 전체 높이를 넘으면 `LayoutError`로 빌드가 중단된다.

위 그림은 한글 PDF 보고서 생성 시 글꼴 등록부터 셀 줄바꿈, 다중 페이지 표 분할까지 막히지 않는 3단계 처리 순서를 보여준다. 아래 표는 `ReportLab` 한글 문서 생성에서 자주 터지는 다섯 가지 증상과 해결 기준이다.

| 자주 겪는 증상 | 실제 원인 | 해결 기준 |
| --- | --- | --- |
| 한글 전체가 검은 네모(`■`)로 출력 | `ParagraphStyle` 기본 `fontName`이 `Helvetica`로 유지됨 | `pdfmetrics.registerFont(TTFont(...))` 후 스타일에 `fontName` 명시 |
| `<b>강조</b>` 태그가 일반 굵기로 출력 | `ReportLab`은 볼드를 자동 합성하지 않으며 패밀리 매핑이 없음 | 굵은 `.ttf`를 따로 등록하고 `registerFontFamily()`로 연결 |
| `.ttc` 폰트 등록 시 `TTFError` 발생 | TrueType Collection 내부 서브폰트 지정 누락 또는 인덱스 초과 | `TTFont("Font", "font.ttc", subfontIndex=0)`처럼 유효 인덱스 지정 |
| 표 셀 긴 한글이 옆 열을 덮거나 잘림 | `Table`에 `Paragraph`가 아닌 일반 `str`을 넘겼거나 `colWidths` 누락 | 모든 장문 셀을 `Paragraph`로 감싸고 `wordWrap="CJK"`와 `colWidths` 지정 |
| 2페이지부터 표 헤더 누락 또는 `LayoutError` | `repeatRows` 미지정, `splitByRow=0`, 또는 단일 행이 한 페이지보다 큼 | `LongTable(..., repeatRows=1, splitByRow=1)` 사용 및 과대 행 분할 |

패키지 설치와 `Canvas` 기초 테스트만 필요하다면 [ReportLab 설치 방법과 기본 한글 출력](/2023-11-30/14-39-19-011544-reportlab-설치-방법/)에서 확인한다. 본문 코드는 `ReportLab 5.2.0`(2026-12-22 릴리스, Python `>= 3.10`) 공식 User Guide와 `platypus.tables` 구현 시그니처 기준으로 작성했으며, 로컬 환경에서는 Python `ast.parse` 구문 검증까지 확인했다.

## 한글 TTF 등록과 bold 태그 무시 해결

`TTFont`로 본문용 `.ttf` 하나만 등록하면 일반 텍스트는 정상 출력되지만, `Paragraph` 안에서 `<b>제목</b>`이나 `<i>강조</i>`를 써도 굵기가 전혀 바뀌지 않는다. `ReportLab`은 영문/한글 모두 등록된 폰트 파일에서 합성 볼드를 만들지 않기 때문에, 일반체와 볼드체 파일을 각각 `registerFont()`로 올린 뒤 `registerFontFamily()`로 같은 패밀리 이름에 연결해야 한다.

Windows `gulim.ttc`나 macOS 시스템 글꼴처럼 여러 스타일이 한 파일에 묶인 `.ttc` 컬렉션을 읽을 때는 `subfontIndex`를 지정한다. 인덱스가 범위를 벗어나거나 가변 폰트·비호환 `.otf` 파일을 넘기면 `TTFError`가 발생하므로, 서버나 Docker 컨테이너에 배포할 때는 리포지토리나 이미지 안에 정적 `.ttf` 파일(`NanumGothic.ttf`, `NanumGothicBold.ttf` 등)을 함께 포함해 경로를 고정하는 편이 안전하다.

아래 코드는 일반체·볼드체 `.ttf` 파일을 등록해 패밀리로 묶고, `.ttc` 파일을 사용할 때의 `subfontIndex` 분기까지 포함한 설정 예시다.

```python
from pathlib import Path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont


def register_korean_font_family(font_dir: Path) -> str:
    regular = font_dir / "NanumGothic.ttf"
    bold = font_dir / "NanumGothicBold.ttf"

    pdfmetrics.registerFont(TTFont("Nanum", str(regular)))
    pdfmetrics.registerFont(TTFont("Nanum-Bold", str(bold)))

    # italic 전용 파일이 없을 때는 일반체/볼드체로 폴백해야 태그 에러를 막는다
    registerFontFamily(
        "Nanum",
        normal="Nanum",
        bold="Nanum-Bold",
        italic="Nanum",
        boldItalic="Nanum-Bold",
    )
    return "Nanum"


# .ttc 컬렉션 파일을 직접 써야 할 때만 subfontIndex를 지정한다
# pdfmetrics.registerFont(TTFont("AppleSD", "/System/Library/Fonts/AppleSDGothicNeo.ttc", subfontIndex=0))
```

## Paragraph wordWrap='CJK'와 표 셀 줄바꿈

`Table` 생성자에 일반 문자열(`"긴 한글 설명..."`)을 그대로 넘기면 `ReportLab`은 공백이나 폭 기준으로 자동 줄바꿈을 하지 않는다. 열 너비(`colWidths`)를 지정했더라도 셀 문자열이 길면 인접한 열 위로 글자가 겹치거나 페이지 오른쪽으로 잘려 나간다.

셀 안의 글자를 열 너비에 맞춰 자동으로 내리려면 반드시 `Paragraph(text, style)` 객체로 감싸야 한다. 여기에 `ParagraphStyle`의 `wordWrap="CJK"` 옵션을 추가하면 공백 없이 이어진 긴 한글, 영문 URL, 제품 코드가 섞여 있어도 칸 경계에서 안정적으로 줄이 바뀐다. 한글 본문에서 줄 간격이 붙어 보일 때는 `leading`을 `fontSize`의 약 `1.4`배(예: `fontSize=9.5`, `leading=14`)로 잡아야 위아래 행이 겹치지 않는다.

다음 코드는 `wordWrap="CJK"`를 적용한 셀 스타일을 만들고, 제목·본문용 `Paragraph`를 생성하는 예시다.

```python
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph


def build_styles(font_name: str) -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "header": ParagraphStyle(
            "KoreanHeader",
            parent=base["Normal"],
            fontName=font_name,
            fontSize=9.5,
            leading=13,
            wordWrap="CJK",
        ),
        "cell": ParagraphStyle(
            "KoreanCell",
            parent=base["Normal"],
            fontName=font_name,
            fontSize=9,
            leading=13.5,
            wordWrap="CJK",
        ),
    }
```

## 긴 표 자동 페이지 분할과 LayoutError 방지

수십 페이지에 걸친 거래 내역이나 점검 로그를 PDF 표로 뽑을 때는 `Table` 대신 `LongTable`을 쓰는 편이 유리하다. `Table`과 `LongTable` 모두 페이지가 넘어가면 자동으로 행을 쪼개지만, `LongTable`은 열 너비 계산에 탐욕적(greedy) 알고리즘을 써서 행이 수백 건 이상으로 늘어나도 빌드 속도 저하와 메모리 부담이 훨씬 적다.

| 클래스 / 옵션 | 기본값 | 역할과 동작 차이 | 주의할 점 |
| --- | --- | --- | --- |
| `Table` | - | 소규모 표용 기본 플로어블 | 수백~수천 행 이상이면 레이아웃 계산이 급격히 느려짐 |
| `LongTable` | - | 대용량 다중 페이지 표용 (`Table` 상속) | 열 너비 최적화가 단순해 `colWidths`를 명시하는 편이 깔끔함 |
| `repeatRows` | `0` | 페이지 분할 시 상단에 반복할 선행 행 수 또는 인덱스 | `repeatRows=1`로 첫 행 헤더를 매 페이지 상단에 유지 |
| `splitByRow` | `1` | 페이지가 좁을 때 행 단위로 세로 분할 허용 | `0`으로 끄면 열 분할 미구현으로 `NotImplementedError`/`LayoutError` 위험 |
| `splitInRow` | `0` | `SPAN` 병합 셀 등이 걸쳐 있을 때 단일 행 내부 분할 허용 | 단일 행 최소 높이가 빈 페이지 전체보다 크면 `LayoutError` 발생 |

실무에서 `Flowable <LongTable...> too large on page` 형태의 `LayoutError`가 발생한다면 대부분 두 가지 중 하나다. 첫째, `colWidths`를 너무 좁게 잡았거나 `wordWrap="CJK"`가 빠져 한 셀이 세로로 한 페이지를 통째로 넘긴 경우다. 둘째, 한 행 안에 수십 줄짜리 로그를 전부 우겨 넣어 단일 행 자체가 빈 페이지 높이를 초과한 경우다. 이때는 `splitInRow=1`만으로 해결되지 않으므로, 긴 데이터는 별도 행으로 쪼개거나 `Table` 밖의 일반 `Paragraph` 목록으로 빼야 한다.

아래 코드는 `SimpleDocTemplate`, 한글 폰트 패밀리, `wordWrap="CJK"` 셀, `LongTable(repeatRows=1, splitByRow=1)`을 조합해 다중 페이지 보고서를 생성하는 전체 흐름이다.

```python
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle


def generate_report(output_pdf: str, font_dir: Path, rows: list[tuple[str, str, str]]) -> None:
    font_name = register_korean_font_family(font_dir)
    styles = build_styles(font_name)

    doc = SimpleDocTemplate(
        output_pdf,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )

    table_data = [
        [
            Paragraph("<b>항목 코드</b>", styles["header"]),
            Paragraph("<b>상세 내역</b>", styles["header"]),
            Paragraph("<b>처리 상태</b>", styles["header"]),
        ]
    ]
    for code, detail, status in rows:
        table_data.append(
            [
                Paragraph(code, styles["cell"]),
                Paragraph(detail, styles["cell"]),
                Paragraph(status, styles["cell"]),
            ]
        )

    # A4 폭(210mm) - 좌우 여백(30mm) = 180mm에 맞춰 colWidths 고정
    table = LongTable(
        table_data,
        colWidths=[32 * mm, 114 * mm, 34 * mm],
        repeatRows=1,
        splitByRow=1,
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EFF6FF")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )

    story = [
        Paragraph("<b>월간 시스템 점검 이력</b>", styles["header"]),
        Spacer(1, 6 * mm),
        table,
    ]
    doc.build(story)
```

## 적용 전 확인 체크리스트

- 실행 환경이 Python `3.10` 이상인지 확인하고, `ReportLab 5.2.0` 기준으로 정적 `.ttf`(또는 `subfontIndex`를 검증한 `.ttc`) 폰트 파일 경로를 고정했다.
- `registerFont()`로 일반체와 볼드체를 모두 등록한 뒤 `registerFontFamily()`로 묶어 `<b>` 태그가 무시되지 않게 했다.
- 표의 모든 문자열 셀을 `Paragraph(..., style)`로 감싸고 `ParagraphStyle`에 `wordWrap="CJK"`와 `fontSize * 1.4` 수준의 `leading`을 넣었다.
- 페이지 용지 폭에서 좌우 여백을 뺀 값에 맞춰 `colWidths`를 명시하고, `LongTable(..., repeatRows=1, splitByRow=1)`로 페이지 분할 시 헤더 반복을 확인했다.
- 단일 행 높이가 페이지 프레임을 넘지 않도록 초대형 텍스트 셀은 여러 행이나 본문 `Paragraph`로 분리해 `LayoutError`를 피했다.

다른 Python 문서 자동화·PDF 처리 글은 [Python 주제 모아보기](/topics/python/)에서 확인할 수 있다.

[ReportLab PDF Library User Guide (PDF)](https://www.reportlab.com/docs/reportlab-userguide.pdf) · [ReportLab PyPI (5.2.0)](https://pypi.org/project/reportlab/) · [ReportLab 공식 문서 홈](https://docs.reportlab.com/)
