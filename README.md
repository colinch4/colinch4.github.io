# Colin's Blog

GitHub Pages에서 운영하는 Jekyll 블로그다. 기존 글은 날짜와 파일명으로 만든 URL을 유지한다. 과거 글은 일괄 제외하지 않는다.

## 빌드와 검증

Ruby 3.3과 Gemfile에 지정한 Jekyll을 사용한다.

```sh
bundle install
build_dir="$(mktemp -d)"
JEKYLL_ENV=production bundle exec jekyll build --safe --destination "$build_dir/site"
python3 scripts/prepare_pages.py "$build_dir/site"
```

두 번째 명령은 생성된 글을 기준으로 월별 XML 사이트맵을 작성하고, 게시 월과 날짜별 HTML 아카이브 및 검색 데이터를 생성한다. 각 사이트맵의 주소 수와 크기, 게시물 응답 파일, 중복, 복구 URL, AdSense 설정, 소유권 인증 파일과 배포 크기를 확인한다.

배포 워크플로는 기존에 공개된 글 127,127개의 경로를 기록한 `scripts/published-urls.txt.gz`와 비교한다. 이 검증은 운영 사이트가 아직 배포되지 않아도 실행된다. 다른 시점의 게시물 경로를 줄 단위로 저장한 파일이 있다면 `--baseline 파일경로`를 붙여 URL 누락 검사도 실행한다. 비교에는 같은 주소의 퍼센트 인코딩 차이를 반영한다.

## 운영 반영

**Settings → Pages → Build and deployment → Source**가 **GitHub Actions**여야 한다. 기본 브랜치에 반영하기 전에 개선 브랜치의 빌드 결과를 검토한다. `Publish the blog` 워크플로는 게시물 전체를 빌드하고 검증을 통과한 산출물만 배포한다.

`/sitemap_index.xml`, `/sitemap.xml`, `/feed.xml`와 기존 검색엔진 소유권 확인 URL을 유지한다. 배포 후 Search Console에서 사이트맵을 다시 읽는지 확인하고, 복구하거나 개선한 대표 글은 URL 검사에서 재크롤링을 요청한다.
