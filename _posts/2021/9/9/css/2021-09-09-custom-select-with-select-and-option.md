---
layout: post
title: "CSS select와 option 커스텀 스타일링 — appearance: none과 한계 정리"
description: "네이티브 HTML select 요소의 기본 화살표를 appearance: none으로 초기화하고 커스텀 아이콘을 적용하는 CSS 예제를 정리한다. option 팝업 스타일링의 브라우저 한계와 대안을 비교한다."
date: 2021-09-09
lastmod: 2026-12-16
tags: [css, html]
comments: true
share: true
---

네이티브 `<select>` 요소의 외형을 커스텀하려면 `appearance: none;`으로 브라우저 기본 화살표와 테두리를 초기화한 뒤, 래퍼 요소에 커스텀 화살표(SVG 배경 또는 `::after`)를 배치한다. 단, 드롭다운 목록인 **`<option>` 팝업 영역**은 OS 네이티브 UI로 렌더링되는 경우가 많아 전통적인 CSS만으로는 패딩·그림자·아이콘 등을 자유롭게 스타일링할 수 없다.

| 구현 방식 | 접근성·키보드·모바일 지원 | `<option>` 디자인 자유도 | 추천 상황 |
| --- | --- | --- | --- |
| 네이티브 `<select>` + `appearance: none` | 기본 제공 (최상) | 낮음 (글자색·배경색 일부만 반영) | 폼 안정성·모바일 UX가 우선일 때 |
| 최신 CSS `appearance: base-select` | 네이티브 유지 | 높음 (지원 브라우저 점진 확대) | 최신 Chromium 타깃·점진적 향상 |
| 커스텀 DIV/Button + ARIA (`listbox`) | 직접 구현 필요 | 완전 자유 | 검색·아이콘·멀티라인 옵션이 필수일 때 |

## 1. 네이티브 `<select>` 기본 스타일 초기화와 커스텀 화살표

HTML은 표준 `<select>`를 그대로 유지하고, 화살표 위치 제어를 위해 감싸는 컨테이너(`.select-wrap`)를 둔다.

```html
<div class="select-wrap">
  <select class="custom-select" aria-label="정렬 기준">
    <option value="latest">최신순</option>
    <option value="popular">인기순</option>
    <option value="price">가격순</option>
  </select>
</div>
```

CSS에서 `appearance: none`으로 기본 화살표를 숨기고, 오른쪽 여백(`padding-right`)을 확보한 뒤 `::after`로 화살표를 올린다.

```css
.select-wrap {
  position: relative;
  display: inline-block;
  width: 220px;
}

.custom-select {
  width: 100%;
  padding: 10px 36px 10px 12px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  background-color: #ffffff;
  font-size: 14px;
  appearance: none;
  -webkit-appearance: none;
  cursor: pointer;
}

.custom-select:focus-visible {
  outline: 2px solid #2563eb;
  outline-offset: 2px;
}

.select-wrap::after {
  content: "";
  position: absolute;
  top: 50%;
  right: 14px;
  width: 6px;
  height: 6px;
  border-right: 2px solid #475569;
  border-bottom: 2px solid #475569;
  transform: translateY(-65%) rotate(45deg);
  pointer-events: none;
}
```

`pointer-events: none;`을 화살표 가상 요소에 넣어야 화살표 영역을 클릭해도 `<select>`가 정상적으로 열린다.

## 2. `<option>` 스타일링이 제한되는 이유와 대안

전통적인 브라우저 렌더링에서 `<select>` 팝업 메뉴는 OS 위젯을 그대로 띄우는 대체(replaced) UI에 가깝기 때문에 `option { padding: ...; border-radius: ...; }` 같은 규칙이 Safari·Firefox·모바일에서 무시되거나 다르게 보인다.

- **디자인 제약이 크지 않다면**: 위 예제처럼 `<select>` 박스 외형만 통일하고, 드롭다운 메뉴는 OS 네이티브 UI를 그대로 쓰는 편이 모바일 피커 UX와 스크린 리더 접근성에서 유리하다.
- **옵션 안에 썸네일·배지·검색 입력이 필요하다면**: 네이티브 `<select>`를 억지로 변형하지 말고 WAI-ARIA `combobox`/`listbox` 패턴을 따르는 커스텀 컴포넌트를 사용한다.

## 참고 자료

- [MDN CSS `appearance` 문서](https://developer.mozilla.org/ko/docs/Web/CSS/appearance)
- [MDN HTML `<select>` 요소 문서](https://developer.mozilla.org/ko/docs/Web/HTML/Element/select)
