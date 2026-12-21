---
layout: post
title: "Apache PDFBox 2.x → 3.x 마이그레이션 — Loader.loadPDF 변경과 한글 TTF 폰트 임베딩"
description: "Apache PDFBox 2.x에서 3.0.8로 올릴 때 깨지는 PDDocument.load, InputStream, Standard 14 폰트 변경점과 PDType0Font 한글 TTF·TTC 임베딩 기준을 정리한다."
date: 2026-12-21
permalink: /2026-12-21/apache-pdfbox-3-migration-korean-font/
tags: [java, pdfbox, migration, font]
comments: true
share: true
---
![Apache PDFBox 2.x에서 3.x로 전환할 때 Loader.loadPDF, RandomAccessReadBuffer, PDType0Font 한글 TTF 임베딩 순서](/assets/images/apache-pdfbox-3-migration-korean-font.svg)

Apache PDFBox 2.x에서 3.x(최신 안정 버전 `3.0.8`, Java 8 이상 필요)로 올리면 가장 많이 깨지는 부분은 두 곳이다. `PDDocument.load()` 정적 메서드가 전부 삭제되어 `org.apache.pdfbox.Loader.loadPDF()`로 바꿔야 하고, `PDType1Font.HELVETICA` 같은 Standard 14 폰트 정적 상수가 제거된 데다 기본 폰트만으로는 한글 출력 시 `No glyph for U+...` 예외가 발생하므로 `PDType0Font.load()`로 외부 `.ttf` 한글 폰트를 직접 임베딩해야 한다. 단, `Loader.loadPDF()`는 지연(on-demand) 파싱 방식을 쓰기 때문에 읽어 들인 원본 `File` 경로에 그대로 `save()`하면 스트림이 손상되므로 반드시 다른 경로에 저장해야 한다.

위 그림은 2.x 코드를 3.x로 옮길 때 컴파일 오류와 한글 깨짐을 동시에 피하는 세 단계 순서다. 아래 표는 실제 빌드에서 바로 걸리는 주요 변경점을 2.x와 3.x 기준으로 비교한 결과다.

| 작업 항목 | PDFBox 2.x | PDFBox 3.x (`3.0.8` 기준) | 주의사항 |
| --- | --- | --- | --- |
| 파일에서 PDF 로드 | `PDDocument.load(file)` | `Loader.loadPDF(file)` | `PDDocument.load` 오버로드 전부 제거됨 |
| `InputStream` 로드 | `PDDocument.load(inputStream)` | `Loader.loadPDF(new RandomAccessReadBuffer(is))` | `Loader.loadPDF`는 `InputStream` 직접 인자 미지원 |
| 메모리/임시파일 캐시 | `MemoryUsageSetting` 인자 전달 | `IOUtils.createTempFileOnlyStreamCache()` 등 `StreamCacheCreateFunction` | 기본값은 메모리 캐시, 대용량 PDF만 임시파일 캐시 지정 |
| Standard 14 폰트 | `PDType1Font.HELVETICA` | `new PDType1Font(Standard14Fonts.FontName.HELVETICA)` | `WinAnsiEncoding` 전용이라 한글 출력 불가 |
| 저장 시 압축 여부 | 기본 비압축(별도 설정 필요) | 기본 객체 스트림 압축(`CompressParameters`) | PDF/A-1b 등 비압축 필요 시 `CompressParameters.NO_COMPRESSION` 전달 |

텍스트·단어 추출 위주 흐름이 필요하다면 [Java Apache PDFBox로 PDF 텍스트·단어 추출하기](/2023-11-17/10-23-48-884194-apache-pdfbox를-사용한-pdf-파일-단어-추출/)에서 `PDFTextStripper` 적용 예제를 확인할 수 있다. 본문의 Java 예제는 Apache PDFBox `3.0.8` 공식 마이그레이션 가이드와 Javadoc 기준으로 작성했다.

## 의존성 전환과 Loader.loadPDF 변경점

Maven 또는 Gradle에서 `org.apache.pdfbox:pdfbox` 버전을 `3.0.8`로 올리면 I/O 계층이 `pdfbox-io` 모듈로 분리되면서 `PDDocument.load()`가 컴파일 오류를 낸다. `File`이나 `byte[]`는 `Loader.loadPDF()`에 바로 넘기면 되지만, HTTP 응답이나 클래스패스 리소스처럼 `InputStream`을 다루는 코드는 `RandomAccessReadBuffer`로 감싸 `RandomAccessRead` 인터페이스를 맞춰야 한다.

파일과 `InputStream`에서 암호화되지 않은 PDF와 대용량 PDF를 여는 3.x 코드는 다음과 같다.

```java
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import org.apache.pdfbox.Loader;
import org.apache.pdfbox.io.IOUtils;
import org.apache.pdfbox.io.RandomAccessReadBuffer;
import org.apache.pdfbox.pdmodel.PDDocument;

public class PdfLoadMigrationExample {
    public static void loadFromFile(File inputFile, File outputFile) throws IOException {
        try (PDDocument doc = Loader.loadPDF(inputFile)) {
            System.out.println("pages=" + doc.getNumberOfPages());
            // 3.x는 지연 로딩이므로 inputFile과 같은 경로에 save()하면 안 된다.
            doc.save(outputFile);
        }
    }

    public static void loadLargeStream(InputStream pdfStream) throws IOException {
        try (RandomAccessReadBuffer buffer = new RandomAccessReadBuffer(pdfStream);
             PDDocument doc = Loader.loadPDF(buffer, IOUtils.createTempFileOnlyStreamCache())) {
            System.out.println("pages=" + doc.getNumberOfPages());
        }
    }
}
```

Spring Boot 등에서 `MultipartFile.getInputStream()`을 읽어 기존 PDF 위에 도장이나 텍스트를 덧입히는 서비스라면 `RandomAccessReadBuffer`와 `PDDocument`를 모두 `try-with-resources`로 닫아야 임시 버퍼 누수를 막을 수 있다. 또한 `loadFromFile`처럼 기존 파일을 수정해 저장할 때는 `Files.createTempFile`로 만든 임시 파일에 `save()`한 뒤 원본을 교체해야 파일 깨짐이 없다.

## Standard 14 폰트 제거와 한글 TTF 임베딩

PDFBox 3.x에서 `PDType1Font.HELVETICA` 같은 정적 필드가 사라진 이유는 내부 `COSDictionary` 상태가 공유되며 멀티스레드 환경에서 충돌을 일으켰기 때문이다. 영문·숫자만 출력한다면 `new PDType1Font(Standard14Fonts.FontName.HELVETICA)`로 바꾸면 되지만, 한글을 한 글자라도 `showText()`에 넘기면 `WinAnsiEncoding`에 글리프가 없어 `IllegalArgumentException: No glyph for U+AC00 ...` 오류가 난다.

한글을 안정적으로 찍으려면 Windows의 맑은 고딕(`malgun.ttf`), Linux/컨테이너의 나눔고딕(`NanumGothic.ttf`)이나 `NotoSansKR-Regular.ttf` 같은 TrueType 폰트 파일을 `PDType0Font.load()`로 문서에 임베딩해야 한다.

```java
import java.io.IOException;
import java.io.InputStream;
import org.apache.pdfbox.pdmodel.PDDocument;
import org.apache.pdfbox.pdmodel.PDPage;
import org.apache.pdfbox.pdmodel.PDPageContentStream;
import org.apache.pdfbox.pdmodel.common.PDRectangle;
import org.apache.pdfbox.pdmodel.font.PDType0Font;

public class KoreanFontPdfExample {
    public static void writeKoreanPdf(String outPath) throws IOException {
        try (PDDocument doc = new PDDocument()) {
            PDPage page = new PDPage(PDRectangle.A4);
            doc.addPage(page);

            // src/main/resources/fonts/NanumGothic.ttf 경로 기준 (메서드 내부에서 스트림 자동 종료)
            PDType0Font koreanFont;
            try (InputStream fontStream =
                     KoreanFontPdfExample.class.getResourceAsStream("/fonts/NanumGothic.ttf")) {
                if (fontStream == null) {
                    throw new IOException("한글 TTF 리소스를 찾을 수 없다.");
                }
                koreanFont = PDType0Font.load(doc, fontStream, true);
            }

            try (PDPageContentStream cs = new PDPageContentStream(doc, page)) {
                cs.beginText();
                cs.setFont(koreanFont, 12);
                cs.newLineAtOffset(50, 760);
                cs.showText("PDFBox 3.0.8 한글 TTF 임베딩 테스트: 2026-12-21");
                cs.endText();
            }

            doc.save(outPath);
        }
    }
}
```

리눅스 Docker 이미지(`alpine`, `debian-slim`)에서 OS 폰트 경로(`/usr/share/fonts/...`)에 의존하면 배포 환경에 따라 `FileNotFoundException`이 나기 쉽다. 영문 OS 서버나 컨테이너 환경이라면 프로젝트 `resources/fonts/` 안에 라이선스가 명확한 `.ttf` 파일을 번들해 `getResourceAsStream`으로 읽는 편이 재현성이 높다.

## TTC 컬렉션·OTF·AcroForm에서 자주 막히는 조건

현업에서 한글 폰트를 붙일 때는 파일 확장자와 문서 용도에 따라 `PDType0Font.load()` 동작이 달라진다. 아래 기준을 확인하지 않으면 `IOException: 'head' table is mandatory`나 AcroForm 입력란 글자 누락으로 이어진다.

| 폰트/상황 | 바로 `PDType0Font.load(doc, file)` 가능 여부 | 권장 처리 방법 |
| --- | --- | --- |
| 일반 `.ttf` 본문 출력 | 가능 (`embedSubset = true` 기본) | 사용한 글자만 서브셋 임베딩해 파일 크기 절약 |
| `.ttc` 컬렉션 (`batang.ttc` 등) | 불가 (`head` 테이블 오류 발생) | `TrueTypeCollection`으로 폰트 이름 또는 인덱스 추출 후 전달 |
| CFF 기반 `.otf` (`NotoSansKR.otf`) | 제한적 (서브셋 생성 시 오류 가능) | TrueType 윤곽선(`glyf`) 기반 `.ttf` 버전 사용 권장 |
| AcroForm 입력 필드(`PDAcroForm`) | `embedSubset = false` 필요 | 폼 수정 시 미포함 글자 누락 방지를 위해 전체 폰트 임베딩 |

`.ttc` 파일을 부득이하게 써야 할 때는 FontBox의 `TrueTypeCollection`으로 특정 폰트(`TrueTypeFont`)를 추출해 `PDType0Font.load(doc, ttf, true)`에 넘긴다. 반대로 사용자 입력을 받는 PDF 양식(`PDAcroForm`)에 기본 리소스 폰트를 등록한다면 `PDType0Font.load(doc, fontStream, false)`처럼 세 번째 인자 `embedSubset`을 `false`로 꺼야 이후 폼 값이 바뀌어도 한글이 깨지지 않는다.

## 마이그레이션 점검 체크리스트

- `pom.xml` 또는 `build.gradle`의 `org.apache.pdfbox:pdfbox` 버전을 `3.0.8`로 올리고 Java 8 이상 런타임을 확인했다.
- 모든 `PDDocument.load(...)` 호출을 `Loader.loadPDF(...)`로 바꾸고 `InputStream` 입력은 `RandomAccessReadBuffer`로 감쌌다.
- 기존 PDF를 수정 저장할 때 입력 `File`과 출력 `File` 경로를 분리했다.
- 한글이 포함된 `showText()`에는 Standard 14 폰트 대신 `PDType0Font.load()`로 적재한 `.ttf` 폰트를 지정했다.
- 컨테이너 배포 시 OS 절대 경로 대신 애플리케이션 리소스 스트림으로 폰트를 읽고, AcroForm 용도면 `embedSubset`을 `false`로 설정했다.

Java·Spring 백엔드 관련 다른 글은 [Java 주제 모아보기](/topics/java/)에서 찾을 수 있다.

[Apache PDFBox 3.0 Migration Guide](https://pdfbox.apache.org/3.0/migration.html) · [Apache PDFBox Downloads](https://pdfbox.apache.org/download.html) · [Apache PDFBox 3.0.8 Javadoc (javadoc.io)](https://javadoc.io/doc/org.apache.pdfbox/pdfbox/3.0.8/index.html)
