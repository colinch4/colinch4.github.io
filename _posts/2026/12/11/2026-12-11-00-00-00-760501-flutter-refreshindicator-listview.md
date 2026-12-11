---
layout: post
title: "Flutter RefreshIndicator가 안 뜰 때 — 빈 ListView 당겨서 새로고침"
description: "Flutter에서 빈 목록을 당겨도 RefreshIndicator가 뜨게 하고, 요청이 끝날 때까지 표시를 유지한다. 실패 시 기존 목록을 보존하고 새로고침이나 재시도 버튼으로 다시 요청하는 예제를 제공한다."
date: 2026-12-11
permalink: /2026-12-11/flutter-refreshindicator-listview/
tags: [flutter, dart, listview, refreshindicator]
comments: true
share: true
---
![Flutter의 초기 로딩, 목록 유지, 새로고침 실패와 재시도 흐름](/assets/images/flutter-refreshindicator-listview.png)
빈 목록과 오류 화면도 같은 세로 스크롤 영역 안에 있어야 다시 당길 수 있다.

Flutter에서 당겨서 새로고침이 빈 목록에서만 먹통이라면 `ListView`의 `physics`부터 확인한다. `AlwaysScrollableScrollPhysics`를 지정하면 내용이 화면보다 짧아도 아래로 당길 수 있다. 표시가 일찍 사라진다면 `onRefresh`에서 실제 요청이 끝날 때까지 기다리는지 확인한다.

| 증상 | 고칠 위치 |
| --- | --- |
| 대상이 0개거나 화면에 다 들어올 때 당기기가 안 된다 | 세로 `ListView`에 `AlwaysScrollableScrollPhysics`를 준다. |
| 서버 응답 전에 새로고침 표시가 사라진다 | `onRefresh`에 요청과 화면 갱신을 포함한 `Future<void>`를 반환한다. |
| 실패하고 나면 다시 당길 수 없다 | 오류 메시지와 재시도 버튼을 기존 `ListView`의 자식으로 둔다. |
| 테마가 바뀔 때 네트워크 요청이 다시 실행된다 | 최초 요청은 `initState`에서 시작한다. `FutureBuilder`를 쓴다면 `build` 밖에서 만든 `Future`를 전달한다. |

## 빈 목록과 오류 상태를 같은 ListView에서 처리하기

아래 코드를 `lib/main.dart`에 넣으면 별도 패키지 없이 빈 목록, 성공, 실패를 순서대로 확인할 수 있다. 첫 요청은 빈 목록, 두 번째는 항목 1개, 세 번째는 가상 네트워크 오류, 네 번째 이후는 새 목록을 반환한다.

```dart
import 'package:flutter/material.dart';

void main() => runApp(const MaterialApp(home: RefreshDemo()));

class RefreshDemo extends StatefulWidget {
  const RefreshDemo({super.key});

  @override
  State<RefreshDemo> createState() => _RefreshDemoState();
}

class _RefreshDemoState extends State<RefreshDemo> {
  List<String> _items = const [];
  Future<void>? _pending;
  bool _loading = true;
  bool _failed = false;
  int _attempt = 0;

  @override
  void initState() {
    super.initState();
    _refresh();
  }

  Future<List<String>> _fetchItems() async {
    final attempt = ++_attempt;
    await Future<void>.delayed(const Duration(milliseconds: 800));
    if (attempt == 3) throw StateError('가상 네트워크 오류');
    return attempt == 1 ? const [] : ['요청 $attempt에서 받은 항목'];
  }

  Future<void> _refresh() => _pending ??= _load();

  Future<void> _load() async {
    try {
      final items = await _fetchItems();
      if (!mounted) return;
      setState(() {
        _items = items;
        _failed = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _failed = true);
    } finally {
      _pending = null;
      if (mounted && _loading) {
        setState(() => _loading = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('목록 새로고침')),
      body: RefreshIndicator(
        onRefresh: _refresh,
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          children: [
            if (_loading) const LinearProgressIndicator(),
            if (_failed)
              ListTile(
                title: const Text('목록을 갱신하지 못했다'),
                trailing: TextButton(
                  onPressed: _refresh,
                  child: const Text('재시도'),
                ),
              ),
            if (!_loading && !_failed && _items.isEmpty)
              const ListTile(title: Text('아래로 당겨 새로고침')),
            for (final item in _items) ListTile(title: Text(item)),
          ],
        ),
      ),
    );
  }
}
```

## 위젯 테스트로 확인한 빈 목록과 실패 후 재시도

1. 첫 응답으로 빈 목록이 표시되면 아래로 당긴다. 약 0.8초 동안 새로고침 표시가 유지되고 항목이 나타난다.
2. 다시 당기면 세 번째 요청이 실패한다. 오류 메시지가 표시되고 직전에 성공한 목록은 남는다.
3. **재시도**를 누르거나 한 번 더 당겨 네 번째 요청을 보낸다. 목록이 교체되고 오류 메시지가 사라진다. 요청 중 버튼을 다시 눌러도 같은 `Future`를 사용한다.

로컬 Flutter 위젯 테스트에서 빈 목록의 당기기 동작, 실패할 때 기존 항목 유지, 재시도 후 목록 교체를 확인했다. 0.8초는 예제에서 정한 가상 응답 시간이다. 실제 앱에 붙일 때는 `_fetchItems`를 저장소나 API 호출로 교체한다. 요청이 진행되는 동안 화면을 떠날 수 있으므로 응답 뒤 `mounted` 확인을 유지한다. 초기 로딩에 별도 화면을 사용하더라도, 오류와 빈 상태에서는 당길 수 있는 세로 목록을 남긴다.

## 버튼에서도 같은 새로고침 표시 쓰기

도구 모음의 새로고침 버튼에 당기기와 같은 표시를 쓰려면 `State`의 필드에 `GlobalKey<RefreshIndicatorState>()`를 만들고 `RefreshIndicator`의 `key`에 넘긴다. 버튼에서는 마운트된 인디케이터에만 `show()`를 호출한다.

```dart
onPressed: () async {
  await _indicatorKey.currentState?.show();
},
```

`show()`는 연결된 `onRefresh`를 실행한다. 콜백이 실행 중일 때 다시 호출하면 새 요청이 시작되지 않는다. 앱 최초 진입처럼 인디케이터가 아직 위젯 트리에 연결되기 전에는 위 예제의 `initState`처럼 데이터 로더를 호출한다. [Flutter RefreshIndicatorState.show 공식 문서](https://api.flutter.dev/flutter/material/RefreshIndicatorState/show.html)

## FutureBuilder를 이미 사용하고 있다면

`initState`에서 최초 요청을 `_itemsFuture`에 저장하고 `FutureBuilder<List<String>>(future: _itemsFuture, …)`에 전달한다. 새로고침에서는 새 `Future`를 한 번 만들어 `setState` 안에서 교체하고, `onRefresh`가 그 요청을 기다리게 한다. 실패를 표시할 때는 마지막 성공 목록을 별도 상태에 보관해 같은 `ListView`에 그린다.

`build`에서 `future: fetchItems()`를 호출하면 상위 위젯이 다시 그려질 때도 요청이 실행될 수 있다. 또 이미 완료된 새 `Future`를 넘겨도 한 프레임 동안 `waiting`이 표시될 수 있으므로 갱신 중에는 기존 목록을 유지하는 편이 화면 깜빡임을 줄인다.

[Flutter RefreshIndicator 공식 문서](https://api.flutter.dev/flutter/material/RefreshIndicator-class.html) · [Flutter FutureBuilder 공식 문서](https://api.flutter.dev/flutter/widgets/FutureBuilder-class.html)
