import logging

from bs4 import BeautifulSoup
from watch_contract import RenderCrawler, Item, CrawlerException

logger = logging.getLogger(__name__)

_SEARCH_URL = "https://www.wanted.co.kr/search?query={keyword}&tab=position"

# CSS Module 클래스명은 프론트 배포마다 해시가 바뀌므로 안정적인 data-* 속성으로 선택
_JOB_SELECTOR = "a[data-position-id]"


class WantedCrawler(RenderCrawler):
    def render_request(self, params: dict) -> dict:
        keyword = params.get("keyword", "SLAM")
        return {
            "url": _SEARCH_URL.format(keyword=keyword),
            # 원티드는 분석/광고 트래킹이 백그라운드에서 계속 돌아 "networkidle"(요청 500ms 공백)이
            # 우연에 따라 30초 안에 안 열리기도 한다 — 아래 wait_for가 이미 실제 콘텐츠 등장을
            # 정확히 감지하므로, goto 단계는 결정적으로 한 번에 끝나는 "load"면 충분하다.
            "wait_until": "load",
            "wait_for": _JOB_SELECTOR,
        }

    def parse(self, html: str, params: dict) -> list[Item]:
        try:
            soup = BeautifulSoup(html, "html.parser")
            items = []
            for job in soup.select(_JOB_SELECTOR):
                try:
                    title = job.get("data-position-name")
                    if not title:
                        continue

                    href = job.get("href")
                    if not href:
                        continue
                    if not href.startswith("http"):
                        href = f"https://www.wanted.co.kr{href}"

                    company = job.get("data-company-name", "")

                    # data-position-id는 원티드가 공고 식별용으로 직접 부여하는 값이라
                    # href의 쿼리스트링 변동 여부와 무관하게 안정적
                    position_id = job.get("data-position-id")

                    items.append(Item(
                        id=position_id or href,
                        title=title,
                        url=href,
                        data={"company": company},
                    ))
                except Exception:
                    continue

            logger.info("파싱 완료: %d개", len(items))
            return items
        except Exception as e:
            logger.error("parse 예외: %s", e)
            raise CrawlerException(str(e)) from e
