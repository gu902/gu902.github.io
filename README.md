# Small Life의 모든 것 (버리는 법 · 줄이는 법)

물건별로 어떻게 버리는지(버리는 법), 쓰레기와 물건을 어떻게 줄이는지(줄이는 법) 알려 주는 광고 수익형 정적 사이트입니다.

## 폴더 구조

| 위치 | 내용 |
| --- | --- |
| `content/items/*.md` | 물건 하나당 파일 하나 (머리말에 이름·분류·답·순서·근거) |
| `content/reduce/*.md` | 줄이는 법 글 (편집 화면의 "줄이는 법 · 글") |
| `content/pages/*.md` | 사이트 소개, 개인정보처리방침 |
| `content/_template.md` | 새 물건 파일 견본 |
| `data/bulky-waste.yml` | 전국 시·도 시·군·구별 대형폐기물 신고처 (예전 data/busan-districts.yml 은 더 쓰지 않음) |
| `config.yml` | 사이트 이름, 공개 주소, 애드센스 번호, 소유 확인 코드, 분류 |
| `assets/` | 디자인(CSS), 검색(JS), 아이콘 |
| `build.py` | 위 내용을 읽어 `dist/`에 완성된 사이트를 만드는 프로그램 (PyYAML만 필요) |
| `.github/workflows/deploy.yml` | 저장하면 자동으로 만들어 GitHub Pages에 올리는 설정 |
| `.pages.yml` | Pages CMS 편집 화면 설정 (코딩 없이 폼으로 편집) |
| `docs/operator-guide.md` | 운영 안내서 |

## 직접 만들어 보기

```
pip install pyyaml
python build.py dist
```

`dist/index.html`을 브라우저로 열면 됩니다.

## 공개하는 순서 (결정 후 진행)

1. **겸직 확인**: 광고 수익이 생기는 사이트라 복무 담당 부서에 겸직 허가 필요 여부를 먼저 확인합니다.
2. **GitHub 계정 정하기**: 운영자(아내분) 명의 새 계정을 만들지, 기존 계정을 쓸지 정합니다.
3. **저장소 만들기**: 무료 GitHub Pages는 공개(Public) 저장소여야 합니다. 이 `site` 폴더의 내용(dist 제외)을 그대로 올립니다. 웹 화면의 "Add file → Upload files"로 끌어다 놓아도 됩니다.
4. **Pages 켜기**: 저장소 Settings → Pages → Source를 "GitHub Actions"로 바꿉니다. Actions 탭에서 첫 배포가 끝나면 `https://계정.github.io/저장소/` 주소가 생깁니다.
5. **주소 넣기**: `config.yml`의 `site_url`에 그 주소를 넣고 저장합니다. 이때부터 sitemap.xml과 canonical 주소가 만들어집니다.
6. **검색 등록**: Google Search Console과 네이버 서치어드바이저에 사이트를 등록하고, 받은 확인 코드를 `config.yml`의 `google_site_verification`, `naver_site_verification`에 넣은 뒤 `sitemap.xml`을 제출합니다.
7. **애드센스**: 물건이 충분히 쌓인 뒤(대략 30~50개 이상, 몇 주 방문 기록) 신청합니다. 애드센스는 보통 직접 소유한 도메인을 요구하므로 `github.io` 주소로는 신청이 안 될 가능성이 큽니다. 이 경우 도메인을 사서(연 1~2만 원대) Pages에 연결합니다. 승인 후 게시자 번호를 `adsense_client`에 넣으면 광고 자리와 ads.txt가 자동으로 생깁니다.
8. **운영자 연결**: 운영자가 app.pagescms.org에 GitHub 계정으로 로그인해 저장소를 엽니다. 처음 한 번 "물건" 하나를 열어 저장해 보고, 파일 이름이 `영어이름.md`로 저장되는지 확인합니다.
