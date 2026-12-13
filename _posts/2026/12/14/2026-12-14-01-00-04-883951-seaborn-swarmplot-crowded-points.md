---
layout: post
title: "Seaborn swarmplot에서 점이 겹칠 때 — stripplot과 boxplot 선택"
description: "Seaborn swarmplot의 점 배치 경고가 나타날 때 마커 크기, stripplot, boxplot을 고르는 기준을 설명한다. 그룹 비교는 원본 표본 수와 함께 읽는다."
date: 2026-12-14
permalink: /2026-12-14/seaborn-swarmplot-crowded-points/
tags: [python, seaborn, swarmplot, visualization]
comments: true
share: true
---
![개별 값이 필요한가. 필요 → swarmplot 또는 stripplot. 분포 요약 → boxplot.](/assets/images/seaborn-swarmplot-crowded-points.png)
`swarmplot()`에서 점을 배치할 수 없다는 경고가 뜨면 마커를 작게 하거나 표시 공간을 넓힌다. 그래도 경고가 나면 개별 점이 필요한 경우 `stripplot(jitter=...)`으로 바꾼다. 중앙값과 분포 비교가 목적이면 `boxplot()`으로 요약하고 그룹별 표본 수를 함께 적는다.

개별 관측값을 보여줄지, 그룹 분포를 비교할지 먼저 정한다.

| 독자가 봐야 할 정보 | 선택 | 확인 사항 |
| --- | --- | --- |
| 각 관측값의 위치 | `swarmplot()` | 경고가 생기는 그룹과 마커 크기 |
| 밀집된 점과 값의 범위 | `stripplot()` | 흔들림은 범주 축에만 의미 없이 추가됨 |
| 그룹 간 중앙값과 산포 | `boxplot()` | 그룹별 표본 수와 이상치 |

## 같은 데이터로 점과 분포 비교하기

예시는 서비스 A와 B의 응답 시간 표본이다. 실측 데이터로 바꿀 때도 `ms`처럼 단위를 표시한다.

```python
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

frame = pd.DataFrame({
    "service": ["A"] * 5 + ["B"] * 5,
    "ms": [41, 41, 44, 47, 64, 51, 51, 52, 58, 95],
})
fig, axes = plt.subplots(1, 2, figsize=(8, 3))
sns.swarmplot(data=frame, x="service", y="ms", size=4, ax=axes[0])
sns.boxplot(data=frame, x="service", y="ms", ax=axes[1])
print(frame.groupby("service").size().to_dict())  # {'A': 5, 'B': 5}
fig.tight_layout()
```

분산이 낮은 그룹일수록 같은 값 근처에 마커가 많이 모인다. 마커를 줄이면 해결되는지 확인하고, 모바일 화면에서 점이 식별되지 않으면 표본 수가 적힌 상자 그림으로 전환한다. `stripplot`에서 겹친 점은 개수를 눈으로 정확히 세기 어려우므로 표본 수를 별도로 표시한다.

Seaborn 0.13.2에서 두 그림을 생성하고 그룹별 표본 수가 각각 5개임을 확인했다.

[Seaborn swarmplot 문서](https://seaborn.pydata.org/generated/seaborn.swarmplot.html) · [Seaborn 범주형 시각화 비교](https://seaborn.pydata.org/tutorial/categorical.html)
