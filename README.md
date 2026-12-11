# Colin's Blog

GitHub Pages에서 운영하는 Jekyll 블로그다. 글의 날짜와 파일명으로 기존 URL을 만든다.

## 공개 범위

- `_posts/2023/` 원본은 저장소에 보관한다. 공개 빌드에는 `scripts/retained-2023.tsv`에 등록된 글만 들어간다.
- 초기 목록은 Search Console의 현재 색인 목록과 최근 16개월 검색 실적에서 확인한 URL을 합쳐 만들었다. 다른 연도의 글과 기존 사이트 인증 파일을 함께 배포한다.
- 2023년 글을 보완해 다시 공개할 때는 원본 경로와 기존 URL 경로를 탭으로 구분해 목록에 추가한다. 검색 데이터에만 있는 깨진 URL 표기는 원본의 정상 URL로 대신한다.
- 배포 후 제외된 글 주소는 GitHub Pages의 404 응답을 반환한다. 새 글은 2023년 이외의 연도 경로에 작성한다.

## 로컬 확인

Jekyll 3.10과 `jekyll-paginate`, `jekyll-seo-tag`, `kramdown-parser-gfm`이 설치된 상태에서 실행한다.

```sh
build_dir="$(mktemp -d)"
python3 scripts/prepare_pages.py stage "$build_dir/source"
JEKYLL_ENV=production jekyll build --source "$build_dir/source" --destination "$build_dir/site"
python3 scripts/prepare_pages.py verify "$build_dir/site"
```

## GitHub Pages

저장소의 **Settings → Pages → Build and deployment → Source**에서 **GitHub Actions**를 선택한다. `Publish the blog` 워크플로가 공개용 소스를 구성하고, 사이트맵 대상 및 승인 목록의 URL과 검색엔진 인증 파일, AdSense 스크립트를 검증한 후 배포한다.

소유권 확인 URL, `ads.txt`, GA4 및 AdSense 계정 식별자는 그대로 사용한다. 기존에 제출한 `/sitemap_index.xml`과 `/feed.xml` 주소도 계속 사용할 수 있다. 네이버와 Bing, Yandex에 연결된 속성은 기존 주소에서 관리한다.
